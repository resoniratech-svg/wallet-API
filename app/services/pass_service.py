import json
import logging
import shutil
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

from app.config import settings
from app.models.wallet_pass import WalletPassModel, PassStructure, PassField, Barcode, BarcodeFormat
from app.schemas.pass_schema import LaundryPass
from app.services.certificate_service import CertificateService
from app.services.image_service import ImageService
from app.services.manifest_service import ManifestService
from app.services.package_service import PackageService
from app.services.signing_service import SigningService
from app.services.template_service import TemplateService
from app.utils.file_utils import temporary_directory

logger = logging.getLogger("apple_wallet.pass_service")


class PassService:
    """Service responsible for generating pass.json and packaging Apple Wallet passes."""

    def __init__(
        self,
        cert_service: Optional[CertificateService] = None,
        image_service: Optional[ImageService] = None,
        template_service: Optional[TemplateService] = None,
        manifest_service: Optional[ManifestService] = None,
        signing_service: Optional[SigningService] = None,
        package_service: Optional[PackageService] = None
    ):
        p_template = settings.TEMPLATE_PATH if isinstance(settings.TEMPLATE_PATH, Path) else Path(settings.TEMPLATE_PATH)
        self.template = p_template / "pass.json" if p_template.is_dir() else p_template
        self.output = settings.output_path / "pass"
        self.output.mkdir(parents=True, exist_ok=True)

        self.cert_service = cert_service or CertificateService()
        self.image_service = image_service or ImageService()
        self.template_service = template_service or TemplateService()
        self.manifest_service = manifest_service or ManifestService(self.output)
        self.signing_service = signing_service or SigningService(self.output)
        self.package_service = package_service or PackageService(self.output)

    def generate(self, data: LaundryPass) -> Path:
        """Generates pass.json file in generated/pass/ from LaundryPass schema data."""
        with open(self.template, "r", encoding="utf-8") as f:
            template = json.load(f)

        template["passTypeIdentifier"] = settings.PASS_TYPE_IDENTIFIER
        template["teamIdentifier"] = settings.TEAM_IDENTIFIER
        template["organizationName"] = settings.ORGANIZATION_NAME

        template["serialNumber"] = str(uuid.uuid4())
        template["description"] = data.package_name
        template["logoText"] = data.package_name

        # Barcode
        template["barcode"] = {
            "format": "PKBarcodeFormatQR",
            "message": data.qr_data,
            "messageEncoding": "iso-8859-1"
        }

        # Generic fields
        template["generic"] = {
            "primaryFields": [
                {
                    "key": "customer",
                    "label": "Customer",
                    "value": data.customer_name
                }
            ],
            "secondaryFields": [
                {
                    "key": "package",
                    "label": "Package",
                    "value": data.package_name
                }
            ],
            "auxiliaryFields": [
                {
                    "key": "balance",
                    "label": "Remaining",
                    "value": data.remaining_balance
                }
            ],
            "backFields": [
                {
                    "key": "expiry",
                    "label": "Expiry",
                    "value": data.expiry_date
                }
            ]
        }

        output_file = self.output / "pass.json"

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(template, f, indent=4, ensure_ascii=False)

        return output_file

    def build_store_card(self, member_name: str, card_number: str, points: str = "1,500", tier: str = "VIP Gold") -> WalletPassModel:
        return WalletPassModel(
            passTypeIdentifier=settings.PASS_TYPE_IDENTIFIER,
            serialNumber=f"SC-{card_number}",
            teamIdentifier=settings.TEAM_IDENTIFIER,
            organizationName=settings.ORGANIZATION_NAME,
            description="Store Membership Card",
            logoText="RETAIL CLUB",
            backgroundColor="rgb(30, 41, 59)",
            storeCard=PassStructure(
                primaryFields=[PassField(key="balance", label="POINTS BALANCE", value=points)],
                secondaryFields=[
                    PassField(key="member", label="MEMBER NAME", value=member_name),
                    PassField(key="tier", label="TIER", value=tier)
                ],
                auxiliaryFields=[PassField(key="cardNo", label="CARD NO", value=card_number)]
            ),
            barcodes=[Barcode(format=BarcodeFormat.PDF417, message=card_number, altText=card_number)]
        )

    def generate_pkpass(self, pass_model: WalletPassModel, output_filename: Optional[str] = None) -> Path:
        filename = output_filename or f"pass_{pass_model.serialNumber}.pkpass"
        staging_output_dir = settings.output_path / "pass"
        staging_output_dir.mkdir(parents=True, exist_ok=True)

        with temporary_directory(settings.output_path, prefix=pass_model.serialNumber) as temp_dir:
            pass_json_path = temp_dir / "pass.json"
            pass_dict = pass_model.model_dump(exclude_none=True)
            self.template_service.render_pass_json(pass_json_path, pass_dict)
            self.image_service.prepare_pass_images(temp_dir)
            manifest_path = self.manifest_service.create_manifest_file(temp_dir)
            manifest_bytes = manifest_path.read_bytes()
            signature_bytes = self.signing_service.sign_manifest(manifest_bytes)
            (temp_dir / "signature").write_bytes(signature_bytes)

            for f in temp_dir.rglob("*"):
                if f.is_file():
                    dest = staging_output_dir / f.relative_to(temp_dir)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(f, dest)

            pkpass_file = self.package_service.package_pkpass(temp_dir, filename)
            if filename != "wallet.pkpass":
                default_pkpass = settings.output_path / "wallet.pkpass"
                shutil.copy(pkpass_file, default_pkpass)

            return pkpass_file
