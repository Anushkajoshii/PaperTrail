# Architecture Decision Records

Short notes on each significant design choice: the context, the decision, and its consequences.
New ADRs copy [000-template.md](000-template.md).

| ADR | Title | Status |
|---|---|---|
| [001](001-uploads-not-scraping.md) | Uploads, not scraping | Accepted |
| [002](002-pluggable-llm-with-offline-mock.md) | Pluggable LLM provider with offline mock | Accepted |
| [003](003-claims-not-people-verdict-language.md) | Verdicts about claims, never people | Accepted |
| [004](004-structured-output-validation-and-grounding.md) | Structured output, validation with retry, and quote grounding | Accepted |
| [005](005-per-step-model-selection.md) | A small model extracts, a stronger model judges | Accepted |
| [006](006-untrusted-web-content.md) | Treat every fetched page as hostile (SSRF + prompt injection) | Accepted |
| [007](007-transparent-source-quality.md) | Transparent, rule-based source quality scores | Accepted |
| [008](008-sebi-rulebook.md) | SEBI rulebook: verified rules vs AI potential concerns | Accepted |
| [009](009-sebi-register-snapshot.md) | SEBI register: minimal local snapshot, careful matching | Accepted |
| [010](010-langgraph-agent.md) | A LangGraph state machine with an evidence loop and a step guard | Accepted |
| [011](011-explainable-confidence.md) | Confidence is capped by evidence quality and always explained | Accepted |
| [012](012-evaluation-design.md) | Evaluation design: fixed-evidence judge evals, honest baselines, a CI gate | Accepted |
| [013](013-async-api-and-adapters.md) | Asynchronous API with swappable store, queue and upload adapters | Accepted |
| [014](014-web-frontend.md) | React web app with types generated from the API contract | Accepted |
| [015](015-reports.md) | Reports as print-ready HTML and Markdown, not server-side PDF | Accepted |
| [016](016-serverless-aws-on-free-tier.md) | Serverless AWS deployment that costs ~$0, with a free AI provider | Accepted |
| [017](017-tracing-and-cost.md) | Tracing and cost per check, with a no-op default | Accepted |
| [018](018-ledger-and-profiles-without-a-score.md) | Claim Ledger settled by rules, and creator profiles without a single score | Accepted |
| [019](019-golden-set-v2-and-model-comparison.md) | Golden set v2 and a model comparison, without tuning on the test set | Accepted |
| [020](020-private-by-default.md) | Checks are private by default; public records need a list or an approval | Accepted |
| [021](021-whisper-on-groq-for-speech.md) | Speech to text with Whisper on Groq, because the AWS Free plan blocks Transcribe | Accepted |
