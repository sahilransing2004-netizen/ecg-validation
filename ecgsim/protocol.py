"""Packet format: SYNC(2) SEQ(2) COUNT(1) COUNT x [TIME_US(4) SAMPLE(2)] CRC16(2), little-endian."""
import struct

SYNC = b"\xaa\x55"
SAMPLES = 25
PACKET_LEN = 2 + 2 + 1 + SAMPLES * 6 + 2


def crc16(data: bytes) -> int:
    """CRC-16/CCITT-FALSE: polynomial 0x1021, initial value 0xFFFF."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def encode(seq, samples):
    """samples is a list of SAMPLES (time_us, adc_value) pairs."""
    body = struct.pack("<HB", seq & 0xFFFF, len(samples))
    body += b"".join(struct.pack("<Ih", t, v) for t, v in samples)
    return SYNC + body + struct.pack("<H", crc16(body))


def decode_stream(data: bytes):
    """Return (packets, crc_errors). After a bad packet, search for the next SYNC."""
    packets, crc_errors, i = [], 0, 0
    while True:
        i = data.find(SYNC, i)
        if i < 0 or i + PACKET_LEN > len(data):
            return packets, crc_errors
        frame = data[i:i + PACKET_LEN]
        body = frame[2:-2]
        if crc16(body) != struct.unpack("<H", frame[-2:])[0]:
            crc_errors += 1
            i += 1
            continue
        seq, count = struct.unpack("<HB", body[:3])
        packets.append((seq, [struct.unpack_from("<Ih", body, 3 + k * 6) for k in range(count)]))
        i += PACKET_LEN
