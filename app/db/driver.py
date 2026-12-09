"""Load local PostgreSQL client DLLs without changing machine-wide PATH."""

import os
from pathlib import Path

from app.core.config import get_settings

_DLL_DIRECTORY_HANDLE = None


def configure_libpq_search_path() -> None:
    """Add an optional local PostgreSQL bin directory to this Python process."""
    global _DLL_DIRECTORY_HANDLE
    if os.name != "nt" or _DLL_DIRECTORY_HANDLE is not None:
        return
    settings = get_settings()
    configured = settings.postgres_bin_dir or None
    default = Path(__file__).resolve().parents[2] / ".local" / "postgres" / "pgsql" / "bin"
    bin_dir = Path(configured) if configured else default
    if bin_dir.is_dir():
        os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
        _DLL_DIRECTORY_HANDLE = os.add_dll_directory(str(bin_dir))
