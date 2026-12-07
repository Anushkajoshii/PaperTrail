# Deploying PaperTrail to AWS

The web app is served by Vercel, which forwards `/api` to the backend on AWS: three Lambda
functions (API, worker, ledger). Everything is pay-per-use, so an idle deployment costs close to
nothing, and free tiers (Groq, Tavily, Alpha Vantage) provide the AI, search and prices.

```mermaid
flowchart LR
    B[Browser] --> V[Vercel<br/>React app, static]
    V -->|"/api/* rewrite"| G[API Gateway<br/>HTTP API, throttled]
    G --> A[API Lambda<br/>FastAPI]
    WU[EventBridge<br/>every 5 min, IST daytime] -->|warm-up| A
    A -->|save check| D[(DynamoDB<br/>checks, TTL 180 days)]
    A -->|upload| S3[(S3<br/>uploads, deleted after 7 days)]
    A -->|queue job| Q[[SQS jobs]]
    Q -->|1 message = 1 check| W[Worker Lambda<br/>LangGraph agent]
    Q -.->|after 3 failures| DLQ[[Dead-letter queue]]
    EB[EventBridge<br/>weekdays 17:00 IST] --> L[Ledger Lambda<br/>settles stock calls] --> LT[(DynamoDB<br/>ledger)]
    L --> AV[Alpha Vantage<br/>prices]
    W -->|stock calls| LT
    W --> D
    W --> LLM[Groq free tier<br/>gpt-oss models]
    W --> T[Whisper on Groq]
    W --> S[Tavily search, trusted<br/>finance sites first<br/>+ safe page fetch]
    S <-->|monthly budget| UT[(DynamoDB<br/>search usage)]
    SSM[(SSM Parameter Store<br/>encrypted keys)] -.-> A & W & L
    GH[GitHub Actions] -->|OIDC, no stored keys| ECR[(ECR image)] --> A & W & L
```

## What it costs

On the AWS Free plan nothing is charged to a card: usage comes out of the free credits, and the
account can't be billed unless you choose to upgrade. Estimated monthly use for a portfolio demo
(a few hundred checks):

| Service | What it does | Expected monthly |
|---|---|---|
| Lambda (arm64) | API, worker and the daily ledger job | ~$0 (well inside the free allowance) |
| EventBridge | Daily ledger schedule | $0 |
| API Gateway HTTP API | The public URL | ~$0.01 |
| DynamoDB on-demand | Stores checks | ~$0.01 |
| SQS | Job queue | ~$0 |
| S3 | Uploads (auto-deleted after 7 days) and Terraform state | ~$0.01 |
| ECR | Container image (last 5 kept) | ~$0.05 |
| CloudWatch Logs | Logs kept 14 days | ~$0.01 |
| SSM Parameter Store | Encrypted keys (standard tier) | $0 |
| AWS Budgets | Email alerts | $0 (first two budgets) |
| Groq | AI models and speech to text | $0 (free tier) |
| Tavily | Live web search | $0 (free tier: 1,000 searches a month; PaperTrail pauses live search at 900) |

Nothing runs all the time (no servers, NAT gateways or load balancers), so idle cost stays near
zero. API Gateway throttling (10 requests a second) and a worker concurrency of 2 cap the worst
case.

## One-time setup

You need the AWS CLI (signed in with `aws login --profile portfolio`), Docker Desktop and
Terraform.

1. **Create the Terraform state bucket** (stores what Terraform created):

   ```bash
   cd infra/bootstrap
   AWS_PROFILE=portfolio terraform init
   AWS_PROFILE=portfolio terraform apply
   terraform output -raw backend_config > ../backend.hcl   # git-ignored
   cd ../..
   ```

2. **Set your budget email** (optional but recommended):

   ```bash
   cp infra/terraform.tfvars.example infra/terraform.tfvars   # git-ignored; edit the email
   ```

3. **Preview** what will be created. This creates nothing:

   ```bash
   make plan
   ```

4. **Deploy.** This builds the image, pushes it, and shows the plan again. Type `yes` to
   confirm:

   ```bash
   make deploy
   ```

   The last line prints the live URL. The API docs are at `<url>/api/docs`.

5. **Store the Groq key** in AWS (read from your local `.env`, and never printed):

   ```bash
   AWS_PROFILE=portfolio uv run python scripts/push_secrets.py
   ```

   New Lambda instances pick it up automatically. To apply it at once, run `make deploy` again.

6. **Turn on automatic deploys from GitHub.** In the repository, go to **Settings → Secrets and
   variables → Actions → Variables** and add:
   - `AWS_DEPLOY_ROLE_ARN`: the output of `terraform -chdir=infra output -raw github_deploy_role_arn`
   - `APP_URL`: the live URL

   From then on, every merge to `main` that passes CI is built and deployed automatically. The
   GitHub workflow gets short-lived AWS credentials through OIDC and can only push the image
   and update the two functions.

   The deploy role trusts GitHub's **immutable** OIDC subject (owner and repository with their
   numeric ids, e.g. `repo:owner@123/name@456:ref:refs/heads/main`). If deploys fail with
   "Not authorized to perform sts:AssumeRoleWithWebIdentity", compare
   `gh api repos/OWNER/REPO/actions/oidc/customization/sub` with `github_oidc_subject`.

## Everyday commands

| Command | What it does |
|---|---|
| `make plan` | Show what would change in AWS (creates nothing) |
| `make deploy` | Build, push and apply (asks you to confirm) |
| `make destroy` | Remove every PaperTrail resource (asks you to confirm) |

## Switching the AI provider

`llm_provider` in `infra/terraform.tfvars` chooses the model backend:

- `groq` (default): free open models. The key lives in SSM.
- `mock`: no AI calls. Useful if the Groq key is missing.
- `bedrock`: Claude on Amazon Bedrock, once AWS grants the account access to Anthropic models.
  The worker role then also needs `bedrock:InvokeModel`.

## Troubleshooting

- **A check stays "queued":** look at the worker logs in CloudWatch
  (`/aws/lambda/papertrail-prod-worker`) and the dead-letter queue (`jobs_dlq_url` output).
- **"Set PAPERTRAIL_GROQ_API_KEY":** the key isn't in SSM yet (step 5).
- **Uploads over 4 MB are rejected:** Lambda limits request size. Use subtitles (.srt/.vtt) or a
  shorter clip.
- **Terraform wants to change `image_uri`:** it doesn't. Images are owned by CI after the first
  deploy (`ignore_changes`), so `make deploy` never rolls back a newer version.
- **Region:** the Free plan project is fixed to Sydney (`ap-southeast-2`). Everything,
  including the Terraform state, lives there.

## Short URL (Vercel)

The public address is **https://papertrail-aj.vercel.app**. Vercel's free tier serves the web
app as static files, so the first page loads without waiting for a Lambda cold start, and
`vercel.json` rewrites `/api/*` to the API Gateway URL. The app calls `/api` on its own origin,
so no CORS setup is needed. The API Gateway URL keeps working as well.

## Cold starts

The web app is static on Vercel, so the home page loads in about 0.24 s from Vercel's cache. Only
the first API call after an idle spell can be slow, because AWS Lambda starts a new instance of
the API (3.5–5.3 s for this container image).

A scheduled no-op call keeps one API instance warm from 08:30 to 20:25 IST, every day
(`aws_cloudwatch_event_rule.api_warmup`). Measured on 3 Dec 2026 from the Lambda logs and the
public URL:

| | Before | After |
|---|---|---|
| Warm-up schedule | Every 10 minutes, weekdays | Every 5 minutes, every day |
| Pings that found a warm instance | 0 of 16 (Lambda reclaimed idle instances in under 10 minutes) | 7 of 7 (one instance served them all) |
| First API call through papertrail-aj.vercel.app | 5.1 s | 0.97 s |
| Later API calls | 0.4–0.8 s | 0.5–0.6 s |
| API start-up imports (local, production mode) | 706 ms | 492 ms (the API no longer loads the agent) |

Lambda does not promise how long an idle instance lives, so an occasional cold start can still
happen, especially outside the warm-up hours. Provisioned concurrency would remove them but
costs money, so it is not used.
