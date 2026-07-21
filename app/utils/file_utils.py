import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Union


@contextmanager
def temporary_directory(base_path: Path, prefix: str = "pass_") -> Generator[Path, None, None]:
    """Creates a clean staging directory cleaned up on context exit."""
    temp_dir = base_path / f"temp_{prefix}"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        yield temp_dir
    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


def copy_file(src: Union[str, Path], dest: Union[str, Path]) -> Path:
    """Copies file safely creating parent folders if needed."""
    src_path = Path(src)
    dest_path = Path(dest)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_path, dest_path)
    return dest_path


def ensure_directory(path: Union[str, Path]) -> Path:
    """Ensures a directory exists."""
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path
