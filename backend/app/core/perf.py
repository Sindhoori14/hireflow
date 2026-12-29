"""Small helpers for bounded pagination and query safety."""


def clamp_limit(limit: int, *, default: int = 20, maximum: int = 100) -> int:
    if limit <= 0:
        return default
    return min(limit, maximum)


def compute_offset(page: int, page_size: int) -> int:
    safe_page = max(1, page)
    return (safe_page - 1) * clamp_limit(page_size)
