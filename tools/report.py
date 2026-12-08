"""Measure each scenario, append to results/history.jsonl and write results/dashboard.html."""
import datetime
import html
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ecgsim.device import Faults, generate          # noqa: E402
from ecgsim.transport import through_serial         # noqa: E402
from ecgsim.validator import analyse, failures      # noqa: E402

SCENARIOS = {
    "healthy": (Faults(), set()),
    "drop": (Faults(drop=0.05), {"loss"}),
    "corrupt": (Faults(corrupt=0.05), {"crc", "loss"}),
    "reorder": (Faults(reorder=0.05), {"order"}),
    "drift": (Faults(drift=0.02), {"rate"}),
    "noise": (Faults(noise=60), {"snr"}),
}
COLS = ["crc_errors", "lost_packets", "out_of_order", "sample_rate_hz", "jitter_us", "snr_db"]

rows, ok = [], 0
for name, (faults, expected) in SCENARIOS.items():
    metrics = analyse(through_serial(generate(144, faults)[0]), 144)
    correct = failures(metrics) == expected
    ok += correct
    rows.append((name, metrics, correct))
    print(name.ljust(8), "OK  " if correct else "BAD ",
          " ".join(f"{c}={round(metrics[c], 2)}" for c in COLS))

out = pathlib.Path("results")
out.mkdir(exist_ok=True)
history = out / "history.jsonl"
entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"),
         "commit": os.environ.get("GITHUB_SHA", "local")[:7],
         "correct": ok, "total": len(SCENARIOS)}
with history.open("a") as f:
    f.write(json.dumps(entry) + "\n")


def table(head, body):
    row = lambda cells, tag: "<tr>" + "".join(
        f"<{tag}>{html.escape(str(c))}</{tag}>" for c in cells) + "</tr>"
    return "<table>" + row(head, "th") + "".join(row(r, "td") for r in body) + "</table>"


runs = [json.loads(line) for line in history.read_text().splitlines()]
(out / "dashboard.html").write_text(
    "<!doctype html><meta charset='utf-8'><title>ECG validation</title>"
    "<style>body{font-family:sans-serif;margin:24px}td,th{border:1px solid #ccc;padding:4px 10px}"
    "table{border-collapse:collapse}</style><h1>Simulated ECG device: validation results</h1>"
    + table(["scenario", *COLS, "verdict as expected"],
            [[n, *(round(m[c], 2) for c in COLS), "yes" if c_ else "NO"] for n, m, c_ in rows])
    + "<h2>Run history</h2>"
    + table(["time", "commit", "scenarios correct"],
            [[r["time"], r["commit"], f"{r['correct']}/{r['total']}"] for r in runs]))
sys.exit(0 if ok == len(SCENARIOS) else 1)
