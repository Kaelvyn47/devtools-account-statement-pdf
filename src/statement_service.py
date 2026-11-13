from __future__ import annotations

import json
import os
import sys
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class StatementRequest:
    account_label: str
    period: str


class InfraiClient:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request_path = "/" + path.lstrip("/")
        if self.base_url.endswith("/v1") and request_path.startswith("/v1/"):
            request_path = request_path[3:]
        url = f"{self.base_url}{request_path}"
        for attempt in range(3):
            request = Request(
                url,
                data=payload,
                method=method,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if status == 429 and attempt < 2:
                    retry_after = error.get("retry_after", 0)
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def usage_timeseries(self) -> dict[str, Any]:
        return self.request("GET", "/v1/account/usage/timeseries")

    def generate(self, markdown: str) -> dict[str, Any]:
        return self.request(
            "POST",
            "/v1/pdf/generate",
            {"markdown": markdown, "page_size": "A4", "orientation": "portrait", "store": False},
        )


def export_statement(client: InfraiClient, request: StatementRequest) -> dict[str, Any]:
    usage = client.usage_timeseries().get("data") or {}
    points = usage.get("buckets", []) if isinstance(usage, dict) else usage
    if not points:
        raise ValueError("statement requires at least one usage point")
    markdown = f"# Developer account statement\n\nAccount: {request.account_label}\nPeriod: {request.period}\n\nUsage points: {len(points)}\n"
    return client.generate(markdown)


def main() -> None:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise SystemExit("Set INFRAI_API_KEY before running the exporter")
    period = os.environ.get("STATEMENT_PERIOD", "current")
    result = export_statement(InfraiClient(key), StatementRequest("developer-tools", period))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
