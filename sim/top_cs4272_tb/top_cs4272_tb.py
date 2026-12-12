import cocotb

from cocotb.clock import Clock
from cocotb.triggers import (
    RisingEdge,
    FallingEdge,
    Timer,
    ClockCycles,
    with_timeout
)

from cocotbext.i2c import I2cMemory

@cocotb.test()
async def top_cs4272_tb(dut):

    # ================================================
    # Clock
    # ================================================

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    cocotb.start_soon(
        Clock(dut.MCLK, 81.38, unit="ns").start()
    )

    # ================================================
    # I2C slave model
    # ================================================

    slave = I2cMemory(
        dut.sda_bus,
        dut.sda_slave_o,
        dut.scl_bus,
        dut.scl_slave_o,
        addr=0x10,
        size=256
    )

    # ================================================
    # Initialize inputs
    # ================================================

    dut.rst.value = 1

    dut.sda_slave_o.value = 1
    dut.scl_slave_o.value = 1
    

    # =================================================
    # Reset
    # =================================================

    await Timer(200, unit="ns")

    dut.rst.value = 0

    dut._log.info("Reset released")

    # ================================================
    # Wait for completion
    # ================================================

    await with_timeout(
        RisingEdge(dut.done_init),
        10,
        "ms"
    )

    await ClockCycles(dut.clk, 5)

    dut._log.info("Init completed")

    received_data = slave.read_mem(0x07, 1)

    dut._log.info(
        f"Register 0x07 = {received_data.hex()}"
    )

    assert received_data == bytes([0x03]), \
        f"Expected 0x03, got {received_data.hex()}"

    assert int(dut.err_init.value) == 0, \
        "Erreur détécté !"

    assert int(dut.done_init.value) == 1, \
        "Signal de done à 0 !"

    dut._log.info(
        "Signal done détécté !"
    )

    dut._log.info("CS4272 init test passed !")