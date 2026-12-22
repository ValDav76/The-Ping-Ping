#!/usr/bin/env python3
"""Generate one cocotb Makefile per simulation in a project YAML file."""

import argparse
import math
import re
import shlex
import sys
from pathlib import Path

import yaml


LIBRARY_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def load_simulations(project_file):
    with project_file.open(encoding="utf-8") as source:
        project = yaml.safe_load(source)

    if not isinstance(project, dict):
        raise ValueError("the YAML root must be a mapping")

    sources_hdl = project.get("sources_hdl", {})
    simulations = project.get("simulation", [])
    if not isinstance(sources_hdl, dict):
        raise ValueError("'sources_hdl' must be a mapping")
    if not isinstance(simulations, list):
        raise ValueError("'simulation' must be a list")

    sources = []
    for group in ("common", "simulation"):
        entries = sources_hdl.get(group, [])
        if not isinstance(entries, list):
            raise ValueError(f"'sources_hdl.{group}' must be a list")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"entries in 'sources_hdl.{group}' must be mappings")
            file_path = entry.get("file")
            library = entry.get("library")
            if not isinstance(file_path, str) or not file_path.endswith(".vhd"):
                raise ValueError(
                    f"each 'sources_hdl.{group}' entry must have a .vhd 'file'"
                )
            if not isinstance(library, str) or not LIBRARY_NAME.fullmatch(library):
                raise ValueError(
                    f"each 'sources_hdl.{group}' entry must have a valid 'library'"
                )
            sources.append((library, file_path))

    return sources, simulations


def simulation_directory(project_root, module):
    simulations_root = project_root / "sim"
    module_name = module.rsplit(".", maxsplit=1)[-1]
    matches = sorted(
        path.parent
        for path in simulations_root.rglob(f"{module_name}.py")
        if path.is_file()
    )
    if not matches:
        raise ValueError(
            f"simulation module '{module}' was not found under '{simulations_root}'"
        )
    if len(matches) > 1:
        raise ValueError(
            f"simulation module '{module}' is ambiguous under '{simulations_root}'"
        )
    return matches[0]


def simulation_generics(simulation, name):
    generics = simulation.get("generics", {})
    if not isinstance(generics, dict):
        raise ValueError(f"simulation '{name}' has invalid 'generics'")

    arguments = []
    for generic, value in generics.items():
        if not isinstance(generic, str) or not LIBRARY_NAME.fullmatch(generic):
            raise ValueError(f"simulation '{name}' has an invalid generic name")

        if isinstance(value, bool):
            value_text = str(value).lower()
        elif isinstance(value, int):
            value_text = str(value)
        elif isinstance(value, float) and math.isfinite(value):
            value_text = str(value)
        elif isinstance(value, str) and not any(
            character in value for character in ("\n", "\r", "\0", "$", "#")
        ):
            value_text = value
        else:
            raise ValueError(
                f"simulation '{name}' has an invalid value for generic '{generic}'"
            )

        arguments.append(shlex.quote(f"-g{generic}={value_text}"))

    return arguments


def makefile_content(simulation, sources, project_root, simulation_dir):
    grouped_sources = {}
    for library, file_path in sources:
        grouped_sources.setdefault(library, []).append(file_path)

    top = simulation.get("top")
    name = simulation.get("name")
    if (
        not isinstance(name, str)
        or not name
        or name in {".", ".."}
        or "/" in name
        or "\\" in name
    ):
        raise ValueError("each simulation must have a simple, non-empty 'name'")
    if not isinstance(top, str) or not top or "\n" in top or "\r" in top:
        raise ValueError(f"simulation '{name}' must have a non-empty 'top'")

    top_library = simulation.get("top_lib")
    if top_library is not None and (
        not isinstance(top_library, str)
        or not LIBRARY_NAME.fullmatch(top_library)
    ):
        raise ValueError(f"simulation '{name}' has an invalid 'top_lib'")

    module = simulation.get("module", name)
    if (
        not isinstance(module, str)
        or not module
        or "\n" in module
        or "\r" in module
    ):
        raise ValueError(f"simulation '{name}' has an invalid 'module'")
    generic_arguments = simulation_generics(simulation, name)

    local_library = top_library or "work"
    source_paths = {
        (project_root / file_path).resolve()
        for library, file_path in sources
    }
    for file_path in sorted(simulation_dir.glob("*.vhd")):
        if file_path.resolve() not in source_paths:
            grouped_sources.setdefault(local_library, []).append(
                file_path.relative_to(project_root).as_posix()
            )

    simulation_path = simulation_dir.relative_to(project_root).as_posix()
    libraries = list(grouped_sources)
    if top_library and top_library not in libraries:
        libraries.append(top_library)
    if "work" not in libraries:
        libraries.append("work")

    lines = [
        "SIM ?= ghdl",
        "TOPLEVEL_LANG = vhdl",
        "",
        f"PROJECT_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)",
        f"SIMULATION_DIR := $(PROJECT_ROOT)/{simulation_path}",
        "export PYTHONPATH := $(SIMULATION_DIR):$(PYTHONPATH)",
        "",
    ]
    for library, files in grouped_sources.items():
        lines.append(f"VHDL_SOURCES_{library} = \\")
        for index, file_path in enumerate(files):
            continuation = " \\" if index < len(files) - 1 else ""
            lines.append(f"    $(PROJECT_ROOT)/{file_path}{continuation}")
        lines.append("")

    lines.extend(
        [
            f"VHDL_LIB_ORDER = {' '.join(libraries)}",
            "",
            f"TOPLEVEL = {top}",
        ]
    )
    if top_library:
        lines.append(f"TOPLEVEL_LIBRARY = {top_library}")
    lines.extend([f"MODULE = {module}", ""])
    lines.extend(f"SIM_ARGS += {argument}" for argument in generic_arguments)
    if generic_arguments:
        lines.append("")
    lines.extend(
        [
            "EXTRA_ARGS += --std=08",
            "SIM_ARGS += --vcd=waves.vcd",
            "",
            "include $(shell cocotb-config --makefiles)/Makefile.sim",
            "",
        ]
    )
    return "\n".join(lines)


def generate(project_file):
    sources, simulations = load_simulations(project_file)
    project_root = project_file.parent.resolve()
    output_root = project_root / "make_simu"
    output_root.mkdir(exist_ok=True)

    seen_names = set()
    for simulation in simulations:
        if not isinstance(simulation, dict):
            raise ValueError("each simulation entry must be a mapping")
        name = simulation.get("name")
        module = simulation.get("module", name)
        if not isinstance(module, str) or not module:
            raise ValueError(f"simulation '{name}' has an invalid 'module'")
        simulation_dir = simulation_directory(project_root, module)
        content = makefile_content(simulation, sources, project_root, simulation_dir)
        if name in seen_names:
            raise ValueError(f"duplicate simulation name: {name}")
        seen_names.add(name)
        makefile_dir = output_root / name
        makefile_dir.mkdir(exist_ok=True)
        (makefile_dir / "Makefile").write_text(content, encoding="utf-8")

    return output_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "project_yaml",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "project.yaml",
        help="project YAML input (default: project.yaml at the project root)",
    )
    args = parser.parse_args()
    project_file = args.project_yaml.resolve()

    try:
        output_root = generate(project_file)
    except (OSError, yaml.YAMLError, ValueError) as error:
        parser.error(str(error))

    print(f"Makefiles generated in {output_root}")


if __name__ == "__main__":
    main()