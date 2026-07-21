from enum import Enum
from typing import List, Optional, Union
from pydantic import BaseModel, Field


class BarcodeFormat(str, Enum):
    QR = "PKBarcodeFormatQR"
    PDF417 = "PKBarcodeFormatPDF417"
    CODE128 = "PKBarcodeFormatCode128"
    AZTEC = "PKBarcodeFormatAztec"


class PassField(BaseModel):
    key: str
    label: str
    value: Union[str, int, float]
    changeMessage: Optional[str] = None
    textAlignment: Optional[str] = None


class Barcode(BaseModel):
    format: BarcodeFormat = BarcodeFormat.QR
    message: str
    messageEncoding: str = "iso-8859-1"
    altText: Optional[str] = None


class Location(BaseModel):
    latitude: float
    longitude: float
    altitude: Optional[float] = None
    relevantText: Optional[str] = None


class PassStructure(BaseModel):
    headerFields: Optional[List[PassField]] = None
    primaryFields: Optional[List[PassField]] = None
    secondaryFields: Optional[List[PassField]] = None
    auxiliaryFields: Optional[List[PassField]] = None
    backFields: Optional[List[PassField]] = None


class WalletPassModel(BaseModel):
    formatVersion: int = 1
    passTypeIdentifier: str
    serialNumber: str
    teamIdentifier: str
    organizationName: str
    description: str
    logoText: Optional[str] = None
    foregroundColor: Optional[str] = "rgb(255, 255, 255)"
    backgroundColor: Optional[str] = "rgb(15, 23, 42)"
    labelColor: Optional[str] = "rgb(148, 163, 184)"
    barcodes: Optional[List[Barcode]] = None
    locations: Optional[List[Location]] = None
    
    # Pass style structures
    storeCard: Optional[PassStructure] = None
    eventTicket: Optional[PassStructure] = None
    coupon: Optional[PassStructure] = None
    generic: Optional[PassStructure] = None
    boardingPass: Optional[PassStructure] = None
