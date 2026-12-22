import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.models import NumberSequence


def next_sequence(db: Session, tenant_id: uuid.UUID, kind: str, *, year: int = 0) -> int:
    stmt = (
        select(NumberSequence)
        .where(NumberSequence.tenant_id == tenant_id, NumberSequence.kind == kind, NumberSequence.year == year)
        .with_for_update()
    )
    sequence = db.scalar(stmt)
    if sequence is None:
        sequence = NumberSequence(tenant_id=tenant_id, kind=kind, year=year, value=1)
        db.add(sequence)
    else:
        sequence.value += 1
    db.flush()
    return sequence.value


def next_number(db: Session, tenant_id: uuid.UUID, kind: str, prefix: str, *, yearly: bool = False) -> str:
    """Generate a per-tenant document number using a locked counter row."""
    year = datetime.now(timezone.utc).year if yearly else 0
    value = next_sequence(db, tenant_id, kind, year=year)
    if yearly:
        return f"{prefix}-{year}-{value:05d}"
    return f"{prefix}-{value:06d}"
