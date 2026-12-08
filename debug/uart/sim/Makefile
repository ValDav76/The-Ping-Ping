# Makefile

# defaults
SIM ?= ghdl
TOPLEVEL_LANG ?= vhdl

# use VHDL_SOURCES for VHDL files

VHDL_SOURCES_DEBUG_LIB += \
					$(PWD)/../rtl/baud_gen.vhd \
					$(PWD)/../rtl/uart_tx.vhd 
VHDL_SOURCES += \
    $(PWD)/../rtl/uart_debug_top.vhd

VHDL_LIB_ORDER = DEBUG_LIB work


# TOPLEVEL is the name of the toplevel module in your Verilog or VHDL file
TOPLEVEL = uart_debug_top

# MODULE is the basename of the Python test file
MODULE = uart_debug_tb


# Arguments passés à la compilation et à l'élaboration (Crucial pour garder la hiérarchie)
COMPILE_ARGS += -O0

# Conserve vos arguments de simulation
SIM_ARGS += --wave=wave.ghw 

EXTRA_ARGS += --std=08
# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim