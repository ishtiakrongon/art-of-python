"""Milestone 1: Structured async partner quote fan-out with TaskGroup."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class PartnerSpec:
    """Simulated external OTA partner endpoint."""

    name: str
    latency_s: float
    quoted_yen: int
    should_fail: bool = False


@dataclass(frozen=True)
class PartnerQuote:
    """Normalized room rate quote returned by an external partner."""

    partner: str
    room_type: str
    rate_yen: int


class PartnerFetchError(Exception):
    """Raised when an external partner feed responds with an error."""


class FakePartnerClient:
    """Async partner client simulating network I/O latency."""

    async def fetch_quote(
        self, spec: PartnerSpec, room_type: str
    ) -> PartnerQuote:
        await asyncio.sleep(spec.latency_s)
        if spec.should_fail:
            raise PartnerFetchError(f"{spec.name} returned HTTP 502.")
        return PartnerQuote(
            partner=spec.name,
            room_type=room_type,
            rate_yen=spec.quoted_yen,
        )


async def fetch_all_quotes(
    client: FakePartnerClient,
    specs: list[PartnerSpec],
    room_type: str,
) -> list[PartnerQuote]:
    """Fan out requests concurrently using structured asyncio.TaskGroup."""
    tasks: list[asyncio.Task[PartnerQuote]] = []
    async with asyncio.TaskGroup() as tg:
        for spec in specs:
            tasks.append(tg.create_task(client.fetch_quote(spec, room_type)))
    return [task.result() for task in tasks]


if __name__ == "__main__":
    partners = [
        PartnerSpec("KyotoDirect", 0.015, 18_500),
        PartnerSpec("KansaiStay", 0.015, 17_900),
        PartnerSpec("NipponTravel", 0.015, 19_200),
    ]
    quotes = asyncio.run(
        fetch_all_quotes(FakePartnerClient(), partners, "deluxe-twin")
    )
    for q in quotes:
        print(f"{q.partner}: {q.room_type} -> ¥{q.rate_yen:,}")
