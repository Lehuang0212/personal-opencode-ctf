#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(__file__).resolve().parent.parent / "tools" / "root"
fixed = 0
for path in root.rglob("*"):
    if not path.is_symlink():
        continue
    target = os.readlink(path)
    if not target.startswith("/"):
        continue
    local = root / target.lstrip("/")
    if local.exists():
        path.unlink()
        path.symlink_to(os.path.relpath(local, path.parent))
        fixed += 1
print(f"fixed_links={fixed}")
