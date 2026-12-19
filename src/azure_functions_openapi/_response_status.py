from collections.abc import Iterable


def response_model_status(statuses: Iterable[str]) -> str | None:
    """Choose the first success status that permits a body, or 200 if none are declared."""
    fallback: str | None = "200"
    for status in statuses:
        if status in {"204", "205"}:
            # A bodyless success still counts as an explicit success declaration.
            fallback = None
        elif status.isdigit() and 200 <= int(status) < 300:
            return status
    return fallback
