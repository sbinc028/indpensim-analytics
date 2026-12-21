"""Prepare RC1 CSV inputs from locally obtained Hugging Face Parquet files.

This is a convenience conversion, not a proven byte-for-byte recreation of RC1 CSVs.
"""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path
import pandas as pd

EXPECTED = {
    'batches': '704843412cdf370a54fb19c72f5bbeeeb7989195607930dee9a2eb062acfa124',
    'statistics': 'e6df6081c6e500784a808fdf992334f020fb5355a0a3d6ac30a872be400ffe4c',
}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True, help='Folder containing batches.parquet and statistics.parquet')
    p.add_argument('--destination', type=Path, default=Path('data'))
    args = p.parse_args()
    frames = {}
    for name, expected in EXPECTED.items():
        source = args.source / f'{name}.parquet'
        if not source.is_file():
            p.error(f'Missing {source}')
        actual = sha256(source)
        if actual != expected:
            p.error(f'{source}: SHA-256 mismatch; refusing conversion (got {actual})')
        frames[name] = pd.read_parquet(source, engine='pyarrow')
    args.destination.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        target = args.destination / f'{name}.csv'
        if target.exists():
            p.error(f'{target} exists; refusing to overwrite')
        frame.to_csv(target, index=False)
        print(f'{target}: {len(frame):,} rows; SHA-256 {sha256(target)}')
    print('Conversion complete. Run validation and regression tests before using these CSVs.')

if __name__ == '__main__':
    main()
