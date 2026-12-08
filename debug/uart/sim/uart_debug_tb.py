
import cocotb

from cocotb.clock import Clock
from cocotb.triggers import ClockCycles
from cocotb.utils import get_sim_time
from cocotb.triggers import with_timeout
from cocotbext.uart import UartSink
from cocotb.triggers import Timer



CLK_FREQ = 100_000_000
BAUDRATE = 115200
N_MSG = 3
MSG_WIDTH = 32


def pack_messages(messages):
    """Pack messages into data_reg.
    Message 0 occupies the least significant 32 bits.
    """
    value = 0

    for i, msg in enumerate(messages):
        value |= msg << (i * MSG_WIDTH)

    return value


def expected_bytes(messages):
    """Convert each 32-bit message into 4 MSB-first bytes."""
    result = bytearray()

    for msg in messages:
        result.extend(msg.to_bytes(4, byteorder="big"))

    return bytes(result)


@cocotb.test()
async def test_uart_debug_top(dut):

    # Clock
    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # UART receiver
    uart = UartSink(
        dut.txd,
        baud=BAUDRATE,
        bits=8,
        stop_bits=1
    )

    # Test messages
    messages = [
        0x12345678,
        0xABCDEF01,
        0xDEADBEEF
    ]

    expected = expected_bytes(messages)

    dut._log.info(f"Expected UART data: {expected.hex(' ')}")

    # Prepare input
    dut.data_reg.value = pack_messages(messages)

    # Reset
    dut.rst.value = 1
    await ClockCycles(dut.clk, 10)

    dut.rst.value = 0

    # First transmission
    dut._log.info("Waiting for first transmission...")

    
    # Attendre 10 ms
    await Timer(120, unit="ms")

    # Récupérer les données disponibles
    received = uart.read_nowait()

    assert received == expected, (
        f"First transmission mismatch!\n"
        f"Expected: {expected.hex(' ')}\n"
        f"Received: {received.hex(' ')}"
    )

    dut._log.info("First transmission OK")


    dut._log.info("UART DEBUG TOP TEST PASSED")
