from ecgsim import protocol

SAMPLES = [(k * 2778, k - 12) for k in range(protocol.SAMPLES)]


def test_crc_known_value():
    assert protocol.crc16(b"123456789") == 0x29B1


def test_round_trip():
    packets, errors = protocol.decode_stream(protocol.encode(7, SAMPLES))
    assert errors == 0
    assert packets == [(7, SAMPLES)]


def test_every_single_bit_flip_is_rejected():
    frame = protocol.encode(7, SAMPLES)
    for byte in range(len(frame)):
        for bit in range(8):
            bad = bytearray(frame)
            bad[byte] ^= 1 << bit
            assert protocol.decode_stream(bytes(bad))[0] == [], (byte, bit)


def test_resync_after_garbage_and_truncation():
    good = protocol.encode(1, SAMPLES)
    stream = b"\x00\xaa\x55junk" + good[:40] + good + protocol.encode(2, SAMPLES)
    packets, _ = protocol.decode_stream(stream)
    assert [seq for seq, _ in packets] == [1, 2]
