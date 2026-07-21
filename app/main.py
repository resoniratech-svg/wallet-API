import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import router

# Setup File and Console Logging
log_file = settings.logs_path / "app.log"
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("apple_wallet_app")

app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise FastAPI Web Service for generating, signing, and serving Apple Wallet .pkpass files.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
async def startup_event():
    logger.info("Initializing Apple Wallet Pass Generator Service...")
    logger.info(f"Pass Type ID: {settings.PASS_TYPE_IDENTIFIER}")
    logger.info(f"Team ID: {settings.TEAM_IDENTIFIER}")

    logger.info(f"P12 Certificate: {settings.P12_PATH}")
    logger.info(f"WWDR Certificate: {settings.WWDR_CERT_PATH}")

    logger.info(f"Output Directory: {settings.output_path}")

    if not Path(settings.P12_PATH).exists():
        logger.warning("pass.p12 not found!")

    if not Path(settings.WWDR_CERT_PATH).exists():
        logger.warning("AppleWWDRCA.cer not found!")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
