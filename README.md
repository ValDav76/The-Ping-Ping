# The Ping Ping

## Repository layout

```text
.
├── project.yaml          # HDL sources, libraries, and simulation settings
├── rtl/                  # Design VHDL, organized by block
├── sim/                  # Cocotb tests and simulation-specific VHDL
│   └── I2C/
│       ├── i2c_seq_tb.py
│       └── wrapper_top_i2c_seq.vhd
├── script/
│   ├── gen_simu.py       # Generates one Cocotb Makefile per simulation
│   ├── gen_library_mapping.py  # Generates the Sigasi library mapping
│   └── gen_vivado.py     # Generates a Vivado project Tcl script
└── make_simu/             # Generated Makefiles and simulation build output
    └── <simulation>/
        └── Makefile
```

Each testbench lives in a directory under `sim/`. It contains a Python Cocotb
module and may also contain VHDL files required only by that testbench. A
simulation directory does not need its own Makefile.

`project.yaml` describes the VHDL sources and their libraries:

- `sources_hdl.common` lists sources shared by simulations.
- `sources_hdl.simulation` lists simulation-specific HDL sources.
- `sources_hdl.synthesis` lists synthesis sources; the Cocotb Makefile
  generator does not include this group.
- `simulation` configures each testbench's name, top-level VHDL entity, and
  optional top-level library and generic overrides.

For example, generic overrides on a testbench top are declared under that
simulation and passed to GHDL when the generated Makefile runs:

```yaml
simulation:
  - name: uart_debug_tb
    top: wrapper_uart_debug_tb
    top_lib: DEBUG_LIB
    generics:
      G_GAP_MSG_DIV: 10000
```

The generator locates the Python module under `sim/` using the configured
`module` name, which defaults to the simulation `name`. Any `.vhd` files in
that module's directory are added to the generated Makefile automatically.
For example, the `i2c_seq_tb` configuration uses `sim/I2C/i2c_seq_tb.py` and
the adjacent `wrapper_top_i2c_seq.vhd`.

## Requirements

Install the Python dependencies and make sure GHDL is installed and available
on `PATH`. Install the project in editable mode to add its commands to the
active Python environment:

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install -e .
```

## Generate and run testbenches

From the repository root, generate a Makefile for every entry in
`project.yaml`:

```bash
gen-simu
```

You can also pass a different project YAML file:

```bash
gen-simu path/to/project.yaml
```

The generated Makefiles are written to `make_simu/<simulation-name>/`. Run a
testbench with `make -C` and its generated directory. For the configured
`i2c_seq_tb` test:

```bash
make -C make_simu/i2c_seq_tb
```

The full `top_ping_ping` UART test receives 30 groups of three 32-bit messages:

```bash
make -C make_simu/ping_ping_top_uart
```

Regenerate the Makefiles after changing `project.yaml` or adding a testbench.
Do not edit the generated Makefiles manually.

## Generate the Sigasi library mapping

Generate `.library_mapping.xml` from all VHDL sources and library assignments
in `project.yaml`:

```bash
gen-library-mapping
```

The mapping is written next to the YAML file. Pass another YAML file to
generate its mapping alongside it:

```bash
gen-library-mapping path/to/project.yaml
```

## Generate the Vivado project script

Generate and run a Tcl script that creates a Vivado project for the Digilent
CMOD A7-35T:

```bash
gen-vivado
vivado -mode batch -source vivado-project/vivado_project.tcl
```

The script uses the HDL source groups and library assignments in
`project.yaml`. Common sources are added to both synthesis and simulation,
synthesis-only sources to the synthesis fileset, and simulation-only sources
to the simulation fileset. The configured XDC is added to the constraints
fileset. The Vivado project name appends the nearest Git tag to the configured
project name (for example, `The-Ping-Ping-v0.1.2`), so make sure the repository
has its tags fetched. Pass a different YAML file or output path when needed:

```bash
gen-vivado path/to/project.yaml --output path/to/project.tcl
```
