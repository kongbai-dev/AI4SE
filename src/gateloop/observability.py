from __future__ import annotations

import logging
import re


class RedactingFilter(logging.Filter):
    PATTERNS = (
        re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
        re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)\S+"),
        re.compile(r"(?i)(authorization:\s*bearer\s+)\S+"),
    )

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in self.PATTERNS:
            message = pattern.sub(
                lambda match: (match.group(1) if match.lastindex else "") + "[REDACTED]", message
            )
        record.msg = message
        record.args = ()
        return True


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.addFilter(RedactingFilter())
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
