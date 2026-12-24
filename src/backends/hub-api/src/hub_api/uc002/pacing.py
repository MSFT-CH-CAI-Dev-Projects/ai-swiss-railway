"""UC-002's best-effort pacing of model calls (plan: Limits).

Each call reserves its estimated input plus its output-token limit against the
deployment's tokens per minute, and at most four calls run at a time, so a
claim check's four language groups run together. The pacer
sees only this process's UC-002 calls, not UC-001's or another replica's, so
Azure's limit stays authoritative: a throttled call retries once in the model
client. A call that can't start before its request's deadline fails with
`limit`.
"""

import asyncio
import json
import math
import time
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from ..model import ModelFailure

CONCURRENT = 4
WINDOW = 60.0
CHARS_PER_TOKEN = 4


def estimate(messages: list[dict[str, Any]]) -> int:
    """A cautious token estimate of a prompt; Azure counts the real input."""
    return math.ceil(len(json.dumps(messages, ensure_ascii=False)) / CHARS_PER_TOKEN)


class Pacer:
    def __init__(self, tokens_per_minute: int, window: float = WINDOW) -> None:
        self.budget = tokens_per_minute
        self.window = window
        self._slots = asyncio.Semaphore(CONCURRENT)
        self._lock = asyncio.Lock()
        self._spent: deque[tuple[float, int]] = deque()

    def _used(self, now: float) -> int:
        while self._spent and self._spent[0][0] + self.window <= now:
            self._spent.popleft()
        return sum(tokens for _, tokens in self._spent)

    async def _reserve(self, tokens: int, until: float) -> None:
        async with self._lock:
            while True:
                now = time.monotonic()
                used = self._used(now)
                # A call larger than the budget still runs alone.
                if not self._spent or used + tokens <= self.budget:
                    self._spent.append((now, tokens))
                    return
                wake = self._spent[0][0] + self.window
                if wake >= until:
                    raise ModelFailure("limit")
                await asyncio.sleep(wake - now)

    @asynccontextmanager
    async def slot(self, tokens: int, until: float) -> AsyncIterator[float]:
        """Hold one of the call slots with `tokens` reserved; yields the
        seconds waited. `until` is the request's deadline on `time.monotonic`."""
        started = time.monotonic()
        try:
            async with asyncio.timeout(max(until - started, 0)):
                await self._slots.acquire()
        except TimeoutError as error:
            raise ModelFailure("limit") from error
        try:
            try:
                async with asyncio.timeout(max(until - time.monotonic(), 0)):
                    await self._reserve(tokens, until)
            except TimeoutError as error:
                raise ModelFailure("limit") from error
            yield time.monotonic() - started
        finally:
            self._slots.release()
