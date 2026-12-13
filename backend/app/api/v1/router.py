from fastapi import APIRouter

from app.api.v1 import auth, counsellor, student, system

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(student.router)
api_router.include_router(counsellor.router)
api_router.include_router(system.router)
