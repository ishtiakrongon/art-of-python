"""Milestone 2: Bounded concurrency using asyncio.Semaphore backpressure."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class PartnerSpec:
    name: str
    latency_s: float
    quoted_yen: int


@dataclass(frozen=True)
class PartnerQuote:
    partner: str
    room_type: str
    rate_yen: int


class ConcurrencyTracker:
    """Observe active and peak in-flight coroutine counts for verification."""

    def __init__(self) -> None:
        self.active = 0
        self.peak = 0

    def enter(self) -> None:
        self.active += 1
        if self.active > self.peak:
            self.peak = self.active

    def exit(self) -> None:
        self.active -= 1


class BoundedFeedFetcher:
    """Enforce a hard ceiling on simultaneous in-flight partner requests."""

    def __init__(self, max_concurrency: int) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1.")
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self.tracker = ConcurrencyTracker()

    async def _fetch_one(
        self, spec: PartnerSpec, room_type: str
    ) -> PartnerQuote:
        async with self._semaphore:
            self.tracker.enter()
            try:
                await asyncio.sleep(spec.latency_s)
                return PartnerQuote(spec.name, room_type, spec.quoted_yen)
            finally:
                self.tracker.exit()

    async def fetch_all(
        self, specs: list[PartnerSpec], room_type: str
    ) -> list[PartnerQuote]:
        tasks: list[asyncio.Task[PartnerQuote]] = []
        async with asyncio.TaskGroup() as tg:
            for spec in specs:
                tasks.append(tg.create_task(self._fetch_one(spec, room_type)))
        return [task.result() for task in tasks]
