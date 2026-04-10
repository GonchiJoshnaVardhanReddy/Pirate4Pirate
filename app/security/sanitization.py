from __future__ import annotations

import re

DISALLOWED_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")
DISALLOWED_CONTROL_CHARS_BYTES = re.compile(rb"[\x00-\x08\x0B\x0C\x0E-\x1F]")


def request_has_disallowed_control_chars(text: str) -> bool:
    return bool(DISALLOWED_CONTROL_CHARS.search(text))


def body_has_disallowed_control_chars(body: bytes) -> bool:
    return bool(DISALLOWED_CONTROL_CHARS_BYTES.search(body))
