from fastapi import APIRouter

from app.routes.health import router as health_router
from app.routes.wallet import router as wallet_router

router = APIRouter()

router.include_router(health_router)
router.include_router(wallet_router)
