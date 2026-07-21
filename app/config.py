from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # ==========================
    # Application
    # ==========================
    APP_NAME: str = "Apple Wallet Pass Generator"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ==========================
    # Apple Wallet
    # ==========================
    TEAM_IDENTIFIER: str
    PASS_TYPE_IDENTIFIER: str
    ORGANIZATION_NAME: str
    P12_PASSWORD: str

    # ==========================
    # Paths
    # ==========================
    P12_PATH: Path = BASE_DIR / "certificates" / "pass.p12"
    WWDR_CERT_PATH: Path = BASE_DIR / "certificates" / "AppleWWDRCA.cer"
    ASSETS_PATH: Path = BASE_DIR / "assets"
    TEMPLATE_PATH: Path = BASE_DIR / "templates"
    OUTPUT_PATH: Path = BASE_DIR / "generated"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def output_path(self) -> Path:
        p = self.OUTPUT_PATH if self.OUTPUT_PATH.is_absolute() else BASE_DIR / self.OUTPUT_PATH
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cert_path(self) -> Path:
        return self.P12_PATH if self.P12_PATH.is_absolute() else BASE_DIR / self.P12_PATH

    @property
    def wwdr_path(self) -> Path:
        return self.WWDR_CERT_PATH if self.WWDR_CERT_PATH.is_absolute() else BASE_DIR / self.WWDR_CERT_PATH

    @property
    def assets_path(self) -> Path:
        return self.ASSETS_PATH if self.ASSETS_PATH.is_absolute() else BASE_DIR / self.ASSETS_PATH

    @property
    def template_file_path(self) -> Path:
        p = self.TEMPLATE_PATH if self.TEMPLATE_PATH.is_absolute() else BASE_DIR / self.TEMPLATE_PATH
        if p.is_dir():
            return p / "pass.json"
        return p

    @property
    def logs_path(self) -> Path:
        p = BASE_DIR / "logs"
        p.mkdir(parents=True, exist_ok=True)
        return p

    # Aliases
    @property
    def CERTIFICATE_PASSWORD(self) -> str:
        return self.P12_PASSWORD

    @property
    def CERTIFICATE_PATH(self) -> Path:
        return self.P12_PATH

    @property
    def WWDR_CERTIFICATE_PATH(self) -> Path:
        return self.WWDR_CERT_PATH


settings = Settings()
