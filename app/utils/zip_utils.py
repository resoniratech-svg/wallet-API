import zipfile
from pathlib import Path


def create_pkpass_archive(source_dir: Path, output_file: Path) -> Path:
    """Zips directory contents into a .pkpass ZIP archive."""
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_file, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in source_dir.rglob("*"):
            if file_path.is_file():
                arcname = file_path.relative_to(source_dir)
                zf.write(file_path, arcname)
    return output_file
