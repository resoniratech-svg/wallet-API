import json
import unittest
from pathlib import Path
from app.config import settings
from app.services.manifest_service import ManifestService
from app.services.signing_service import SigningService
from app.utils.crypto_utils import calculate_sha1


class TestSignatureService(unittest.TestCase):
    def setUp(self):
        self.signing_service = SigningService(settings.output_path / "pass")

    def test_sha1_calculation(self):
        data = b"manifest_test_bytes"
        sha1_hex = calculate_sha1(data)
        self.assertEqual(len(sha1_hex), 40)

    def test_manifest_service_sha1(self):
        test_file = settings.TEMPLATE_PATH if isinstance(settings.TEMPLATE_PATH, Path) else Path(settings.TEMPLATE_PATH)
        json_file = test_file / "pass.json" if test_file.is_dir() else test_file
        sha1_hex = ManifestService.sha1(json_file)
        self.assertEqual(len(sha1_hex), 40)

    def test_sign_manifest(self):
        manifest_bytes = b"sample_manifest_json_content"
        signature = self.signing_service.sign_manifest(manifest_bytes)
        self.assertIsNotNone(signature)
        self.assertTrue(len(signature) > 0)


if __name__ == "__main__":
    unittest.main()
