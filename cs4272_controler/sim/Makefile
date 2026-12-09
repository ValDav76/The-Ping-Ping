# Makefile

# defaults
SIM ?= ghdl
TOPLEVEL_LANG ?= vhdl

# use VHDL_SOURCES for VHDL files
VHDL_SOURCES_ping_ping_lib += $(PWD)/../../commun/ping_ping_pkg.vhd

VHDL_SOURCES_I2S_LIB = \
    $(PWD)/../../I2S/I2S_CLK/rtl/i2s_clk.vhd

VHDL_SOURCES_SYSTEM_TIMER_LIB = \
    $(PWD)/../../system_timer/rtl/system_timer.vhd

VHDL_SOURCES_I2C_LIB += \
					$(PWD)/../../I2C/I2C_pkg.vhd \
					$(PWD)/../../I2C/i2c_core/rtl/i2c_master_bit_ctrl.vhd \
					$(PWD)/../../I2C/i2c_core/rtl/i2c_master_byte_ctrl.vhd \
					$(PWD)/../../I2C/i2c_core/rtl/i2c_master_top.vhd \
					$(PWD)/../../I2C/i2c_seq/rtl/i2c_sequencer.vhd \
					$(PWD)/../../I2C/rtl/top_i2c_seq.vhd

VHDL_SOURCES_CS4272_CONTROLER += \
								$(PWD)/../rtl/CS4272_init.vhd \
								$(PWD)/../rtl/top_cs4272.vhd

VHDL_SOURCES += \
    $(PWD)/wrapper.vhd

VHDL_LIB_ORDER = ping_ping_lib I2C_LIB I2S_LIB SYSTEM_TIMER CS4272_CONTROLER work


# TOPLEVEL is the name of the toplevel module in your Verilog or VHDL file
TOPLEVEL = wrapper 

# MODULE is the basename of the Python test file
MODULE = top_cs4272_tb


# Arguments passés à la compilation et à l'élaboration (Crucial pour garder la hiérarchie)
COMPILE_ARGS += -O0

# Conserve vos arguments de simulation
SIM_ARGS += --wave=sim.vcd

EXTRA_ARGS += --std=08
# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim