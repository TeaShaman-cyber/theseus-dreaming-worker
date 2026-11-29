"""Hosted research artifacts are confined to a configured scratch directory."""
import os
from pathlib import Path

def scratch_file(name, requested):
    if name not in ("summary.json","tokenizer.json"):
        raise ValueError("unsupported artifact name")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    target=root/name
    if Path(requested)!=target or target.is_symlink():
        raise ValueError("artifact must be the fixed runner scratch path")
    return target

def write_new(path, data):
    with path.open("xb") as f:
        f.write(data)
