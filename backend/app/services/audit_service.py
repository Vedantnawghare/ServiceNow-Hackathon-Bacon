from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.support import InAppNotification


def record_audit_log(
    db: Session,
    *,
    actor_user_id: Optional[int],
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    log = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=details or {},
    )
    db.add(log)


def create_in_app_notification(
    db: Session,
    *,
    user_id: int,
    title_en: str,
    title_hi: str,
    body_en: str,
    body_hi: str,
    link_path: Optional[str] = None,
) -> InAppNotification:
    notif = InAppNotification(
        user_id=user_id,
        title_en=title_en,
        title_hi=title_hi,
        body_en=body_en,
        body_hi=body_hi,
        link_path=link_path,
    )
    db.add(notif)
    return notif
