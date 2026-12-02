# ADR-020: Checks are private by default; public records need a list or an approval

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

Anyone could type any handle on the check form. That check then appeared on a public creator
page, in comparisons, and as a stock call in the public Claim Ledger under that name. Two
problems follow:

- **Defamation risk.** A visitor could attach invented or misattributed "stock calls" to a real
  person's name on a public page, with PaperTrail's verdicts next to it.
- **Junk.** Test checks and demo rows filled the public ledger.

ADR-003 already says verdicts are about claims, not people. Publishing a person's record is a
bigger step than checking a piece of content, and it needs a deliberate decision.

## Decision

- **A check is private.** It can be opened only by someone with its link (the id is random).
  Checking content about anyone is still allowed.
- **Creator pages, comparisons and the public ledger** show only creators on a checked-in list,
  `papertrail/content/public_creators.yaml`. Adding a name goes through a reviewed pull request.
  The list starts empty.
- **An admin can approve a single stock call** (`python -m papertrail.ledger approve led_...`)
  without publishing the creator's whole record. There is deliberately no web endpoint for this.
- Private calls are still tracked and settled, so approving one later shows its full history.
- The result page links to a creator page only when that page exists.

## Consequences

- ✅ No visitor can put a real person's name on a public PaperTrail page.
- ✅ Test and demo checks never reach the public ledger.
- ➖ Public pages stay empty until someone curates the list. That is intended.
- ➖ Approval is a command-line step for the project owner, not a moderation UI.
