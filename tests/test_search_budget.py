from datetime import UTC, datetime

import boto3
import pytest
from moto import mock_aws

from papertrail.tools.search import SearchResult
from papertrail.tools.search_budget import (
    BudgetedSearch,
    DynamoUsageCounter,
    MemoryUsageCounter,
    evidence_mode,
    is_demo_url,
    month_key,
)


class Fake:
    def __init__(self, name):
        self.name = name
        self.calls = 0

    def search(self, query, *, max_results=5, include_domains=None):
        self.calls += 1
        return [SearchResult(url=f"https://{self.name}.example/x", title="t", snippet="s")]


def test_live_search_until_the_monthly_limit_then_demo():
    live, demo, counter = Fake("tavily"), Fake("offline"), MemoryUsageCounter()
    now = datetime(2026, 12, 2, tzinfo=UTC)
    s = BudgetedSearch(live, demo, counter, monthly_limit=2, now=lambda: now)
    s.search("a")
    s.search("b")
    assert evidence_mode(s) == "live" and s.remaining() == 0
    s.search("c")
    assert (live.calls, demo.calls) == (2, 1)
    assert evidence_mode(s) == "demo_paused" and s.name == "offline"


def test_a_new_month_starts_a_new_count():
    counter = MemoryUsageCounter()
    counter.add(month_key(datetime(2026, 11, 30, tzinfo=UTC)), 900)
    live = Fake("tavily")
    s = BudgetedSearch(
        live, Fake("offline"), counter, 900, now=lambda: datetime(2026, 12, 1, tzinfo=UTC)
    )
    s.search("q")
    assert live.calls == 1


def test_demo_mode_without_live_search():
    assert evidence_mode(Fake("offline")) == "demo"
    assert evidence_mode(Fake("tavily")) == "live"


@pytest.mark.parametrize(
    ("url", "demo"),
    [
        ("https://exchange.demo.test/quotes/TATAMOTORS", True),
        ("https://demo.test/x", True),
        ("https://www.nseindia.com/get-quotes", False),
        ("https://notdemo.test.example.com/", False),
    ],
)
def test_demo_urls(url, demo):
    assert is_demo_url(url) is demo


@mock_aws
def test_dynamo_counter_is_atomic_and_expires():
    db = boto3.resource("dynamodb", region_name="ap-southeast-2")
    table = db.create_table(
        TableName="usage",
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    c = DynamoUsageCounter(table)
    assert c.get("search#2026-12") == 0
    assert c.add("search#2026-12") == 1
    assert c.add("search#2026-12", 4) == 5
    assert "expires_at" in table.get_item(Key={"id": "search#2026-12"})["Item"]
