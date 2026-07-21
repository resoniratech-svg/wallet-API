from typing import List, Optional
from pydantic import BaseModel, Field


class CustomFieldSchema(BaseModel):
    key: str
    label: str
    value: str
    changeMessage: Optional[str] = None


class BarcodeSchema(BaseModel):
    format: str = Field("PKBarcodeFormatQR", description="PKBarcodeFormatQR, PKBarcodeFormatPDF417, PKBarcodeFormatCode128")
    message: str
    altText: Optional[str] = None


class PassGenerationRequest(BaseModel):
    pass_type: str = Field("storeCard", description="Pass style: storeCard, event, coupon, generic, boardingPass")
    title: str = Field("Alex Johnson", description="Pass primary title / holder name")
    subtitle: str = Field("VIP Member", description="Secondary title / status")
    detail: str = Field("Points: 2,500", description="Auxiliary detail")
    barcode: Optional[BarcodeSchema] = None
    custom_fields: Optional[List[CustomFieldSchema]] = None
