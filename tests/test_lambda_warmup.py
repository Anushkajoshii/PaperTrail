from papertrail.api.lambda_handler import handler, is_warmup


def test_warmup_events_do_no_work():
    assert is_warmup({"warmup": True})
    assert is_warmup({"source": "aws.events", "detail-type": "Scheduled Event"})
    assert not is_warmup({"rawPath": "/api/health", "requestContext": {}})
    assert handler({"warmup": True}, None) == {"warm": True}


def test_api_cold_start_does_not_load_the_agent():
    """In production (SQS) the API only queues jobs, so it must not import LangGraph."""
    import os
    import subprocess
    import sys

    env = {
        **os.environ,
        "PAPERTRAIL_QUEUE_MODE": "sqs",
        "PAPERTRAIL_SQS_QUEUE_URL": "https://sqs.ap-southeast-2.amazonaws.com/000000000000/x",
        "AWS_DEFAULT_REGION": "ap-southeast-2",
    }
    code = (
        "import sys, papertrail.api.lambda_handler; "
        "print(any(m.startswith(('langgraph', 'trafilatura')) for m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "False"
