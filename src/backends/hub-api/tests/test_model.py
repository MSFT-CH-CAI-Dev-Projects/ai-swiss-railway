import asyncio
import logging
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from hub_api.model import (
    ACCOUNT_API,
    BindingError,
    Model,
    ModelFailure,
    connect,
    read_binding,
    verify,
)
from tests.model_stub import DEPLOYMENT, ENDPOINT, Stub, ok

ACCOUNT_ID = (
    "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/"
    "rg-railway-hub-test/providers/Microsoft.CognitiveServices/accounts/ai-hub-test"
)


def account(**changes: Any) -> dict[str, Any]:
    found = {
        "location": "Switzerland North",
        "properties": {
            "endpoints": {
                "OpenAI Language Model Instance API": ENDPOINT.removesuffix(
                    "openai/v1/"
                )
            }
        },
    }
    return {**found, **changes}


def deployment(**changes: Any) -> dict[str, Any]:
    found = {
        "name": DEPLOYMENT,
        "sku": {"name": "Standard", "capacity": 30},
        "properties": {
            "model": {"format": "OpenAI", "name": "gpt-5.1", "version": "2025-11-13"},
            "provisioningState": "Succeeded",
        },
    }
    return {**found, **changes}


class Credential:
    def __init__(self) -> None:
        self.scopes: list[str] = []

    def get_token(self, *scopes: str, **_: Any) -> Any:
        self.scopes += scopes
        return type("Token", (), {"token": "arm-token", "expires_on": 2**31})()


def test_the_approved_binding_passes() -> None:
    verify(account(), deployment(), ENDPOINT, DEPLOYMENT)


@pytest.mark.parametrize(
    ("found", "deployed", "endpoint", "code"),
    [
        (
            account(location="westeurope"),
            deployment(),
            ENDPOINT,
            "MODEL_REGION_MISMATCH",
        ),
        (
            account(),
            deployment(),
            "https://other/openai/v1/",
            "MODEL_ENDPOINT_MISMATCH",
        ),
        (
            account(),
            deployment(name="gpt-other"),
            ENDPOINT,
            "MODEL_DEPLOYMENT_MISMATCH",
        ),
        (
            account(),
            deployment(sku={"name": "GlobalStandard"}),
            ENDPOINT,
            "MODEL_SKU_MISMATCH",
        ),
        (
            account(),
            deployment(
                properties={
                    "model": {
                        "format": "OpenAI",
                        "name": "gpt-5.1",
                        "version": "2025-08-07",
                    },
                    "provisioningState": "Succeeded",
                }
            ),
            ENDPOINT,
            "MODEL_VERSION_MISMATCH",
        ),
        (
            account(),
            deployment(
                properties={
                    "model": {
                        "format": "OpenAI",
                        "name": "gpt-5.1",
                        "version": "2025-11-13",
                    },
                    "provisioningState": "Updating",
                }
            ),
            ENDPOINT,
            "MODEL_DEPLOYMENT_NOT_READY",
        ),
        (account(properties={}), deployment(), ENDPOINT, "MODEL_ENDPOINT_MISSING"),
    ],
)
def test_any_mismatch_fails_closed(
    found: dict, deployed: dict, endpoint: str, code: str
) -> None:
    with pytest.raises(BindingError) as caught:
        verify(found, deployed, endpoint, DEPLOYMENT)
    assert caught.value.code == code


def arm(found: dict, deployed: dict, status: int = 200) -> tuple[list, Any]:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = deployed if "/deployments/" in request.url.path else found
        return httpx.Response(status, json=body)

    return seen, httpx.MockTransport(handler)


def test_binding_is_read_from_the_control_plane_with_the_caller_identity() -> None:
    seen, transport = arm(account(), deployment())
    credential = Credential()
    read_binding(ACCOUNT_ID, DEPLOYMENT, credential, transport)
    assert credential.scopes == ["https://management.azure.com/.default"]
    base = f"https://management.azure.com{ACCOUNT_ID}"
    assert [str(r.url) for r in seen] == [
        f"{base}?api-version={ACCOUNT_API}",
        f"{base}/deployments/{DEPLOYMENT}?api-version={ACCOUNT_API}",
    ]
    assert all(r.method == "GET" for r in seen)
    assert seen[0].headers["authorization"] == "Bearer arm-token"


@pytest.mark.parametrize(
    ("account_id", "name"),
    [
        (ACCOUNT_ID + "/../other", DEPLOYMENT),
        ("/subscriptions/x/resourceGroups/rg/providers/Other/accounts/a", DEPLOYMENT),
        (ACCOUNT_ID, "a/b"),
    ],
)
def test_binding_names_are_checked_before_any_read(account_id: str, name: str) -> None:
    with pytest.raises(BindingError) as caught:
        read_binding(account_id, name, Credential(), arm(account(), deployment())[1])
    assert caught.value.code == "MODEL_BINDING_INVALID"


def test_connect_verifies_and_takes_the_endpoint_from_the_account(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    model = connect(
        ACCOUNT_ID, DEPLOYMENT, Credential(), transport=arm(account(), deployment())[1]
    )
    assert model is not None
    assert str(model.client.base_url) == ENDPOINT
    assert model.deployment == DEPLOYMENT
    assert model.capacity == 30
    assert "subscriptions" not in caplog.text


@pytest.mark.parametrize(
    ("found", "deployed", "status", "endpoint", "logged"),
    [
        (account(location="westeurope"), deployment(), 200, None, "REGION"),
        (account(), deployment(), 200, "https://other/openai/v1/", "ENDPOINT"),
        (account(), deployment(), 403, None, "READ_403"),
    ],
)
def test_connect_leaves_live_off_on_a_mismatch(
    caplog: pytest.LogCaptureFixture,
    found: dict,
    deployed: dict,
    status: int,
    endpoint: str | None,
    logged: str,
) -> None:
    transport = arm(found, deployed, status)[1]
    model = connect(ACCOUNT_ID, DEPLOYMENT, Credential(), endpoint, transport)
    assert model is None
    assert logged in caplog.text
    assert "subscriptions" not in caplog.text


class Answer(BaseModel):
    verdict: str


MESSAGES = [{"role": "user", "content": "synthetic"}]


def parse(model: Model, deadline: float = 5) -> Any:
    return asyncio.run(
        model.parse(MESSAGES, Answer, max_tokens=1500, deadline=deadline)
    )


def test_a_call_goes_only_to_the_verified_endpoint_and_deployment() -> None:
    stub = Stub(ok({"verdict": "cannotTell"}))
    result = parse(stub.model())
    assert result.output == Answer(verdict="cannotTell")
    assert (result.input_tokens, result.output_tokens) == (1200, 180)
    [request] = stub.requests
    assert str(request.url) == ENDPOINT + "chat/completions"
    body = stub.bodies()[0]
    assert body["model"] == DEPLOYMENT
    assert body["max_completion_tokens"] == 1500
    assert body["reasoning_effort"] == "low"
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["strict"] is True
    assert body["messages"] == MESSAGES


def throttled() -> httpx.Response:
    return httpx.Response(429, headers={"retry-after": "0"}, json={"error": {}})


FILTERED = httpx.Response(
    400,
    json={
        "error": {
            "message": "The prompt was filtered.",
            "code": "content_filter",
            "param": "prompt",
        }
    },
)


async def slow(_: httpx.Request) -> httpx.Response:
    await asyncio.sleep(1)
    return ok({"verdict": "late"})


@pytest.mark.parametrize(
    ("answers", "code"),
    [
        ([ok(None, refusal="I can't help with that.")], "refused"),
        ([ok("not json")], "invalidOutput"),
        ([ok({"verdict": "x"}, finish="length")], "invalidOutput"),
        ([ok({"verdict": "x"}, finish="content_filter")], "invalidOutput"),
        ([throttled(), throttled()], "unavailable"),
        ([httpx.Response(500, json={"error": {}})], "unavailable"),
        ([FILTERED], "refused"),
        ([slow], "timeout"),
    ],
)
def test_failed_calls_give_a_code_and_no_output(answers: list, code: str) -> None:
    with pytest.raises(ModelFailure) as caught:
        parse(Stub(*answers).model(), deadline=0.2)
    assert caught.value.code == code


def test_a_token_failure_is_unavailable_without_its_message() -> None:
    from azure.core.exceptions import ClientAuthenticationError
    from openai import AsyncOpenAI

    from hub_api.model import token_provider

    class Failing:
        def get_token(self, *_: str, **__: Any) -> Any:
            raise ClientAuthenticationError("identity details")

    stub = Stub()
    client = AsyncOpenAI(
        base_url=ENDPOINT,
        api_key=token_provider(Failing()),  # type: ignore[arg-type]
        max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(stub)),
    )
    with pytest.raises(ModelFailure) as caught:
        parse(Model(client=client, deployment=DEPLOYMENT))
    assert caught.value.code == "unavailable"
    assert "identity details" not in str(caught.value)
    assert stub.requests == []


def test_throttling_is_retried_once() -> None:
    stub = Stub(throttled(), ok({"verdict": "cannotTell"}))
    completion = parse(stub.model())
    assert completion.output.verdict == "cannotTell"
    assert completion.attempts == len(stub.requests) == 2
