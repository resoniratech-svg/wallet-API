from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class PassGenerationResponse(BaseModel):
    success: bool = True
    message: str = "Pass generated successfully"
    serial_number: str
    download_url: str
    file_size_bytes: int


class HealthCheckResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    pass_type_id: str
    team_id: str
    certificate_loaded: bool
    wwdr_loaded: bool
