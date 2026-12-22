import re

PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")


def normalize_phone(value: str | None) -> str | None:
    if not value:
        return value
    cleaned = re.sub(r"[\s\-()]", "", value)
    if not PHONE_RE.match(cleaned):
        raise ValueError("Invalid phone number")
    return cleaned
