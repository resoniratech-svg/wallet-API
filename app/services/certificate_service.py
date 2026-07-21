import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa

from app.config import settings
from app.utils.crypto_utils import parse_pkcs12_certificate, parse_x509_certificate

logger = logging.getLogger("apple_wallet.certificate_service")


class CertificateService:
    """Service for managing Apple Developer Pass Type Certificates and WWDR CA."""

    def __init__(
        self,
        p12_path: Optional[Path] = None,
        p12_password: Optional[str] = None,
        wwdr_path: Optional[Path] = None
    ):
        self.p12_path = p12_path or settings.cert_path
        self.p12_password = p12_password or settings.P12_PASSWORD
        self.wwdr_path = wwdr_path or settings.wwdr_path

    def get_credentials(self) -> Tuple[Optional[rsa.RSAPrivateKey], Optional[x509.Certificate], list]:
        """Loads key and cert chain from pass.p12."""
        return parse_pkcs12_certificate(self.p12_path, self.p12_password)

    def get_wwdr_certificate(self) -> Optional[x509.Certificate]:
        """Loads Apple WWDR CA certificate from AppleWWDRCA.cer."""
        return parse_x509_certificate(self.wwdr_path)

    def is_certificate_configured(self) -> bool:
        """Returns True if valid pass key & cert are loaded."""
        key, cert, _ = self.get_credentials()
        return key is not None and cert is not None

    def is_wwdr_configured(self) -> bool:
        """Returns True if WWDR CA cert is loaded."""
        return self.get_wwdr_certificate() is not None

    def validate_certificate(self) -> Dict[str, Any]:
        """
        Validates Apple Pass certificate and WWDR CA certificate:
        - Existence of pass.p12 & AppleWWDRCA.cer
        - Expiration dates (not expired)
        - Pass Type ID & Team ID matches in certificate subject (if present)
        """
        errors: List[str] = []
        warnings: List[str] = []
        now = datetime.now(timezone.utc)

        # 1. Validate pass.p12
        if not self.p12_path.exists():
            errors.append(f"Pass certificate missing at {self.p12_path}")
        else:
            key, cert, _ = self.get_credentials()
            if not key or not cert:
                errors.append(f"Failed to parse PKCS#12 certificate from {self.p12_path}")
            else:
                # Expiry check
                try:
                    expiry = cert.not_valid_after_utc
                except AttributeError:
                    expiry = cert.not_valid_after.replace(tzinfo=timezone.utc)

                if expiry < now:
                    errors.append(f"Pass certificate expired on {expiry.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                elif expiry < now + timedelta(days=30):
                    warnings.append(f"Pass certificate expires soon: {expiry.strftime('%Y-%m-%d %H:%M:%S UTC')}")

                # Subject check for Pass Type ID & Team ID
                subject_str = cert.subject.rfc4514_string()
                logger.info(f"Pass Certificate Subject: {subject_str}")

                if settings.PASS_TYPE_IDENTIFIER and settings.PASS_TYPE_IDENTIFIER not in subject_str:
                    warnings.append(
                        f"Pass Type ID '{settings.PASS_TYPE_IDENTIFIER}' not explicitly matched in certificate subject"
                    )

                if settings.TEAM_IDENTIFIER and settings.TEAM_IDENTIFIER not in subject_str:
                    warnings.append(
                        f"Team ID '{settings.TEAM_IDENTIFIER}' not explicitly matched in certificate subject"
                    )

        # 2. Validate AppleWWDRCA.cer
        if not self.wwdr_path.exists():
            warnings.append(f"Apple WWDR CA certificate missing at {self.wwdr_path}")
        else:
            wwdr_cert = self.get_wwdr_certificate()
            if not wwdr_cert:
                warnings.append(f"Failed to parse WWDR CA certificate at {self.wwdr_path}")
            else:
                try:
                    wwdr_expiry = wwdr_cert.not_valid_after_utc
                except AttributeError:
                    wwdr_expiry = wwdr_cert.not_valid_after.replace(tzinfo=timezone.utc)

                if wwdr_expiry < now:
                    errors.append(f"Apple WWDR CA certificate expired on {wwdr_expiry.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        is_valid = len(errors) == 0
        return {
            "valid": is_valid,
            "errors": errors,
            "warnings": warnings,
        }
