"""Generic pagination metadata helper."""

import math
from pydantic import BaseModel


class PageMeta(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    has_next: bool
    has_prev: bool


def build_page_meta(total: int, page: int, page_size: int) -> PageMeta:
    pages = max(1, math.ceil(total / page_size)) if page_size > 0 else 1
    return PageMeta(
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        has_next=page < pages,
        has_prev=page > 1,
    )
