from dataclasses import dataclass
from typing import Any

from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


@dataclass
class PageParams:
    page: int = 1
    size: int = 20
    sort: str | None = None
    order: str = "desc"
    q: str | None = None

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def page_params(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: str | None = Query(None),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    q: str | None = Query(None),
) -> PageParams:
    return PageParams(page=page, size=size, sort=sort, order=order, q=q)


def apply_sort(stmt: Select, model: Any, params: PageParams, allowed: set[str], default: Any) -> Select:
    column = getattr(model, params.sort) if params.sort and params.sort in allowed else default
    return stmt.order_by(column.asc() if params.order == "asc" else column.desc())


def paginate(db: Session, stmt: Select, params: PageParams) -> dict:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(db.scalars(stmt.offset(params.offset).limit(params.size)))
    return {
        "items": items,
        "total": total,
        "page": params.page,
        "size": params.size,
        "pages": max(1, (total + params.size - 1) // params.size),
    }
