import unittest
from pathlib import Path
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.schemas.pass_schema import LaundryPass
from app.services.manifest_service import ManifestService
from app.services.pass_service import PassService
from app.services.signing_service import SigningService
from app.services.validation_service import ValidationService
from app.services.certificate_service import CertificateService


class TestValidationService(unittest.TestCase):
    def setUp(self):
        self.pass_dir = settings.output_path / "pass"
        self.pass_service = PassService()

        # Prepare pass, manifest, and signature
        self.pass_service.generate(LaundryPass(
            customer_name="Val Test Customer",
            package_name="Test Package",
            package_id="PKGVAL1",
            remaining_balance="QAR 100",
            expiry_date="2026-12-31",
            qr_data="https://example.com/val/PKGVAL1"
        ))
        ManifestService(self.pass_dir).generate()
        SigningService(self.pass_dir).sign()

    def test_pass_json_validation(self):
        val_service = ValidationService(self.pass_dir)
        res = val_service.validate_pass_json()
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["errors"]), 0)

    def test_manifest_validation(self):
        val_service = ValidationService(self.pass_dir)
        res = val_service.validate_manifest()
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["errors"]), 0)

    def test_signature_validation(self):
        val_service = ValidationService(self.pass_dir)
        res = val_service.validate_signature()
        self.assertTrue(res["valid"])
        self.assertEqual(len(res["errors"]), 0)

    def test_certificate_validation(self):
        cert_service = CertificateService()
        res = cert_service.validate_certificate()
        self.assertIn("valid", res)
        self.assertIn("errors", res)
        self.assertIn("warnings", res)

    def test_validation_api_endpoint(self):
        client = TestClient(app)
        response = client.get("/api/v1/wallet/validate")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertTrue(data["valid"])
        self.assertTrue(data["manifest_valid"])
        self.assertTrue(data["signature_valid"])
        self.assertTrue(data["certificate_valid"])


if __name__ == "__main__":
    unittest.main()
