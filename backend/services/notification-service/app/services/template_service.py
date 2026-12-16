"""Renders a `notification_templates.body_template`'s `{{placeholder}}`
tokens against an event's payload (§4.5)."""

import re

_PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")


def render(template_text: str, payload: dict) -> str:
    return _PLACEHOLDER_RE.sub(lambda m: str(payload.get(m.group(1), m.group(0))), template_text)
