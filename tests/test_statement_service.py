import pytest

from src.statement_service import StatementRequest, export_statement


class UsageOnlyClient:
    def __init__(self, points):
        self.points = points
        self.generated = False

    def usage_timeseries(self):
        return {"ok": True, "data": {"buckets": self.points}}

    def generate(self, markdown):
        self.generated = True
        return {"ok": True, "data": {"markdown": markdown}}


def test_usage_buckets_are_rendered_into_statement():
    client = UsageOnlyClient([{"period": "2026-10", "value": 3}])
    result = export_statement(client, StatementRequest("tools", "2026-10"))
    assert result["ok"] is True
    assert client.generated is True


def test_empty_usage_does_not_create_blank_statement():
    client = UsageOnlyClient([])
    with pytest.raises(ValueError, match="at least one usage point"):
        export_statement(client, StatementRequest("tools", "2026-10"))
    assert client.generated is False
