"""Send bytes over a virtual serial port (Linux pseudo-terminal) and read them with pyserial."""
import os
import threading

import serial


def through_serial(stream: bytes) -> bytes:
    master, slave = os.openpty()
    try:
        with serial.Serial(os.ttyname(slave), 115200, timeout=0.5) as port:
            def send():
                view = memoryview(stream)
                while view:
                    view = view[os.write(master, view[:512]):]

            writer = threading.Thread(target=send, daemon=True)
            writer.start()
            received = bytearray()
            while len(received) < len(stream):
                chunk = port.read(min(4096, len(stream) - len(received)))
                if not chunk:
                    break
                received += chunk
            writer.join(timeout=2)
            return bytes(received)
    finally:
        os.close(master)
        os.close(slave)
