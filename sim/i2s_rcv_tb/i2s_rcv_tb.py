
import cocotb

from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge, FallingEdge, ValueChange

from cocotbext.axi import AxiStreamBus, AxiStreamSink

import random


class I2SSlave:

    def __init__(self, dut, slot_width=32):
        self.dut = dut
        self.slot_width = slot_width

    @staticmethod
    def to_unsigned(value, width):
        return value & ((1 << width) - 1)

    async def wait_channel(self, channel):
        """Wait for LRCK to reach the requested channel."""

        while int(self.dut.lrck.value) != channel:
            await ValueChange(self.dut.lrck)
            
    async def sync_channel(self, channel):
        
        if channel==0:
            await FallingEdge(self.dut.lrck)
        else:
            await RisingEdge(self.dut.lrck)
            
        await RisingEdge(self.dut.sclk)

    async def send_bit(self, bit):
        """Drive SDIN on falling SCLK."""

        await FallingEdge(self.dut.sclk)
        self.dut.sdin.value = bit

    async def send_channel(self, sample):
        """Send one complete channel, MSB first."""

        sample = self.to_unsigned(sample, self.slot_width)

        # Send all data bits
        for bit_index in range(self.slot_width - 1, -1, -1):
            bit = (sample >> bit_index) & 1
            print(f"test : {bit_index} | {bit} | lrck : {self.dut.lrck.value}")
            await self.send_bit(bit)

    async def send_frame(self, left, right):
        """Send one stereo frame."""

        # Synchronize to left channel
       
        await self.wait_channel(0)

        await self.send_channel(left)

        # Synchronize to right channel
        await self.wait_channel(1)

        await self.send_channel(right)

    async def send_frames(self, frames):
    
        await self.sync_channel(0)

        for left, right in frames:
            await self.send_frame(left, right)


@cocotb.test()
async def test_i2s_receiver(dut):

    # ----------------------------------
    # Clock generation
    # ----------------------------------

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    cocotb.start_soon(
        Clock(dut.MCLK, 81.3802, unit="ns").start()
    )

    # ----------------------------------
    # Reset
    # ----------------------------------

    dut.rst.value = 1
    dut.sdin.value = 0

    await Timer(500, unit="ns")

    dut.rst.value = 0

    await Timer(1, unit="us")

    # ----------------------------------
    # AXI Stream Sink
    # ----------------------------------

    axis_sink = AxiStreamSink(
        AxiStreamBus.from_prefix(dut, "s_axis"),
        dut.clk,
        dut.rst,
        reset_active_level=True
    )

    # ----------------------------------
    # I2S Slave
    # ----------------------------------

    i2s = I2SSlave(
        dut,
        slot_width=32
    )

    # ----------------------------------
    # Test samples (32 bits)
    # ----------------------------------

    frames = [
        (0x12345678, 0x00000000),
        (0xFFFFFFFF, -0x80000000),
        (0x00000001, -1),
        (0x00000000, 0x00000000),
        (0x123ABCDE, -123456),
        (-1000, 1000),
    ]
    
    

    N = 1000

    frames += [
        (
            random.getrandbits(32),
            (v if v < 0x80000000 else v - 0x100000000)
        )
        for v in [random.getrandbits(32)]
        for _ in range(N)
    ]

    nb_samples = len(frames) * 2

    # ----------------------------------
    # Receive AXI Stream
    # ----------------------------------

    async def receive_samples():

        received = []

        for _ in range(nb_samples):

            frame = await axis_sink.recv()

            data = int.from_bytes(
                bytes(frame.tdata),
                byteorder="little"
            )

            user = int(frame.tuser)

            received.append({
                "data": data,
                "user": user
            })

        return received

    rx_task = cocotb.start_soon(receive_samples())

    # ----------------------------------
    # Send I2S
    # ----------------------------------

    await i2s.send_frames(frames)

    # ----------------------------------
    # Collect results
    # ----------------------------------

    received = await rx_task

    # ----------------------------------
    # Verification
    # ----------------------------------

    expected = []

    for left, right in frames:
        expected.append((left, 0))
        expected.append((right, 1))

    for index, (rx, ref) in enumerate(zip(received, expected)):

        expected_data = ref[0] & 0xFFFFFFFF
        expected_user = ref[1]

        dut._log.info(
            f"Sample {index}: "
            f"DATA=0x{rx['data']:08X}, "
            f"TUSER={rx['user']}"
        )

        assert rx["data"] == expected_data, (
            f"DATA mismatch at sample {index}: "
            f"expected 0x{expected_data:08X}, "
            f"got 0x{rx['data']:08X}"
        )

        assert rx["user"] == expected_user, (
            f"TUSER mismatch at sample {index}: "
            f"expected {expected_user}, "
            f"got {rx['user']}"
        )

    dut._log.info("I2S receiver test PASSED")
