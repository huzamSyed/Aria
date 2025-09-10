#!/usr/bin/env python3
import subprocess
import re
import csv
from pathlib import Path

# ---- Config ----
EXE = "./bench_tpcc"
WAREHOUSES = [8, 32, 64, 128, 180]
OUT_CSV = Path("bs_500_bn_90.csv")   # matches your earlier naming

# Fixed args (everything except partition_num)
BASE_ARGS = [
    "--logtostderr=1",
    "--id=0",
    "--protocol=Aria",
    "--batch_size=500",
    "--threads=12",
    "--query=neworder",
]

# Regex to capture:  total commit: 5210.12
TOTAL_COMMIT_RE = re.compile(r"total commit:\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)

def run_one(partitions):
    cmd = [EXE] + BASE_ARGS + [f"--partition_num={partitions}"]
    print("$ " + " ".join(cmd))

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1)
    last_throughput = None
    for line in proc.stdout:
        line = line.rstrip("\n")
        m = TOTAL_COMMIT_RE.search(line)
        if m:
            val = float(m.group(1))
            last_throughput = int(val)  # integer part only

    ret = proc.wait()
    if ret != 0:
        print(f"[partition_num={partitions}] ERROR: exited with code {ret}")
    if last_throughput is None:
        print(f"[partition_num={partitions}] WARNING: no 'total commit:' found.")
    else:
        print(f"[partition_num={partitions}] throughput = {last_throughput}")
    return last_throughput

def main():
    rows = []
    for w in WAREHOUSES:
        thr = run_one(w)
        rows.append({"w": w, "throughput": thr})

    with OUT_CSV.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["w", "throughput"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✅ wrote {OUT_CSV.resolve()}")

if __name__ == "__main__":
    main()
