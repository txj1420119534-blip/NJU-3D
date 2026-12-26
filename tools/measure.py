"""Profile a Linux build step, keeping its exit status and forwarding output."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

folder, stage, *command = sys.argv[1:]
root = Path(folder)


def total_bytes():
    return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())


before = total_bytes()
start = time.monotonic()
result = subprocess.run(command)
data = dict(stage=stage, seconds=round(time.monotonic() - start, 3),
            peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            bytes_added=total_bytes() - before, status=result.returncode)
print(data)
with (root / 'metrics.jsonl').open('a') as out:
    print(json.dumps(data), file=out)
sys.exit(result.returncode if result.returncode >= 0 else 128 - result.returncode)
