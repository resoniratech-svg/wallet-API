import unittest
from pathlib import Path
from app.services.pass_service import PassService


class TestWalletService(unittest.TestCase):
    def setUp(self):
        self.pass_service = PassService()

    def test_build_store_card(self):
        model = self.pass_service.build_store_card("Test User", "12345", "1000", "Gold")
        self.assertEqual(model.serialNumber, "SC-12345")
        self.assertIsNotNone(model.storeCard)
        self.assertEqual(model.storeCard.primaryFields[0].value, "1000")

    def test_generate_pkpass(self):
        model = self.pass_service.build_store_card("Test User", "TEST999", "500", "Silver")
        pkpass_path = self.pass_service.generate_pkpass(model, "test_wallet.pkpass")
        self.assertTrue(pkpass_path.exists())
        self.assertTrue(pkpass_path.stat().st_size > 0)


if __name__ == "__main__":
    unittest.main()
