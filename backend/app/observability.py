from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from flask import has_request_context, request, g


class RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if has_request_context():
            record.request_id = getattr(g, "request_id", None)
            record.method = request.method
            record.path = request.path
        else:
            record.request_id = None
            record.method = None
            record.path = None
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "msg": record.getMessage(),
        }
        if getattr(record, "request_id", None):
            payload["request_id"] = record.request_id
        if getattr(record, "method", None):
            payload["method"] = record.method
        if getattr(record, "path", None):
            payload["path"] = record.path
        if hasattr(record, "error_code") and record.error_code:
            payload["error_code"] = record.error_code
        if hasattr(record, "details") and record.details:
            payload["details"] = record.details
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger()
    root.setLevel(level)

    handler = logging.StreamHandler()
    handler.setLevel(level)
    handler.addFilter(RequestContextFilter())
    handler.setFormatter(JsonFormatter())

    # Replace default handlers for deterministic output
    root.handlers = [handler]
