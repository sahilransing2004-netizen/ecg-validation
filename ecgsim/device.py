"""Simulated acquisition device with switchable faults."""
import random
from dataclasses import dataclass

from . import protocol
from .signal import clean_counts

FS_HZ = 360


@dataclass
class Faults:
    drop: float = 0.0       # fraction of packets lost
    corrupt: float = 0.0    # fraction of packets with one flipped bit
    reorder: float = 0.0    # fraction of packets swapped with the next one
    drift: float = 0.0      # sample clock error, 0.02 means 2 % fast
    noise: float = 0.0      # extra Gaussian noise, in ADC counts


def _pick(rng, total, fraction):
    """Choose an exact number of packet indexes (at least 1 if the fault is on)."""
    if fraction <= 0:
        return []
    # the first and last packets are left alone so that a loss stays visible as a gap
    return rng.sample(range(1, total - 1), max(1, round(total * fraction)))


def generate(packets=144, faults=Faults(), seed=1, base_noise=10.0, jitter_us=5.0):
    """Return (byte_stream, injected), where injected counts what was really done."""
    rng = random.Random(seed)
    period_us = 1e6 / (FS_HZ * (1 + faults.drift))
    noise = (base_noise ** 2 + faults.noise ** 2) ** 0.5
    frames = []
    for seq in range(packets):
        samples = []
        for k in range(protocol.SAMPLES):
            n = seq * protocol.SAMPLES + k
            t_us = max(0, round(n * period_us + rng.gauss(0, jitter_us)))
            value = round(clean_counts(t_us / 1e6) + rng.gauss(0, noise))
            samples.append((t_us, value))
        frames.append(protocol.encode(seq, samples))

    corrupted = _pick(rng, packets, faults.corrupt)
    for i in corrupted:
        frame = bytearray(frames[i])
        # flip a bit in the sample data or CRC; header damage would show up as loss instead
        frame[rng.randrange(5, len(frame))] ^= 1 << rng.randrange(8)
        frames[i] = bytes(frame)

    swaps = _pick(rng, packets, faults.reorder)
    used = set()
    swapped = 0
    for i in sorted(swaps):
        if i not in used and i + 1 not in used:
            frames[i], frames[i + 1] = frames[i + 1], frames[i]
            used.update((i, i + 1))
            swapped += 1

    dropped = set(_pick(rng, packets, faults.drop))
    stream = b"".join(f for i, f in enumerate(frames) if i not in dropped)
    return stream, {"drop": len(dropped), "corrupt": len(corrupted), "reorder": swapped}
