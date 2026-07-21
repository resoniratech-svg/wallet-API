import json
import logging
import shutil
from pathlib import Path
from typing import Dict, Any, Optional

from app.config import settings
from app.models.wallet_pass import WalletPassModel
from app.services.manifest_service import ManifestService
from app.services.pass_service import PassService
from app.services.signature_service import SignatureService
from app.utils.file_utils import temporary_directory, zip_directory

logger = logging.getLogger("pkpass_service")


class PKPassService:
    """Orchestrator for assembling, signing, and zipping .pkpass bundles."""

    def __init__(
        self,
        assets_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        signature_service: Optional[SignatureService] = None
    ):
        self.assets_dir = assets_dir or settings.assets_path
        self.output_dir = output_dir or settings.output_path
        self.signature_service = signature_service or SignatureService()
        self.pass_service = PassService()

    def ensure_assets(self, target_dir: Path):
        """Copies required pass branding images (icon, logo, strip) from assets directory to target pass directory."""
        required = ["icon.png", "icon@2x.png", "logo.png", "logo@2x.png", "strip.png"]
        for img_name in required:
            src = self.assets_dir / img_name
            dest = target_dir / img_name
            if src.exists():
                shutil.copy(src, dest)
            elif not dest.exists():
                logger.warning(f"Asset {img_name} not found in {self.assets_dir}. Skipping optional asset.")

    def create_pkpass(
        self,
        pass_model: WalletPassModel,
        output_filename: Optional[str] = None
    ) -> Path:
        """
        Builds a complete signed .pkpass archive from a WalletPassModel.
        Returns path to the generated .pkpass file.
        """
        serial = pass_model.serialNumber
        filename = output_filename or f"pass_{serial}.pkpass"
        final_pkpass_path = self.output_dir / filename

        with temporary_directory(self.output_dir, prefix=serial) as staging_dir:
            # 1. Write pass.json
            pass_json_path = staging_dir / "pass.json"
            pass_dict = pass_model.model_dump(exclude_none=True)
            with open(pass_json_path, "w", encoding="utf-8") as f:
                json.dump(pass_dict, f, indent=2, ensure_ascii=False)

            # 2. Copy image assets
            self.ensure_assets(staging_dir)

            # 3. Build manifest.json
            manifest_path = ManifestService.write_manifest_file(staging_dir)
            manifest_bytes = manifest_path.read_bytes()

            # 4. Generate signature
            signature_bytes = self.signature_service.sign_manifest(manifest_bytes)
            (staging_dir / "signature").write_bytes(signature_bytes)

            # 5. Compress into .pkpass file
            zip_directory(staging_dir, final_pkpass_path)

        logger.info(f"Successfully generated .pkpass package at {final_pkpass_path}")
        return final_pkpass_path
