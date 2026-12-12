import cocotb

from cocotb.clock import Clock
from cocotb.triggers import Timer, with_timeout
from cocotbext.uart import UartSink


UART_BAUDRATE = 115_200
UART_CLOCK_PERIOD_NS = 83.333
MESSAGE_WIDTH_BYTES = 4
MESSAGES_PER_GROUP = 3
MESSAGE_GROUPS = 30
MESSAGE_COUNT = MESSAGES_PER_GROUP * MESSAGE_GROUPS
RECEIVE_TIMEOUT_MS = 100
STATIC_MESSAGE = 0x00FACADE


async def receive_bytes(uart, byte_count):
    received = bytearray()
    while len(received) < byte_count:
        received.extend(await uart.read(1))
    return bytes(received)


def decode_messages(data):
    return [
        int.from_bytes(data[offset : offset + MESSAGE_WIDTH_BYTES], "big")
        for offset in range(0, len(data), MESSAGE_WIDTH_BYTES)
    ]


@cocotb.test()
async def test_top_ping_ping_uart_messages(dut):
    dut.arst.value = 0
    dut.I2S_SDIN.value = 0

    cocotb.start_soon(
        Clock(dut.clk_12mhz, UART_CLOCK_PERIOD_NS, unit="ns").start()
    )
    uart = UartSink(
        dut.TX,
        baud=UART_BAUDRATE,
        bits=8,
        stop_bits=1,
    )

    await Timer(20, unit="us")
    dut.arst.value = 1

    received = await with_timeout(
        receive_bytes(uart, MESSAGE_COUNT * MESSAGE_WIDTH_BYTES),
        RECEIVE_TIMEOUT_MS,
        "ms",
    )
    messages = decode_messages(received)

    assert len(messages) == MESSAGE_COUNT, (
        f"Expected {MESSAGE_COUNT} UART messages, received {len(messages)}"
    )

    previous_time = -1
    for group_index in range(MESSAGE_GROUPS):
        group = messages[
            group_index * MESSAGES_PER_GROUP :
            (group_index + 1) * MESSAGES_PER_GROUP
        ]
        constant_message, time_message, status_message = group

        assert constant_message == STATIC_MESSAGE, (
            f"Group {group_index}: expected 0x{STATIC_MESSAGE:08X}, "
            f"received 0x{constant_message:08X}"
        )
        assert time_message > previous_time, (
            f"Group {group_index}: timer message did not increase "
            f"({previous_time} -> {time_message})"
        )
        assert status_message & 0xFFFFFFFC == 0, (
            f"Group {group_index}: invalid debug status "
            f"0x{status_message:08X}"
        )
        previous_time = time_message

    dut._log.info(
        "Received %d groups of %d UART messages",
        MESSAGE_GROUPS,
        MESSAGES_PER_GROUP,
    )
