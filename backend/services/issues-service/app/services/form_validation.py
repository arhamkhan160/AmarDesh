"""Validates `structured_data` against a category's `form_schema` — a small,
custom convention (spec §5), not full JSON Schema, kept as a short readable
function rather than a general-purpose schema engine."""

from typing import Any


class FormValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__(f"Invalid structured_data: {errors}")


def validate_structured_data(form_schema: dict[str, Any], structured_data: dict[str, Any]) -> None:
    errors: list[str] = []

    for field in form_schema.get("fields", []):
        key = field["key"]
        required = field.get("required", False)
        value = structured_data.get(key)

        if value is None or value == "":
            if required:
                errors.append(f"'{key}' is required")
            continue

        field_type = field["type"]
        if field_type == "select":
            options = field.get("options", [])
            if value not in options:
                errors.append(f"'{key}' must be one of {options}")
        elif field_type == "multiselect":
            options = field.get("options", [])
            if not isinstance(value, list) or any(v not in options for v in value):
                errors.append(f"'{key}' must be a list of values from {options}")
        elif field_type == "number":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                errors.append(f"'{key}' must be a number")
        elif field_type == "boolean":
            if not isinstance(value, bool):
                errors.append(f"'{key}' must be true/false")
        elif field_type == "text":
            if not isinstance(value, str):
                errors.append(f"'{key}' must be text")

    if errors:
        raise FormValidationError(errors)
