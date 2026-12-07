"""Recreate the original flat, buildable source layout in a new directory."""
from pathlib import Path
import json
import shutil
import sys

root = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit('Usage: python src/stage_source.py NEW_DIRECTORY')
target = Path(sys.argv[1]).resolve()
layout = json.loads((root / 'docs/source-layout.json').read_text(encoding='utf-8'))
for original, structured in layout.items():
    p = (root / structured).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise SystemExit('Missing or invalid source: ' + structured)
    if Path(original).is_absolute() or '..' in Path(original).parts:
        raise SystemExit('Invalid destination: ' + original)
target.mkdir(parents=True, exist_ok=False)
for original, structured in layout.items():
    dest = target / original
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / structured, dest)
print('Staged', len(layout), 'source files in', target)
