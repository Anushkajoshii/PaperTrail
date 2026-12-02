"""Who appears publicly. Checks are private by default; see ADR-020.

A creator's page, comparisons and their Claim Ledger calls are public only when the creator is
on the checked-in list in ``content/public_creators.yaml``. An admin can also approve a single
ledger call. Any visitor can still check any content, but that cannot put anyone's name on a
public page.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from papertrail.ledger.models import LedgerEntry
from papertrail.store.checks import normalize_handle

DEFAULT_LIST = Path(__file__).parent / "content" / "public_creators.yaml"
NOT_PUBLIC_MESSAGE = (
    "PaperTrail shows creator pages only for creators on its public list. Other checks stay "
    "private and can be opened only by someone with their link."
)


@lru_cache
def load_public_creators(path: str | None = None) -> frozenset[str]:
    data = yaml.safe_load(Path(path or DEFAULT_LIST).read_text(encoding="utf-8")) or {}
    return frozenset(normalize_handle(h) for h in data.get("creators") or [] if str(h).strip())


class Visibility:
    def __init__(self, creators: frozenset[str] | set[str]) -> None:
        self.creators = frozenset(normalize_handle(h) for h in creators)

    def creator(self, handle: str | None) -> bool:
        return bool(handle) and normalize_handle(handle) in self.creators

    def entry(self, entry: LedgerEntry) -> bool:
        return entry.approved or self.creator(entry.creator)
