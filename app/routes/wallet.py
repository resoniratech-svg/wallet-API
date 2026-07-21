import logging
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, Form
from fastapi.responses import FileResponse, HTMLResponse

from app.config import settings
from app.schemas.pass_schema import LaundryPass
from app.schemas.wallet_request import PassGenerationRequest
from app.schemas.wallet_response import PassGenerationResponse
from app.services.manifest_service import ManifestService
from app.services.package_service import PackageService
from app.services.pass_service import PassService
from app.services.qr_service import QRService
from app.services.signing_service import SigningService
from app.services.validation_service import ValidationService

logger = logging.getLogger("apple_wallet.routes")

router = APIRouter(
    prefix="/api/v1/wallet",
    tags=["Apple Wallet"],
)

pass_service = PassService()


@router.get("/")
async def wallet_home():
    return {
        "message": "Apple Wallet API is running"
    }


@router.get("/generate-qr")
async def generate_qr():
    qr_service = QRService(settings.output_path)
    qr_path = qr_service.generate(
        "https://laundry.example.com/package/123456"
    )
    logger.info(f"QR Code Generated at {qr_path}")
    return {
        "success": True,
        "qr_file": str(qr_path)
    }


@router.get("/generate-pass-json")
async def generate_pass():
    data = LaundryPass(
        customer_name="John Doe",
        package_name="Gold Laundry Package",
        package_id="PKG1001",
        remaining_balance="QAR 4,650",
        expiry_date="2026-12-31",
        qr_data="https://laundry.example.com/package/PKG1001"
    )

    service = PassService()
    path = service.generate(data)
    logger.info(f"Pass Generated at {path}")

    return {
        "success": True,
        "file": str(path)
    }


@router.get("/generate-manifest")
async def generate_manifest():
    service = ManifestService(
        settings.output_path / "pass"
    )

    path = service.generate()
    logger.info(f"Manifest Generated at {path}")

    return {
        "success": True,
        "file": str(path)
    }


@router.get("/sign")
async def sign_pass():
    service = SigningService(
        settings.output_path / "pass"
    )

    signature = service.sign()
    logger.info(f"Signature Generated at {signature}")

    return {
        "success": True,
        "signature": str(signature)
    }


@router.get("/validate")
async def validate_pass():
    pass_dir = settings.output_path / "pass"

    # Ensure pass, manifest, signature exist before validation
    if not (pass_dir / "pass.json").exists():
        p_svc = PassService()
        p_svc.generate(LaundryPass(
            customer_name="John Doe",
            package_name="Gold Laundry Package",
            package_id="PKG1001",
            remaining_balance="QAR 4,650",
            expiry_date="2026-12-31",
            qr_data="https://laundry.example.com/package/PKG1001"
        ))

    if not (pass_dir / "manifest.json").exists():
        ManifestService(pass_dir).generate()

    if not (pass_dir / "signature").exists():
        SigningService(pass_dir).sign()

    val_svc = ValidationService(pass_dir)
    report = val_svc.validate_all()

    return {
        "success": report["valid"],
        "valid": report["valid"],
        "manifest_valid": report["manifest_valid"],
        "signature_valid": report["signature_valid"],
        "certificate_valid": report["certificate_valid"],
        "package_valid": report["package_valid"],
        "warnings": report["warnings"],
        "errors": report["errors"],
    }


@router.get("/package")
async def package_pass():
    pass_dir = settings.output_path / "pass"

    # 1. Generate pass.json
    data = LaundryPass(
        customer_name="John Doe",
        package_name="Gold Laundry Package",
        package_id="PKG1001",
        remaining_balance="QAR 4,650",
        expiry_date="2026-12-31",
        qr_data="https://laundry.example.com/package/PKG1001"
    )
    pass_svc = PassService()
    pass_path = pass_svc.generate(data)
    logger.info(f"Pass Generated at {pass_path}")

    # 2. Generate manifest.json
    manifest_svc = ManifestService(pass_dir)
    manifest_path = manifest_svc.generate()
    logger.info(f"Manifest Generated at {manifest_path}")

    # 3. Generate signature
    signing_svc = SigningService(pass_dir)
    sig_path = signing_svc.sign()
    logger.info(f"Signature Generated at {sig_path}")

    # 4. Package into .pkpass
    package_svc = PackageService(pass_dir)
    pkpass = package_svc.package()
    logger.info(f"PKPASS Created at {pkpass}")

    # 5. Validate everything
    val_svc = ValidationService(pass_dir, pkpass_path=pkpass)
    val_report = val_svc.validate_all()

    if not val_report["valid"]:
        logger.error(f"Pass Validation Failed: {val_report['errors']}")
        raise HTTPException(
            status_code=400,
            detail={"message": "Pass validation failed", "errors": val_report["errors"]}
        )

    logger.info(f"Validation Passed. Download Started for {pkpass.name}")
    return FileResponse(
        path=pkpass,
        filename=pkpass.name,
        media_type="application/vnd.apple.pkpass",
    )


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """Web Dashboard for testing Apple Wallet pass creation & downloading."""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Apple Wallet Pass Generator</title>
        <style>
            :root {
                --bg: #0f172a;
                --card-bg: #1e293b;
                --accent: #38bdf8;
                --text: #f8fafc;
                --muted: #94a3b8;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: var(--bg);
                color: var(--text);
                margin: 0;
                padding: 2rem;
                display: flex;
                flex-direction: column;
                align-items: center;
            }
            .container { max-width: 800px; width: 100%; }
            header { text-align: center; margin-bottom: 2.5rem; }
            h1 {
                font-size: 2.2rem;
                margin-bottom: 0.5rem;
                background: linear-gradient(135deg, #38bdf8, #818cf8);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            p.subtitle { color: var(--muted); font-size: 1rem; }
            .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }
            @media (max-width: 640px) { .grid { grid-template-columns: 1fr; } }
            .card {
                background: var(--card-bg);
                border-radius: 12px;
                padding: 1.5rem;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            .card h2 { font-size: 1.25rem; margin-top: 0; color: var(--accent); }
            .btn {
                display: inline-block;
                width: 100%;
                text-align: center;
                padding: 0.75rem 1rem;
                background: #2563eb;
                color: white;
                font-weight: 600;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                text-decoration: none;
                box-sizing: border-box;
                margin-top: 0.75rem;
            }
            .btn:hover { background: #1d4ed8; }
            .btn-accent { background: #0284c7; }
            .btn-accent:hover { background: #0369a1; }
            label { display: block; font-size: 0.875rem; color: var(--muted); margin-top: 0.75rem; }
            input, select {
                width: 100%;
                padding: 0.6rem;
                background: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
                color: white;
                box-sizing: border-box;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1> Apple Wallet Pass Generator</h1>
                <p class="subtitle">Laundry Wallet Pass API Service</p>
            </header>

            <div class="grid">
                <div class="card">
                    <h2>Instant Sample Passes</h2>
                    <p style="font-size: 0.9rem; color: var(--muted);">Click to download pre-configured .pkpass files instantly.</p>
                    <a href="/api/v1/wallet/package" class="btn">Download Laundry Pass (.pkpass)</a>
                    <a href="/api/v1/wallet/validate" class="btn btn-accent" target="_blank">Run Validation Report</a>
                </div>

                <div class="card">
                    <h2>Custom Pass Generator</h2>
                    <form action="/api/v1/wallet/generate" method="post">
                        <label for="pass_type">Pass Type</label>
                        <select id="pass_type" name="pass_type">
                            <option value="storeCard">Store Loyalty Card</option>
                            <option value="event">Event Ticket</option>
                            <option value="coupon">Discount Coupon</option>
                            <option value="generic">Generic Access Pass</option>
                        </select>

                        <label for="title">Title / Name</label>
                        <input type="text" id="title" name="title" value="Alex Johnson" required>

                        <label for="subtitle">Subtitle / Tier</label>
                        <input type="text" id="subtitle" name="subtitle" value="VIP Member" required>

                        <label for="detail">Auxiliary Detail</label>
                        <input type="text" id="detail" name="detail" value="Points: 3,500" required>

                        <button type="submit" class="btn" style="margin-top: 1.25rem;">Generate & Download .pkpass</button>
                    </form>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@router.get("/sample/{pass_type}")
async def download_sample(pass_type: str):
    """Generates and downloads sample pass."""
    card_no = f"{uuid.uuid4().hex[:8].upper()}"
    model = pass_service.build_store_card("Sample User", card_no, "2500", "Gold")
    pkpass_file = pass_service.generate_pkpass(model, f"sample_{pass_type}.pkpass")
    logger.info(f"Download Started for {pkpass_file.name}")
    return FileResponse(
        path=str(pkpass_file),
        filename=pkpass_file.name,
        media_type="application/vnd.apple.pkpass"
    )


@router.post("/generate")
async def generate_pass_form(
    pass_type: str = Form("storeCard"),
    title: str = Form("Alex Johnson"),
    subtitle: str = Form("VIP Member"),
    detail: str = Form("Points: 3500")
):
    """Generates custom .pkpass file via form POST."""
    card_no = f"{uuid.uuid4().hex[:8].upper()}"
    model = pass_service.build_store_card(title, card_no, detail, subtitle)
    pkpass_file = pass_service.generate_pkpass(model, f"pass_{card_no}.pkpass")
    logger.info(f"Download Started for {pkpass_file.name}")
    return FileResponse(
        path=str(pkpass_file),
        filename=pkpass_file.name,
        media_type="application/vnd.apple.pkpass"
    )


@router.post("/pass", response_model=PassGenerationResponse)
async def generate_pass_api(req: PassGenerationRequest):
    """API endpoint returning JSON response with download URL."""
    card_no = f"{uuid.uuid4().hex[:8].upper()}"
    model = pass_service.build_store_card(req.title, card_no, req.detail, req.subtitle)
    pkpass_file = pass_service.generate_pkpass(model, f"pass_{card_no}.pkpass")
    return PassGenerationResponse(
        success=True,
        message="Pass generated successfully",
        serial_number=model.serialNumber,
        download_url=f"/api/v1/wallet/download/{pkpass_file.name}",
        file_size_bytes=pkpass_file.stat().st_size
    )


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Streams generated .pkpass file from generated/ directory."""
    file_path = settings.output_path / filename
    if not file_path.exists():
        file_path = (settings.output_path / "pkpass") / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    logger.info(f"Download Started for {filename}")
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/vnd.apple.pkpass"
    )
