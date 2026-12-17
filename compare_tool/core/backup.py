"""Backup before disk save; restore when undoing a save."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path


def backup_file(path: Path) -> str | None:
    """Copy an existing file to a timestamped .bak beside it. None if missing."""
    if not path.exists():
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.{stamp}.bak")
    shutil.copy2(path, backup)
    return str(backup)


def restore_backup(path: Path, backup_path: str | None, created: bool) -> None:
    """Undo a save: restore the backup, or delete a file that save created."""
    if created and path.exists() and backup_path is None:
        path.unlink()
        return
    if backup_path:
        shutil.copy2(backup_path, path)
