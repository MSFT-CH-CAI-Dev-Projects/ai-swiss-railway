"""A stub Chat Completions endpoint for tests; no test reaches Azure."""

import json
import struct
from collections.abc import Callable
from typing import Any

import httpx
from openai import AsyncOpenAI

from hub_api.model import Model

ENDPOINT = "https://ai-hub-test.openai.azure.com/openai/v1/"
DEPLOYMENT = "gpt-51-test"


def jpeg(width: int = 640, height: int = 480) -> bytes:
    """A tiny JPEG header with a start-of-frame segment; enough for sizes."""
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + bytes(9)
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 17, 8, height, width, 3) + bytes(9)
    return b"\xff\xd8" + app0 + sof + b"\xff\xd9"


def completion(
    content: dict | str | None,
    *,
    refusal: str | None = None,
    finish: str = "stop",
) -> dict[str, Any]:
    text = json.dumps(content) if isinstance(content, dict) else content
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "gpt-5.1-2025-11-13",
        "choices": [
            {
                "index": 0,
                "finish_reason": finish,
                "message": {"role": "assistant", "content": text, "refusal": refusal},
            }
        ],
        "usage": {
            "prompt_tokens": 1200,
            "completion_tokens": 180,
            "total_tokens": 1380,
        },
    }


class Stub:
    """Records every request and answers from a queue of responses."""

    def __init__(self, *answers: httpx.Response | Callable[..., Any]) -> None:
        self.answers = list(answers)
        self.requests: list[httpx.Request] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if not self.answers:
            raise AssertionError("Unexpected model call.")
        answer = self.answers.pop(0)
        if callable(answer):
            return await answer(request)
        return answer

    def bodies(self) -> list[dict[str, Any]]:
        return [json.loads(r.content) for r in self.requests]

    def model(self) -> Model:
        client = AsyncOpenAI(
            base_url=ENDPOINT,
            api_key="stub",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(self)),
        )
        return Model(client=client, deployment=DEPLOYMENT)


def ok(content: dict | str | None, **kwargs: Any) -> httpx.Response:
    return httpx.Response(200, json=completion(content, **kwargs))


def tool_calls(*calls: tuple[str, dict[str, Any]]) -> httpx.Response:
    """A completion that asks for tool calls, as the agent's model does."""
    body = completion(None, finish="tool_calls")
    body["choices"][0]["message"]["tool_calls"] = [
        {
            "id": f"call_{index}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }
        for index, (name, arguments) in enumerate(calls)
    ]
    return httpx.Response(200, json=body)
