"""Package generated source only; never include environments, models or user state."""
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
files = json.loads((root / 'orb_runtime/SOURCE_FILES.json').read_text(encoding="utf-8"))
files += ['annie.bat', 'start_annie.bat', 'start_annie_legacy.bat', 'profiles/annie.yaml']
files = sorted(set(files))
if not any(name == 'orb_runtime/src/annie/annie_desktop.py' for name in files):
    raise RuntimeError('No generated runtime source')
for name in files:
    parts = Path(name).parts
    if any(p in {'.venv', 'node_modules', '__pycache__', '.git'} for p in parts):
        raise RuntimeError(f'Unexpected private/build path: {name}')
manifest = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in files}
(root / 'annie-orb-source-manifest.json').write_text(json.dumps(manifest, indent=2), encoding="utf-8")
with tarfile.open(root / 'annie-orb-source.tar.gz', 'w:gz') as tar:
    for name in files:
        tar.add(root / name, arcname=name, recursive=False)
print(f'Packaged {len(files)} source files; no models, environments or user state.')
