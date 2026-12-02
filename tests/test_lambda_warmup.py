from papertrail.api.lambda_handler import handler, is_warmup


def test_warmup_events_do_no_work():
    assert is_warmup({"warmup": True})
    assert is_warmup({"source": "aws.events", "detail-type": "Scheduled Event"})
    assert not is_warmup({"rawPath": "/api/health", "requestContext": {}})
    assert handler({"warmup": True}, None) == {"warm": True}
