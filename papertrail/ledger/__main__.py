"""Ledger admin commands.

    uv run python -m papertrail.ledger                 # the daily re-check, by hand (make ledger)
    uv run python -m papertrail.ledger approve led_x   # show one call in the public ledger
    uv run python -m papertrail.ledger unapprove led_x # hide it again

Calls are public only when the creator is on the public list or an admin approved them
(ADR-020). There is no web endpoint for approval on purpose.
"""

import argparse
import json
import logging
import sys
from datetime import date

from papertrail.config import get_settings
from papertrail.ledger.prices import get_price_provider
from papertrail.ledger.service import run_daily
from papertrail.ledger.store import LedgerStore, get_ledger_store


def set_approved(store: LedgerStore, entry_id: str, approved: bool) -> bool:
    entry = store.get(entry_id)
    if entry is None:
        return False
    store.save(entry.model_copy(update={"approved": approved}))
    return True


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI
    parser = argparse.ArgumentParser(description="Claim Ledger commands")
    sub = parser.add_subparsers(dest="cmd")
    for name in ("approve", "unapprove"):
        sub.add_parser(name).add_argument("entry_id")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    s = get_settings()
    store = get_ledger_store(s)
    if args.cmd in ("approve", "unapprove"):
        if not set_approved(store, args.entry_id, args.cmd == "approve"):
            print(f"No ledger entry {args.entry_id}")
            return 1
        print(f"{args.entry_id}: {'public' if args.cmd == 'approve' else 'private'}")
        return 0
    summary = run_daily(
        store, get_price_provider(s), date.today(), max_tickers=s.ledger_max_tickers_per_run
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
