# Simulated ECG Device with Automated Validation Framework

A **simulated** ECG acquisition device and a test framework that validates it. No hardware is involved.

```
signal.py -> device.py (+ faults) -> virtual serial port -> validator.py -> pytest / dashboard
```

## Run (Linux or WSL)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v --html=results/report.html --self-contained-html   # 18 tests
python tools/report.py      # metrics table and results/dashboard.html
python tools/sabotage.py    # breaks the code 10 ways; the tests must fail each time
```

## Packet format (little-endian)

`AA 55 | seq u16 | count u8 | 25 x (time_us u32, sample i16) | CRC-16/CCITT-FALSE u16`

## Checks

| Check | Fails when |
|---|---|
| CRC | any packet fails its CRC |
| Loss | a sequence number never arrives |
| Order | sequence numbers go backwards |
| Sample rate | more than 0.5 % from 360 Hz |
| Jitter | standard deviation of sample periods above 20 us |
| SNR | below 20 dB against the known clean signal |

## Limitations

- The signal, noise, jitter and faults are all generated in software. The numbers say nothing about real silicon.
- Timestamps are the simulator's true sample times. On a real board, rate and jitter need an independent reference (logic analyser or host capture).
- SNR needs a known input signal, such as a signal generator on a real board.
- Bit flips are injected into sample data and CRC. A damaged header shows up as packet loss.
- Sequence numbers are 16-bit and wraparound is not handled, so a run is limited to 65,536 packets.
- The limits were chosen for this simulator, not taken from a medical standard.
