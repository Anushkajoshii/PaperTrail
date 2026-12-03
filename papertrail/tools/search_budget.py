"""Keep live web search inside its free monthly allowance.

Tavily's free tier allows 1,000 searches a month. Every live search is counted per calendar
month (UTC). Once the count reaches the limit (900 by default, leaving a margin), searches use
the labelled offline demo set until the month ends, and the check records that live search
was paused so the web app can say so.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from urllib.parse import urlparse

from papertrail.tools.search import SearchProvider, SearchResult

log = logging.getLogger(__name__)

DEMO_DOMAIN_SUFFIX = ".demo.test"


def is_demo_url(url: object) -> bool:
    """True for the built-in demo sources (never real evidence)."""
    host = (urlparse(str(url)).hostname or "").lower()
    return host == DEMO_DOMAIN_SUFFIX[1:] or host.endswith(DEMO_DOMAIN_SUFFIX)


def month_key(now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    return f"search#{now:%Y-%m}"


class UsageCounter(Protocol):
    def get(self, key: str) -> int: ...
    def add(self, key: str, n: int = 1) -> int: ...


class MemoryUsageCounter:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    def get(self, key: str) -> int:
        return self.counts.get(key, 0)

    def add(self, key: str, n: int = 1) -> int:
        self.counts[key] = self.get(key) + n
        return self.counts[key]


class DynamoUsageCounter:
    """Atomic counters in a small DynamoDB table (one item per month, deleted after 90 days)."""

    def __init__(self, table: Any) -> None:
        self._table = table

    def get(self, key: str) -> int:
        item = self._table.get_item(Key={"id": key}).get("Item") or {}
        return int(item.get("count", 0))

    def add(self, key: str, n: int = 1) -> int:
        expires = int((datetime.now(UTC) + timedelta(days=90)).timestamp())
        resp = self._table.update_item(
            Key={"id": key},
            UpdateExpression="ADD #c :n SET expires_at = if_not_exists(expires_at, :e)",
            ExpressionAttributeNames={"#c": "count"},
            ExpressionAttributeValues={":n": n, ":e": expires},
            ReturnValues="UPDATED_NEW",
        )
        return int(resp["Attributes"]["count"])


class BudgetedSearch:
    """Live search while the month's allowance lasts, then the labelled demo set."""

    def __init__(
        self,
        live: SearchProvider,
        fallback: SearchProvider,
        counter: UsageCounter,
        monthly_limit: int,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.live = live
        self.fallback = fallback
        self.counter = counter
        self.monthly_limit = monthly_limit
        self._now = now
        self.paused = False

    @property
    def name(self) -> str:
        return self.fallback.name if self.paused else self.live.name

    def remaining(self) -> int:
        return max(0, self.monthly_limit - self.counter.get(month_key(self._now())))

    def search(
        self, query: str, *, max_results: int = 5, include_domains: Sequence[str] | None = None
    ) -> list[SearchResult]:
        key = month_key(self._now())
        if self.paused or self.counter.get(key) >= self.monthly_limit:
            if not self.paused:
                log.warning("Live search paused: monthly limit of %d reached", self.monthly_limit)
            self.paused = True
            return self.fallback.search(
                query, max_results=max_results, include_domains=include_domains
            )
        self.counter.add(key)
        return self.live.search(query, max_results=max_results, include_domains=include_domains)


def evidence_mode(search: SearchProvider) -> str:
    """How evidence was gathered, for the result page: live, demo, or demo because paused."""
    if isinstance(search, BudgetedSearch) and search.paused:
        return "demo_paused"
    return "live" if search.name == "tavily" else "demo"
