"""AWS Lambda entry point for the API (and the web app): API Gateway -> Lambda -> Mangum.

Secrets are loaded from SSM before the settings are read. In AWS the store is DynamoDB, the
queue is SQS and uploads go to S3 (all chosen by environment variables set in Terraform).

A scheduled EventBridge "warm-up" event every 10 minutes during Indian working hours keeps one
instance ready, so the first visitor does not wait for a cold start. It does no work.
"""

from typing import Any

from mangum import Mangum

from papertrail.api.web import create_root_app
from papertrail.aws.secrets import load_secrets_from_env

load_secrets_from_env()
_http = Mangum(create_root_app(), lifespan="off")


def is_warmup(event: Any) -> bool:
    return isinstance(event, dict) and (
        event.get("warmup") is True or event.get("source") == "aws.events"
    )


def handler(event: Any, context: Any) -> Any:
    if is_warmup(event):
        return {"warm": True}
    return _http(event, context)
