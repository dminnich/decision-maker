import logging
import re
import sys
import time
from typing import Any

import structlog


SENSITIVE_PATTERNS = [
    (re.compile(r"dm_[A-Za-z0-9_-]{10,}"), "dm_***"),
    (re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "***@***.***"),
    (re.compile(r"(?:token|key|password|secret)=([^\s&]+)", re.IGNORECASE), r"token=***"),
    (re.compile(r"/(?:vote|preview|verify)/[A-Za-z0-9_-]{10,}"), "/***redacted***"),
]


def censor_sensitive(value: str) -> str:
    for pattern, replacement in SENSITIVE_PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def censor_processor(_logger: Any, _method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    for key, value in event_dict.items():
        if isinstance(value, str):
            event_dict[key] = censor_sensitive(value)
    return event_dict


def add_timing_processor(_logger: Any, _method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    if "duration_ms" not in event_dict and "_start_time" in event_dict:
        start = event_dict.pop("_start_time")
        event_dict["duration_ms"] = round((time.monotonic() - start) * 1000, 2)
    return event_dict


def setup_logging(log_level: str = "INFO", log_output: str = "stdout") -> None:
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        add_timing_processor,
        censor_processor,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if log_output == "stdout":
        handler = logging.StreamHandler(sys.stdout)
    else:
        handler = logging.FileHandler(log_output)

    handler.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    logging.basicConfig(
        format="%(message)s",
        handlers=[handler],
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )
    for h in logging.root.handlers:
        h.setFormatter(formatter)
