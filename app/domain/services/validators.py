def require_non_empty(value: str, field: str) -> None:
    if value is None or not str(value).strip():
        raise ValueError(f"{field} is required")
