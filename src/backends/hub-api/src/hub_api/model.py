"""The hub's one model client, built only from a verified binding.

Decision 0005 and HUB-015: inference stays on the regional gpt-5.1 Standard
deployment in Switzerland North. Before any Live call, the account and the
deployment are read from Azure's control plane and compared with the
configured endpoint and deployment name. Any mismatch or read failure leaves
Live disabled, so nothing can call another endpoint. Logs carry only codes and
durations, never resource IDs, prompts or outputs.
"""

import asyncio
import logging
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx
import openai
from azure.core.credentials import TokenCredential
from azure.core.exceptions import AzureError
from azure.identity import get_bearer_token_provider
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

# HUB-018: client libraries log request URLs, which name the subscription.
for name in ("httpx", "httpcore", "openai", "azure"):
    logging.getLogger(name).setLevel(logging.WARNING)

ARM = "https://management.azure.com"
ACCOUNT_API = "2025-06-01"
INFERENCE_SCOPE = "https://ai.azure.com/.default"
LOCATION = "switzerlandnorth"
MODEL = {"format": "OpenAI", "name": "gpt-5.1", "version": "2025-11-13"}
SKU = "Standard"
ACCOUNT_ID = re.compile(
    r"^/subscriptions/[0-9a-fA-F-]{36}/resourceGroups/[A-Za-z0-9._()-]{1,90}"
    r"/providers/Microsoft\.CognitiveServices/accounts/[A-Za-z0-9-]{2,64}$"
)
DEPLOYMENT = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class BindingError(Exception):
    """The configured endpoint or deployment isn't the approved one."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ModelFailure(Exception):
    """A Live call that produced no usable output."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def openai_endpoint(account: dict[str, Any]) -> str:
    """The account's v1 inference endpoint, as Bicep derives it for the app."""
    endpoints = account.get("properties", {}).get("endpoints") or {}
    base = endpoints.get("OpenAI Language Model Instance API")
    if not isinstance(base, str) or not base.startswith("https://"):
        raise BindingError("MODEL_ENDPOINT_MISSING")
    return base.rstrip("/") + "/openai/v1/"


def verify(
    account: dict[str, Any], deployment: dict[str, Any], endpoint: str, name: str
) -> None:
    """Fail closed unless both control-plane reads match the approved binding."""
    location = str(account.get("location", "")).replace(" ", "").lower()
    if location != LOCATION:
        raise BindingError("MODEL_REGION_MISMATCH")
    if openai_endpoint(account) != endpoint:
        raise BindingError("MODEL_ENDPOINT_MISMATCH")
    if deployment.get("name") != name:
        raise BindingError("MODEL_DEPLOYMENT_MISMATCH")
    if (deployment.get("sku") or {}).get("name") != SKU:
        raise BindingError("MODEL_SKU_MISMATCH")
    properties = deployment.get("properties") or {}
    model = properties.get("model") or {}
    if any(model.get(key) != value for key, value in MODEL.items()):
        raise BindingError("MODEL_VERSION_MISMATCH")
    if properties.get("provisioningState") != "Succeeded":
        raise BindingError("MODEL_DEPLOYMENT_NOT_READY")


def read_binding(
    account_id: str,
    deployment: str,
    credential: TokenCredential,
    transport: httpx.BaseTransport | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Read the account and the deployment with the caller's identity."""
    if not ACCOUNT_ID.match(account_id) or not DEPLOYMENT.match(deployment):
        raise BindingError("MODEL_BINDING_INVALID")
    token = credential.get_token(f"{ARM}/.default").token
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(
        base_url=ARM, headers=headers, timeout=10, transport=transport
    ) as client:
        found = []
        for path in (account_id, f"{account_id}/deployments/{deployment}"):
            response = client.get(path, params={"api-version": ACCOUNT_API})
            if response.status_code != 200:
                raise BindingError(f"MODEL_BINDING_READ_{response.status_code}")
            found.append(response.json())
    return found[0], found[1]


@dataclass(frozen=True)
class Completion[T: BaseModel]:
    output: T
    input_tokens: int
    output_tokens: int
    duration_ms: int
    attempts: int = 1


@dataclass(frozen=True)
class Model:
    """A verified deployment. Calls are bounded by tokens and a deadline.

    `capacity` is the deployment's verified capacity in units of 1,000 tokens
    per minute, which UC-002's pacer budgets against.
    """

    client: AsyncOpenAI
    deployment: str
    reasoning_effort: str = "low"
    capacity: int = 10

    async def parse[T: BaseModel](
        self,
        messages: list[dict[str, Any]],
        schema: type[T],
        *,
        max_tokens: int,
        deadline: float,
        reasoning_effort: str | None = None,
    ) -> Completion[T]:
        """One structured call; `reasoning_effort` overrides the deployment's default."""
        started = time.monotonic()
        effort = reasoning_effort or self.reasoning_effort
        try:
            async with asyncio.timeout(deadline):
                response, attempts = await self._call(
                    messages, schema, max_tokens, deadline, effort
                )
        except TimeoutError as error:
            raise ModelFailure("timeout") from error
        except openai.APITimeoutError as error:
            raise ModelFailure("timeout") from error
        except (
            openai.LengthFinishReasonError,
            openai.ContentFilterFinishReasonError,
            ValidationError,
        ) as error:
            raise ModelFailure("invalidOutput") from error
        except openai.BadRequestError as error:
            # Azure's content filter, such as its jailbreak shield, rejects a prompt.
            code = "refused" if error.code == "content_filter" else "unavailable"
            raise ModelFailure(code) from error
        except (openai.OpenAIError, AzureError) as error:
            # A token failure surfaces as AzureError before the SDK wraps errors.
            raise ModelFailure("unavailable") from error
        message = response.choices[0].message
        if message.refusal:
            raise ModelFailure("refused")
        if message.parsed is None:
            raise ModelFailure("invalidOutput")
        usage = response.usage
        return Completion(
            output=message.parsed,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            duration_ms=round((time.monotonic() - started) * 1000),
            attempts=attempts,
        )

    async def _call(
        self,
        messages: list[dict[str, Any]],
        schema: type[BaseModel],
        max_tokens: int,
        deadline: float,
        effort: str,
    ) -> tuple[Any, int]:
        for attempt in (1, 2):
            try:
                response = await self.client.chat.completions.parse(
                    model=self.deployment,
                    messages=messages,  # type: ignore[arg-type]
                    response_format=schema,
                    max_completion_tokens=max_tokens,
                    reasoning_effort=effort,  # type: ignore[arg-type]
                    timeout=deadline,
                )
                return response, attempt
            except openai.RateLimitError as error:
                # One retry on throttling, within the caller's deadline.
                if attempt == 2:
                    raise
                after = error.response.headers.get("retry-after", "2")
                await asyncio.sleep(min(float(after) if after.isdigit() else 2, 5))
        raise AssertionError("unreachable")


def token_provider(credential: TokenCredential) -> Callable[[], Awaitable[str]]:
    """Entra tokens for inference; the sync provider caches and refreshes them."""
    provider = get_bearer_token_provider(credential, INFERENCE_SCOPE)

    async def token() -> str:
        return await asyncio.to_thread(provider)

    return token


def connect(
    account_id: str,
    deployment: str,
    credential: TokenCredential,
    endpoint: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> Model | None:
    """The verified model, or None so that Live stays off.

    In Azure, the app's settings name the endpoint and it must match the
    account. Locally, the endpoint is taken from the account itself.
    """
    try:
        account, found = read_binding(account_id, deployment, credential, transport)
        expected = endpoint or openai_endpoint(account)
        verify(account, found, expected, deployment)
        capacity = int((found.get("sku") or {}).get("capacity") or 10)
    except BindingError as error:
        logger.warning("MODEL_BINDING_FAILED %s", error.code)
        return None
    except (AzureError, httpx.HTTPError, ValueError):
        logger.warning("MODEL_BINDING_FAILED MODEL_BINDING_UNREADABLE")
        return None
    client = AsyncOpenAI(
        base_url=expected, api_key=token_provider(credential), max_retries=0
    )
    logger.info("MODEL_BINDING_VERIFIED")
    return Model(client=client, deployment=deployment, capacity=capacity)
