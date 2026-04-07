from fastapi import APIRouter
from app.api.endpoints import lectures, login, users

router = APIRouter()

router.include_router(login.router, tags=["login"])
router.include_router(users.router, prefix="/users", tags=["users"])
router.include_router(lectures.router, prefix="/lectures", tags=["lectures"])
