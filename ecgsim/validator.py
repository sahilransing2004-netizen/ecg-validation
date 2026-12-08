"""Turn a received byte stream into metrics and a list of failed checks."""
import math
import statistics

from . import protocol
from .device import FS_HZ
from .signal import clean_counts

LIMITS = {"rate_error_pct": 0.5, "jitter_us": 20.0, "min_snr_db": 20.0}


def analyse(stream: bytes, expected_packets: int) -> dict:
    packets, crc_errors = protocol.decode_stream(stream)
    if not packets:
        raise ValueError("no valid packets received")
    order = [seq for seq, _ in packets]
    out_of_order = sum(1 for a, b in zip(order, order[1:]) if b < a)
    lost = expected_packets - len(set(order))

    # index every sample by its position in the original recording
    samples = {seq * protocol.SAMPLES + k: s
               for seq, data in packets for k, s in enumerate(data)}
    index = sorted(samples)
    periods = [(samples[b][0] - samples[a][0]) for a, b in zip(index, index[1:]) if b == a + 1]
    mean_period = statistics.fmean(periods)
    rate = 1e6 / mean_period

    # SNR needs the known clean signal, which only a simulator or a signal generator gives
    clean = [clean_counts(samples[i][0] / 1e6) for i in index]
    error = [samples[i][1] - c for i, c in zip(index, clean)]
    mean_clean = statistics.fmean(clean)
    signal_power = statistics.fmean((c - mean_clean) ** 2 for c in clean)
    noise_power = statistics.fmean(e * e for e in error)

    return {
        "packets_received": len(packets),
        "crc_errors": crc_errors,
        "lost_packets": lost,
        "out_of_order": out_of_order,
        "sample_rate_hz": rate,
        "rate_error_pct": abs(rate - FS_HZ) / FS_HZ * 100,
        "jitter_us": statistics.pstdev(periods),
        "snr_db": 10 * math.log10(signal_power / noise_power) if noise_power else math.inf,
    }


def failures(m: dict) -> set:
    checks = {
        "crc": m["crc_errors"] > 0,
        "loss": m["lost_packets"] > 0,
        "order": m["out_of_order"] > 0,
        "rate": m["rate_error_pct"] > LIMITS["rate_error_pct"],
        "jitter": m["jitter_us"] > LIMITS["jitter_us"],
        "snr": m["snr_db"] < LIMITS["min_snr_db"],
    }
    return {name for name, failed in checks.items() if failed}
