from sqlalchemy.exc import IntegrityError

from app.core.errors import ConflictError


def raise_integrity_conflict(exc: IntegrityError) -> None:
    constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    raise ConflictError(
        "The operation conflicts with existing data or a database constraint",
        details={"constraint": constraint_name} if constraint_name else None,
    ) from exc
