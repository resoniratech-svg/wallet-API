import unittest
from app.services.qr_service import QRService


class TestQRService(unittest.TestCase):
    def test_create_qr_image(self):
        img = QRService.create_qr_image("https://example.com/verify")
        self.assertIsNotNone(img)
        self.assertGreater(img.width, 0)
        self.assertGreater(img.height, 0)


if __name__ == "__main__":
    unittest.main()
