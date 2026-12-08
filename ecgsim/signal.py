"""Synthetic ECG: P, Q, R, S and T waves as Gaussians. Not patient data."""
import math

HEART_RATE_HZ = 1.2        # 72 beats per minute
COUNTS_PER_MV = 1000
# (position within the beat 0..1, amplitude in mV, width)
WAVES = [(0.20, 0.15, 0.025), (0.37, -0.10, 0.010), (0.40, 1.00, 0.011),
         (0.43, -0.25, 0.010), (0.65, 0.30, 0.040)]


def clean_counts(t_seconds):
    phase = (t_seconds * HEART_RATE_HZ) % 1.0
    mv = sum(a * math.exp(-((phase - p) ** 2) / (2 * w * w)) for p, a, w in WAVES)
    return mv * COUNTS_PER_MV
