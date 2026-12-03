"""Create an offline, versioned snapshot using the existing seeded test fixture."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from synthetic_market import synthetic_rows, write_snapshot_files


if __name__ == "__main__":
    output = ROOT / "data" / "demo-prices"
    manifest = write_snapshot_files(output, synthetic_rows(), snapshot_id="synthetic-demo-5151-v1")
    print(f"Seeded {manifest['rows']} synthetic prices in {output}")
    print(manifest["sha256"])
