import cocotb

from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, with_timeout
from cocotbext.uart import UartSink


BAUDRATE = 115_200
MESSAGE_WIDTH = 32
MESSAGE_COUNT = 100
RECEIVE_TIMEOUT_MS = 100

TEST_MESSAGES = [
    0x00FACADE,
    0xAAAAAAAA,
    0xBBBBBBBB,
]


async def receive_bytes(uart, count):
    received = bytearray()
    while len(received) < count:
        received.extend(await uart.read(1))
    return bytes(received)


@cocotb.test()
async def test_uart_debug_top(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    uart = UartSink(
        dut.txd,
        baud=BAUDRATE,
        bits=8,
        stop_bits=1,
    )

    dut.rst.value = 1
    await ClockCycles(dut.clk, 10)
    dut.rst.value = 0

    expected_messages = [
        TEST_MESSAGES[index % len(TEST_MESSAGES)]
        for index in range(MESSAGE_COUNT)
    ]
    expected_byte_count = MESSAGE_COUNT * (MESSAGE_WIDTH // 8)
    received = await with_timeout(
        receive_bytes(uart, expected_byte_count),
        RECEIVE_TIMEOUT_MS,
        "ms",
    )
    received_messages = [
        int.from_bytes(
            received[offset : offset + MESSAGE_WIDTH // 8],
            byteorder="big",
        )
        for offset in range(0, len(received), MESSAGE_WIDTH // 8)
    ]

    assert received_messages == expected_messages, (
        f"UART message mismatch:\n"
        f"Expected: {[f'0x{message:08X}' for message in expected_messages]}\n"
        f"Received: {[f'0x{message:08X}' for message in received_messages]}"
    )

    dut._log.info("Received %d expected UART messages", MESSAGE_COUNT)
