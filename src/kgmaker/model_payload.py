"""One versioned estimate of the exact JSON delivered to a host model."""
from __future__ import annotations

import hashlib

from .analysis_model import canonical

VERSION = 1
ESTIMATOR = "utf8-json-ceil4-v1"


def render(value: dict) -> str:
    return canonical(value) + "\n"


def size(value: dict) -> int:
    return len(render(value).encode("utf-8"))


def estimate(value: dict) -> int:
    return (size(value) + 3) // 4


def rendered_digest(value: dict) -> str:
    return hashlib.sha256(render(value).encode("utf-8")).hexdigest()


def settle(value: dict, key: str = "token_estimate") -> int:
    """Include the estimate's own decimal digits in the final estimate."""
    value[key] = 0
    while (cost := estimate(value)) != value[key]:
        value[key] = cost
    return cost
