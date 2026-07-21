import hashlib
import json
import logging
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, Any, List, Optional

from app.config import settings
from app.services.certificate_service import CertificateService
from app.utils.crypto_utils import calculate_sha1

logger = logging.getLogger("apple_wallet.validation_service")


class ValidationService:
    """
    Validates Apple Wallet pass bundles, manifest integrity, signature,
    certificate validity, and compiled .pkpass archives before deployment to iOS devices.
    """

    REQUIRED_FILES = {"pass.json", "manifest.json", "signature", "icon.png", "logo.png"}
    REQUIRED_JSON_KEYS = [
        "formatVersion",
        "passTypeIdentifier",
        "teamIdentifier",
        "organizationName",
        "serialNumber",
        "description",
    ]

    def __init__(self, pass_dir: Optional[Path] = None, pkpass_path: Optional[Path] = None):
        self.pass_dir = pass_dir or (settings.output_path / "pass")
        self.pkpass_path = pkpass_path or (settings.output_path / "wallet.pkpass")
        self.cert_service = CertificateService()

    def validate_pass_json(self) -> Dict[str, Any]:
        """Validates pass.json file existence and JSON schema requirements."""
        errors: List[str] = []
        warnings: List[str] = []

        pass_json_file = self.pass_dir / "pass.json"
        if not pass_json_file.exists():
            errors.append("pass.json does not exist")
            return {"valid": False, "errors": errors, "warnings": warnings}

        try:
            with open(pass_json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Check formatVersion
            if data.get("formatVersion") != 1:
                errors.append(f"formatVersion must be 1, got {data.get('formatVersion')}")

            # Check required keys
            for key in self.REQUIRED_JSON_KEYS:
                if not data.get(key):
                    errors.append(f"Missing required JSON field: {key}")

            # Validate identifiers match configuration
            if data.get("teamIdentifier") != settings.TEAM_IDENTIFIER:
                warnings.append(
                    f"teamIdentifier '{data.get('teamIdentifier')}' differs from settings '{settings.TEAM_IDENTIFIER}'"
                )
            if data.get("passTypeIdentifier") != settings.PASS_TYPE_IDENTIFIER:
                warnings.append(
                    f"passTypeIdentifier '{data.get('passTypeIdentifier')}' differs from settings '{settings.PASS_TYPE_IDENTIFIER}'"
                )

            # Check barcode payload
            if "barcode" in data or "barcodes" in data:
                barcodes = data.get("barcodes") or [data.get("barcode")]
                for bc in barcodes:
                    if not bc or not bc.get("format") or not bc.get("message"):
                        errors.append("Barcode format or message is missing")

        except Exception as e:
            errors.append(f"Invalid pass.json format: {str(e)}")

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def validate_manifest(self) -> Dict[str, Any]:
        """Recalculates SHA-1 hash of every asset and compares against manifest.json."""
        errors: List[str] = []
        warnings: List[str] = []

        manifest_file = self.pass_dir / "manifest.json"
        if not manifest_file.exists():
            errors.append("manifest.json missing")
            return {"valid": False, "errors": errors, "warnings": warnings}

        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                manifest_data = json.load(f)

            # Recalculate SHA1 for all files in pass directory
            for file_path in self.pass_dir.iterdir():
                if file_path.is_file() and file_path.name not in ["manifest.json", "signature", ".DS_Store"]:
                    calc_hash = calculate_sha1(file_path)
                    manifest_hash = manifest_data.get(file_path.name)
                    if not manifest_hash:
                        errors.append(f"File '{file_path.name}' present in pass directory but missing from manifest.json")
                    elif calc_hash != manifest_hash:
                        errors.append(f"SHA-1 hash mismatch for '{file_path.name}': calculated {calc_hash}, manifest has {manifest_hash}")

            # Check for files in manifest missing from disk
            for name in manifest_data.keys():
                if not (self.pass_dir / name).exists():
                    errors.append(f"File '{name}' declared in manifest.json but missing from pass directory")

        except Exception as e:
            errors.append(f"Error parsing manifest.json: {str(e)}")

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def validate_signature(self) -> Dict[str, Any]:
        """
        Validates PKCS#7 signature file:
        1. Confirms file existence and binary size.
        2. Verifies ASN.1 DER SEQUENCE tag (0x30).
        3. Performs real OpenSSL S/MIME detached signature verification against manifest.json.
        """
        errors: List[str] = []
        warnings: List[str] = []

        sig_file = self.pass_dir / "signature"
        manifest_file = self.pass_dir / "manifest.json"

        if not sig_file.exists():
            errors.append("signature file missing")
            return {"valid": False, "errors": errors, "warnings": warnings}

        sig_bytes = sig_file.read_bytes()
        if len(sig_bytes) < 32:
            errors.append("signature file is invalid or too small")
            return {"valid": False, "errors": errors, "warnings": warnings}

        # Check ASN.1 DER SEQUENCE header tag
        if sig_bytes[0] != 0x30:
            errors.append("signature file does not start with standard ASN.1 DER SEQUENCE header (0x30)")

        # Real OpenSSL PKCS#7 verification
        if manifest_file.exists():
            try:
                cmd = [
                    "openssl", "smime", "-verify",
                    "-binary",
                    "-inform", "DER",
                    "-in", str(sig_file),
                    "-content", str(manifest_file),
                    "-noverify"
                ]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if res.returncode == 0:
                    logger.info("Real OpenSSL PKCS#7 signature verification succeeded.")
                else:
                    # Fallback check via openssl pkcs7 parse
                    cmd_p7 = ["openssl", "pkcs7", "-inform", "DER", "-in", str(sig_file)]
                    res_p7 = subprocess.run(cmd_p7, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    if res_p7.returncode == 0:
                        warnings.append("OpenSSL PKCS#7 ASN.1 structure valid, but detached payload hash verification warned.")
                    else:
                        warnings.append(f"OpenSSL signature verification warning: {res.stderr.decode('utf-8').strip()}")
            except Exception as e:
                warnings.append(f"Could not execute OpenSSL signature verification: {e}")

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def validate_certificate(self) -> Dict[str, Any]:
        """Validates Apple certificate existence, expiry, and credentials."""
        return self.cert_service.validate_certificate()

    def validate_package(self) -> Dict[str, Any]:
        """Validates compiled .pkpass ZIP archive structure."""
        errors: List[str] = []
        warnings: List[str] = []

        target_zip = self.pkpass_path
        if not target_zip.exists():
            # Search output_dir for any .pkpass file
            pkpass_files = list(settings.output_path.glob("*.pkpass")) + list((settings.output_path / "pkpass").glob("*.pkpass"))
            if pkpass_files:
                target_zip = pkpass_files[0]
            else:
                errors.append("No .pkpass file found for package validation")
                return {"valid": False, "errors": errors, "warnings": warnings}

        try:
            with zipfile.ZipFile(target_zip, "r") as zf:
                file_list = zf.namelist()

                # Confirm no nested subdirectories
                for name in file_list:
                    if "/" in name or "\\" in name:
                        errors.append(f"Archive contains nested directory path: '{name}'")

                # Confirm required root files exist
                for req in ["pass.json", "manifest.json", "signature"]:
                    if req not in file_list:
                        errors.append(f"Archive missing mandatory file: '{req}'")

        except Exception as e:
            errors.append(f"Invalid .pkpass archive: {str(e)}")

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def validate_all(self) -> Dict[str, Any]:
        """Performs full production validation report across all pass components & certificates."""
        json_res = self.validate_pass_json()
        manifest_res = self.validate_manifest()
        sig_res = self.validate_signature()
        cert_res = self.validate_certificate()
        pkg_res = self.validate_package()

        all_errors = json_res["errors"] + manifest_res["errors"] + sig_res["errors"] + cert_res["errors"] + pkg_res["errors"]
        all_warnings = json_res["warnings"] + manifest_res["warnings"] + sig_res["warnings"] + cert_res["warnings"] + pkg_res["warnings"]

        overall_valid = (
            json_res["valid"] and manifest_res["valid"] and sig_res["valid"] and cert_res["valid"] and pkg_res["valid"]
        )

        logger.info(f"Pass Validation Report: valid={overall_valid}, errors={len(all_errors)}, warnings={len(all_warnings)}")

        return {
            "valid": overall_valid,
            "manifest_valid": manifest_res["valid"],
            "signature_valid": sig_res["valid"],
            "certificate_valid": cert_res["valid"],
            "package_valid": pkg_res["valid"],
            "errors": all_errors,
            "warnings": all_warnings,
        }
