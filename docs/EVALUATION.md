# How PaperTrail is evaluated

Accuracy claims are only worth something if they are measured honestly. This page explains the
golden sets, the labelling rubric, every metric, and how to run evals.

## Quick start

```bash
make eval-smoke     # 15 claims, offline, with the regression gate (what CI runs on every PR)
make eval           # all 95 claims with the configured LLM provider
make eval-compare   # side-by-side table of saved runs (evals/reports/model-comparison.md)
```

Reports are written to `evals/reports/<provider>-<split>.md` (and `.json`). Every report says
which provider, models and prompt versions produced it.

> **Offline (mock) numbers are not model accuracy.** With `PAPERTRAIL_LLM_PROVIDER=mock`, verdicts
> come from simple number-matching rules. That run is a *regression baseline* that catches code
> changes that break behaviour. Real-model results come from running the same sets with
> `groq` (free), `anthropic` or `bedrock`.

## The golden sets (`evals/golden/`)

| Set | Size | What it tests |
|---|---|---|
| `verdicts.yaml` | 95 claims (15 in the smoke split): 24 supported, 24 contradicted, 23 misleading, 24 not verifiable; 59 English, 23 Hinglish, 13 Hindi | The judge, given a **fixed** set of evidence passages, separately from search quality |
| `extraction.yaml` | 20 transcripts, 55 gold claims | Finding the checkable claims, with the right type, and nothing else |
| `rulebook.yaml` | 52 sentences | The deterministic SEBI red-flag rules, including look-alike negatives |

Coverage: all four verdict labels; English, Hinglish and Hindi; conflicting and irrelevant
sources; a social post repeating a claim; a prompt-injection passage; private claims; future
predictions; registered and not-found credentials. Version 2 (Part 13) adds harder cases:
- lakh vs crore unit confusion
- a segment's growth presented as total growth
- net NPA presented as all bad loans
- one-off gains
- start dates cherry-picked from market lows
- outdated or conflicting sources, rumours and undated "yesterday" claims

**Honesty notes.**
- **Synthetic data:** companies are fictional and evidence uses `.eval.test` URLs, so nothing
  describes a real company or person.
- **One annotator:** labels were assigned by one annotator using the rubric below. There is no
  second annotator or agreement score yet, so treat small differences between models with
  caution.
- **No real SEBI-order claims:** the plan to add real claims from public SEBI orders was dropped
  on purpose. Those orders name real people, and PaperTrail's test data should never attach
  verdicts to real individuals.
- **The rulebook set is not held out:** the 20 new rulebook sentences were written together with
  fixes to the rules (negations such as "returns are not guaranteed", and look-alikes such as a
  family WhatsApp group). So the rulebook score shows the rules handle these patterns, not how
  they would do on unseen text.

## Labelling rubric

Label each claim **using only the evidence given**:

| Label | Use when |
|---|---|
| supported | Reliable evidence directly confirms the specific facts (numbers, dates, names). |
| contradicted | Reliable evidence directly states something incompatible. |
| misleading | Partly or technically true, but missing context changes the meaning: a cherry-picked period, losses or fees left out, a segment presented as the whole market, or guaranteed returns presented as normal. |
| not_verifiable | Not enough reliable evidence, private facts, opinions in blogs, or predictions about the future. |

Each evidence passage also gets a gold stance: `supports`, `contradicts`, `context` or
`irrelevant`.

## Metrics, in plain English

| Metric | What it means |
|---|---|
| Verdict accuracy | Share of claims where PaperTrail's verdict equals the gold label. |
| Macro-F1 | Average of per-label F1 scores, so rare labels count as much as common ones. |
| Confusion matrix | Which labels get mixed up with which, e.g. "misleading" judged as "supported". |
| Evidence stance accuracy | Share of passages given the right role (supports / contradicts / context / irrelevant). |
| Citation validity | For supported/contradicted verdicts: are all cited passages really the right kind? |
| Calibration error (ECE) | When PaperTrail says "80% confident", is it right about 80% of the time? Lower is better. |
| Extraction recall | Share of gold claims found. "Strict" also requires the right claim type. |
| Extraction precision | Share of extracted claims that are real gold claims. |
| Rulebook micro-F1 | How well the red-flag rules hit the expected flags without false alarms. |
| Accusatory wording rate | Must be 0%: explanations never call anyone a scammer, liar or fraud. |
| Latency p50 / p95 | Typical and slow-case time for the judge per claim. |
| Cost per verdict | Estimated LLM cost from token usage. |

## The regression gate

`evals/baselines/mock-smoke.json` stores the headline metrics of the offline smoke run. CI fails
a pull request if any of these drops by more than 5 points, or if any explanation uses accusatory
wording:

- verdict accuracy and macro-F1
- evidence stance accuracy
- strict extraction recall
- rulebook micro-F1

After a deliberate improvement, update the baseline:

```bash
uv run python -m papertrail.evaluation --split smoke --write-baseline evals/baselines/mock-smoke.json
```

## Real-model evals

- **Free, locally:** set `PAPERTRAIL_LLM_PROVIDER=groq` and `PAPERTRAIL_GROQ_API_KEY` in
  `.env`, then `make eval`. Pick models with `PAPERTRAIL_EXTRACT_MODEL` and
  `PAPERTRAIL_JUDGE_MODEL`, give each run a name with `--name`, and compare runs with
  `make eval-compare`.
- **Claude:** set `PAPERTRAIL_LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY`, then `make eval`.
- **In GitHub Actions:** add the `ANTHROPIC_API_KEY` repository secret, then run the manual
  **Eval (real model)** workflow. It never runs automatically, so it cannot spend money by
  surprise.

## Live speed

Speed is measured on the live site, not in the eval harness, because it depends on real search
and free-tier rate limits. The latest run (10 real claims, 3 Dec 2026, live Tavily search):
p50 11.6 s and p95 27.9 s end to end, all checks completed, no demo sources. A four-claim
Hinglish post (5 runs, 7 Dec 2026) takes p50 59.7 s and p95 69.9 s: the judge step waits on
Groq's free-tier token-per-minute limit. Details:
[evals/reports/live-latency-2026-12-03.md](../evals/reports/live-latency-2026-12-03.md).

## Adding items

Add to the YAML files, keep URLs on `.eval.test`, write a one-line `why`, and run `make test`.
The loader rejects unknown labels, dangling evidence ids and anchors that are not in the text.
