from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.seed import seed_demo_database
from app.database.session import active_db_dialect, get_db
from app.integrations.servicenow import ServiceNowAdapter
from app.models.users import Department, User
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    adapter = ServiceNowAdapter()
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "demo_mode": settings.DEMO_MODE,
        "database_dialect": active_db_dialect,
        "servicenow_mode": "live" if adapter.is_live_configured else "simulation",
    }


@router.get("/departments")
def list_departments(db: Session = Depends(get_db)) -> list[dict]:
    depts = db.query(Department).order_by(Department.name.asc()).all()
    return [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "name_hi": d.name_hi,
            "support_email": d.support_email,
        }
        for d in depts
    ]


@router.post("/demo/reset")
def reset_demo_environment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    if not settings.DEMO_MODE or settings.APP_ENV == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo reset is restricted to development/demo mode.",
        )
    result = seed_demo_database(db, force=True)
    return {"status": "reset_complete", **result}
