#!/usr/bin/env python3
"""Verify local checkpoint sizes and published LFS SHA-256 checksums offline."""
import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir', type=Path, default=Path.home() / 'llm/Models/MLX/Qwen4-35B-A3B-oQ4e-mtp')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    manifest = json.loads((root / 'experiments/qwen4-35b-a3b/model-manifest.json').read_text())
    rows = []
    start = time.perf_counter()
    for item in manifest['files']:
        path = args.model_dir / item['rfilename']
        row = {'file': item['rfilename'], 'valid': path.is_file() and path.stat().st_size == item['size']}
        expected = item.get('sha256') or item.get('lfs', {}).get('sha256')
        if row['valid'] and expected:
            digest = hashlib.sha256()
            with path.open('rb') as f:
                for block in iter(lambda: f.read(8 * 1024**2), b''):
                    digest.update(block)
            row['sha256'] = digest.hexdigest()
            row['valid'] = row['sha256'] == expected
        rows.append(row)
        print(f"{'OK' if row['valid'] else 'FAIL'} {row['file']}", flush=True)
    result = {'model': manifest['model'], 'revision': manifest['revision'], 'verified_utc': datetime.now(timezone.utc).isoformat(), 'wall_s': time.perf_counter() - start, 'valid': all(r['valid'] for r in rows), 'files': rows}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + '\n')
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
