"""Small input checks. Each raises Invalid with the field name and an error code
that the website translates into the user's language."""
import re

from .data.redflags import RED_FLAGS
from .engine.assess import DURATIONS, HISTORY, SEVERITIES


class Invalid(Exception):
    def __init__(self, field, code):
        self.field, self.code = field, code


def text(data, field, low=0, high=200):
    value = data.get(field)
    value = "" if value is None else value
    if not isinstance(value, str):
        raise Invalid(field, "invalid")
    value = value.strip()
    if len(value) < low:
        raise Invalid(field, "required" if not value else "too_short")
    if len(value) > high:
        raise Invalid(field, "too_long")
    return value


def whole(data, field, low, high, code="invalid"):
    value = data.get(field)
    if value is None or value == "":
        raise Invalid(field, "required")
    if isinstance(value, bool) or not re.fullmatch(r"\d{1,4}", str(value).strip()) or not low <= int(value) <= high:
        raise Invalid(field, code)
    return int(value)


def choice(data, field, options):
    value = data.get(field)
    if not isinstance(value, str) or value not in options:
        raise Invalid(field, "required" if not value else "invalid")
    return value


def many(data, field, options):
    value = data.get(field) or []
    if not isinstance(value, list) or any(not isinstance(v, str) or v not in options for v in value):
        raise Invalid(field, "invalid")
    return list(dict.fromkeys(value))


def email(data, field="email"):
    value = text(data, field, 1, 254).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", value):
        raise Invalid(field, "email")
    return value


def password(data, field="password"):
    value = data.get(field)
    if not isinstance(value, str) or not value:
        raise Invalid(field, "required")
    if len(value) < 8 or not re.search(r"\d", value) or not re.search(r"[^\W\d_]", value):
        raise Invalid(field, "password")
    if len(value) > 128:
        raise Invalid(field, "too_long")
    return value


def temperature(data):
    """Returns Celsius, or None when left blank."""
    value = data.get("temperature")
    if value is None or value == "":
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise Invalid("temperature", "temperature")
    celsius = (value - 32) * 5 / 9 if data.get("unit") == "F" else value
    if not 30 <= celsius <= 45:       # also rejects NaN
        raise Invalid("temperature", "temperature")
    return round(celsius, 1)


def assessment(data, symptom_ids, matcher):
    free = text(data, "text", 0, 1000)
    flags = many(data, "redFlags", RED_FLAGS)
    clean = {
        "redFlags": flags,
        "symptoms": many(data, "symptoms", symptom_ids),
        "text": free,
        "temperatureC": temperature(data),
        "history": many(data, "history", HISTORY),
        "historyNote": text(data, "historyNote", 0, 500),
    }
    clean["fromText"] = [s for s in matcher(free) if s not in clean["symptoms"]] if free else []
    clean["symptoms"] += clean["fromText"]
    return clean


def assessment_details(data, clean):
    """Only checked once emergencies are ruled out, so a missing age never delays a warning."""
    if not clean["symptoms"] and (clean["temperatureC"] or 0) < 38:
        raise Invalid("symptoms", "symptoms_unclear" if clean["text"] else "symptoms")
    clean["duration"] = choice(data, "duration", DURATIONS)
    clean["severity"] = choice(data, "severity", SEVERITIES)
    clean["age"] = whole(data, "age", 0, 120, "age")
    return clean
