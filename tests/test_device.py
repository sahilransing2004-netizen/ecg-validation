import pytest

from ecgsim.device import FS_HZ, Faults, generate
from ecgsim.transport import through_serial
from ecgsim.validator import analyse, failures

N = 144   # 144 packets x 25 samples at 360 Hz = 10 seconds


def run(faults=Faults(), seed=1):
    stream, injected = generate(N, faults, seed)
    return analyse(through_serial(stream), N), injected


def test_serial_link_is_byte_exact():
    stream, _ = generate(N)
    assert through_serial(stream) == stream


@pytest.mark.parametrize("seed", range(1, 6))
def test_healthy_device_passes_every_check(seed):
    metrics, _ = run(seed=seed)
    assert failures(metrics) == set()
    assert metrics["packets_received"] == N
    assert metrics["sample_rate_hz"] == pytest.approx(FS_HZ, rel=0.001)


def test_dropped_packets_are_counted_exactly():
    metrics, injected = run(Faults(drop=0.05))
    assert metrics["lost_packets"] == injected["drop"]
    assert failures(metrics) == {"loss"}


def test_corrupted_packets_are_rejected():
    metrics, injected = run(Faults(corrupt=0.05))
    assert metrics["lost_packets"] == injected["corrupt"]
    assert metrics["crc_errors"] >= injected["corrupt"]
    assert failures(metrics) == {"crc", "loss"}


def test_reordering_is_detected():
    metrics, injected = run(Faults(reorder=0.05))
    assert metrics["out_of_order"] == injected["reorder"]
    assert failures(metrics) == {"order"}


@pytest.mark.parametrize("drift", [0.02, -0.02])
def test_clock_drift_is_detected(drift):
    metrics, _ = run(Faults(drift=drift))
    assert failures(metrics) == {"rate"}
    assert metrics["rate_error_pct"] == pytest.approx(2.0, abs=0.1)


def test_excess_noise_is_detected():
    metrics, _ = run(Faults(noise=60))
    assert failures(metrics) == {"snr"}


def test_excess_jitter_is_detected():
    stream, _ = generate(N, jitter_us=60)
    assert failures(analyse(stream, N)) == {"jitter"}


def test_empty_stream_is_an_error():
    with pytest.raises(ValueError):
        analyse(b"", N)
