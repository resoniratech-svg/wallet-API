#  Apple Wallet Pass Generator (Laundry Wallet)

Production FastAPI Web Service for building, signing, validating, and serving native Apple Wallet (`.pkpass`) files.

---

## 🏗 Pass Generation & Validation Flow

```
Customer Data (LaundryPass Schema)
      │
      ▼
PassService (app/services/pass_service.py) ➔ pass.json
      │
      ▼
ManifestService (app/services/manifest_service.py) ➔ manifest.json
      │
      ▼
SigningService (app/services/signing_service.py) ➔ signature (PKCS7)
      │
      ▼
ValidationService (app/services/validation_service.py)
  ├── JSON Schema Validation (formatVersion=1, Identifiers, Required Keys)
  ├── SHA-1 Manifest Hash Verification
  ├── PKCS#7 Signature Verification
  └── ZIP Archive & Directory Structure Check
      │
      ▼
PackageService (app/services/package_service.py) ➔ .pkpass Archive
      │
      ▼
Client Download (MIME: application/vnd.apple.pkpass)
```

---

## ⚡️ Quick Start

```bash
# Activate virtual environment
source venv/bin/activate

# Run application server
python run.py
```

Server starts at `http://localhost:8000`.

---

## 🌐 API Endpoints & Testing

| Method | Endpoint | Description | Expected Output |
| --- | --- | --- | --- |
| `GET` | `/health` | API Health Check | `{"status": "healthy", "service": "Apple Wallet Pass Generator"}` |
| `GET` | `/api/v1/wallet/` | Wallet API Status | `{"message": "Apple Wallet API is running"}` |
| `GET` | `/api/v1/wallet/generate-qr` | QR Code Generation | `{"success": true, "qr_file": "generated/qr/..."}` |
| `GET` | `/api/v1/wallet/generate-pass-json` | Pass JSON Builder | `{"success": true, "file": "generated/pass/pass.json"}` |
| `GET` | `/api/v1/wallet/generate-manifest` | Manifest Hash Calculation | `{"success": true, "file": "generated/pass/manifest.json"}` |
| `GET` | `/api/v1/wallet/sign` | PKCS7 Digital Signature | `{"success": true, "signature": "generated/pass/signature"}` |
| `GET` | `/api/v1/wallet/validate` | Production Validation Report | `{"success": true, "valid": true, "manifest_valid": true, ...}` |
| `GET` | `/api/v1/wallet/package` | Pipeline & Download `.pkpass` | File stream (`application/vnd.apple.pkpass`) |
| `GET` | `/api/v1/wallet/dashboard` | Browser Web UI Preview | Interactive HTML Dashboard |

---

## 🧪 Running Automated Tests

```bash
python -m unittest discover tests
```

Tests cover:
- `test_wallet.py`: Pass model creation & packaging.
- `test_qr.py`: QR code generation.
- `test_signature.py`: SHA-1 hashing & PKCS7 signature generation.
- `test_validation.py`: JSON schema validation, manifest checksum verification, signature check, and `/validate` API.

---

## 🔑 Certificate & Production Setup

Place certificates in `certificates/`:
- `pass.p12` (Password configured in `.env` as `P12_PASSWORD`)
- `AppleWWDRCA.cer` (Apple WWDR Intermediate Certificate)
