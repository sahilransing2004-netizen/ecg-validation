"""Break the code on purpose, one change at a time, and confirm the tests fail."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
MUTANTS = [
    ("protocol.py", "0x1021 if", "0x1020 if"),
    ("protocol.py", "crc = 0xFFFF", "crc = 0x0000"),
    ("protocol.py", "if crc16(body) != ", "if False and crc16(body) != "),
    ("protocol.py", "i += 1\n", "i += PACKET_LEN\n"),
    ("validator.py", '"crc": m["crc_errors"] > 0', '"crc": False'),
    ("validator.py", '"loss": m["lost_packets"] > 0', '"loss": False'),
    ("validator.py", '"order": m["out_of_order"] > 0', '"order": False'),
    ("validator.py", '"rate": m["rate_error_pct"] >', '"rate": False and m["rate_error_pct"] >'),
    ("validator.py", '"jitter": m["jitter_us"] >', '"jitter": False and m["jitter_us"] >'),
    ("validator.py", '"snr": m["snr_db"] <', '"snr": False and m["snr_db"] <'),
]

caught = 0
for file, old, new in MUTANTS:
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp) / "p"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("results", ".git", "__pycache__"))
        target = copy / "ecgsim" / file
        text = target.read_text()
        assert text.count(old) == 1, f"mutant no longer matches: {old!r}"
        target.write_text(text.replace(old, new))
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x"], cwd=copy,
                              capture_output=True, timeout=300).returncode
        caught += code == 1
        print("caught  " if code == 1 else "MISSED  ", file, repr(old))
print(f"{caught}/{len(MUTANTS)} mutants caught")
sys.exit(0 if caught == len(MUTANTS) else 1)
