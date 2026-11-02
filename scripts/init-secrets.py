#!/usr/bin/env python3
"""Create independent password files once; never print or rotate existing values."""
import os
from pathlib import Path
import secrets

directory = Path(os.environ["QUANTIC_SECRET_DIR"])
if directory.is_symlink():
    raise ValueError("Secret directory must not be a symlink")
directory.mkdir(mode=0o700, parents=True, exist_ok=True)
directory.chmod(0o700)
for name in ("postgres_bootstrap_password", "database_migrator_password", "database_runtime_password"):
    path = directory / name
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Invalid secret file: {name}")
        continue
    with os.fdopen(descriptor, "w") as stream:
        stream.write(secrets.token_urlsafe(48) + "\n")
print("Password files ready; existing values preserved.")
