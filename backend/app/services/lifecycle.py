from typing import Any, Callable, List, Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.schemas.lifecycle import BulkActionOut, BulkItemResult, Visibility
from app.services.audit import write_audit


def apply_is_active_visibility(stmt: Any, count_stmt: Any, column: Any, visibility: Visibility):
    if visibility == "active":
        return stmt.where(column.is_(True)), count_stmt.where(column.is_(True))
    if visibility == "archived":
        return stmt.where(column.is_(False)), count_stmt.where(column.is_(False))
    return stmt, count_stmt


def bulk_set_active(
    db: Session,
    *,
    model: Any,
    ids: Sequence[int],
    active: bool,
    actor_user_id: Optional[int],
    entity_type: str,
) -> BulkActionOut:
    succeeded: List[int] = []
    failed: List[BulkItemResult] = []
    action = "unarchive" if active else "archive"
    for entity_id in ids:
        row = db.get(model, entity_id)
        if not row:
            failed.append(BulkItemResult(id=entity_id, ok=False, detail="Not found"))
            continue
        row.is_active = active
        write_audit(
            db,
            actor_user_id=actor_user_id,
            action=f"{entity_type}.{action}",
            entity_type=entity_type,
            entity_id=str(entity_id),
            summary=f"{'Restored' if active else 'Archived'} {entity_type} #{entity_id}",
        )
        succeeded.append(entity_id)
    db.flush()
    return BulkActionOut(succeeded=succeeded, failed=failed)


def bulk_delete(
    db: Session,
    *,
    ids: Sequence[int],
    actor_user_id: Optional[int],
    entity_type: str,
    delete_one: Callable[[Session, int], None],
) -> BulkActionOut:
    succeeded: List[int] = []
    failed: List[BulkItemResult] = []
    for entity_id in ids:
        try:
            delete_one(db, entity_id)
            write_audit(
                db,
                actor_user_id=actor_user_id,
                action=f"{entity_type}.delete",
                entity_type=entity_type,
                entity_id=str(entity_id),
                summary=f"Deleted {entity_type} #{entity_id}",
            )
            succeeded.append(entity_id)
        except (NotFoundError, ConflictError) as exc:
            failed.append(BulkItemResult(id=entity_id, ok=False, detail=str(exc)))
        except Exception as exc:  # noqa: BLE001
            failed.append(BulkItemResult(id=entity_id, ok=False, detail=str(exc)))
    db.flush()
    return BulkActionOut(succeeded=succeeded, failed=failed)


def count_related(db: Session, model: Any, column: Any, entity_id: int) -> int:
    return int(db.scalar(select(func.count()).select_from(model).where(column == entity_id)) or 0)
