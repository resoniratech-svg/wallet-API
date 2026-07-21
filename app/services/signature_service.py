import logging
from pathlib import Path
from typing import Optional
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs7

from app.config import settings
from app.utils.crypto_utils import load_p12_credentials, load_wwdr_certificate

logger = logging.getLogger("signature_service")


class SignatureService:
    """Generates PKCS#7 detached signatures for manifest.json."""

    def __init__(
        self,
        p12_path: Optional[Path] = None,
        p12_password: Optional[str] = None,
        wwdr_path: Optional[Path] = None
    ):
        self.p12_path = p12_path or settings.cert_path
        self.p12_password = p12_password or settings.CERTIFICATE_PASSWORD
        self.wwdr_path = wwdr_path or settings.wwdr_path

    def sign_manifest(self, manifest_bytes: bytes) -> bytes:
        """Signs manifest bytes into PKCS7 DER detached signature."""
        private_key, cert, add_certs = load_p12_credentials(self.p12_path, self.p12_password)
        wwdr_cert = load_wwdr_certificate(self.wwdr_path)

        if not private_key or not cert:
            logger.warning("Valid P12 Certificate not loaded. Falling back to development dummy signature.")
            return self._generate_dummy_signature(manifest_bytes)

        try:
            builder = pkcs7.PKCS7SignatureBuilder()
            builder = builder.set_data(manifest_bytes)
            builder = builder.add_signer(cert, private_key, hashes.SHA256())

            if wwdr_cert:
                builder = builder.add_certificate(wwdr_cert)
            for extra in add_certs:
                builder = builder.add_certificate(extra)

            options = [pkcs7.PKCS7Options.DetachedSignature]
            signature_bytes = builder.finish(serialization.Encoding.DER, options)
            logger.info("Successfully produced PKCS7 signature for pass manifest.")
            return signature_bytes
        except Exception as e:
            logger.error(f"Error producing signature: {e}. Falling back to dummy signature.")
            return self._generate_dummy_signature(manifest_bytes)

    def _generate_dummy_signature(self, manifest_bytes: bytes) -> bytes:
        header = b"\x30\x80\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02"
        padding = b"DEVELOPMENT_SIGNATURE_PLACEHOLDER_PROVIDE_REAL_PASS_P12"
        return header + padding + manifest_bytes[:32]
