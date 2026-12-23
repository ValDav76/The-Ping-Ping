#!/usr/bin/env python3
"""Generate a Vivado project Tcl script from a project YAML file."""

import argparse
import os
import re
import subprocess
from pathlib import Path

import yaml


IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PROJECT_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
FPGA_PART = "xc7a35tcpg236-1"
SOURCE_GROUPS = ("common", "synthesis", "simulation")


def tcl_word(value):
    """Return a Tcl quoted word with substitutions escaped."""
    if "\n" in value or "\r" in value or "\0" in value:
        raise ValueError("Tcl values must not contain newlines or NUL characters")
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("$", "\\$")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
    return f'"{escaped}"'


def load_project(project_file):
    with project_file.open(encoding="utf-8") as source:
        project = yaml.safe_load(source)

    if not isinstance(project, dict):
        raise ValueError("the YAML root must be a mapping")

    metadata = project.get("project")
    sources_hdl = project.get("sources_hdl")
    if not isinstance(metadata, dict):
        raise ValueError("'project' must be a mapping")
    if not isinstance(sources_hdl, dict):
        raise ValueError("'sources_hdl' must be a mapping")
    unknown_groups = set(sources_hdl) - set(SOURCE_GROUPS)
    if unknown_groups:
        raise ValueError(
            "'sources_hdl' contains unsupported groups: "
            + ", ".join(sorted(unknown_groups))
        )

    name = metadata.get("name")
    top = metadata.get("top")
    standard = str(metadata.get("standard", "08"))
    if not isinstance(name, str) or not PROJECT_NAME.fullmatch(name):
        raise ValueError("'project.name' must be a valid Vivado project name")
    if not isinstance(top, str) or not IDENTIFIER.fullmatch(top):
        raise ValueError("'project.top' must be a valid VHDL identifier")
    if standard != "08":
        raise ValueError("only VHDL-2008 projects are supported")

    groups = {group: [] for group in SOURCE_GROUPS}
    assigned_libraries = {}
    for group in SOURCE_GROUPS:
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
            path = Path(file_path)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(
                    f"source path '{file_path}' must be relative to the project root"
                )
            if not isinstance(library, str) or not IDENTIFIER.fullmatch(library):
                raise ValueError(
                    f"each 'sources_hdl.{group}' entry must have a valid 'library'"
                )
            source_path = path.as_posix()
            previous = assigned_libraries.get(source_path)
            if previous is not None and previous != library:
                raise ValueError(
                    f"source '{source_path}' is assigned to multiple libraries"
                )
            if not (project_file.parent / path).is_file():
                raise ValueError(f"source file does not exist: '{source_path}'")
            assigned_libraries[source_path] = library
            groups[group].append((source_path, library))

    constraints = project.get("constraints", [])
    if not isinstance(constraints, list):
        raise ValueError("'constraints' must be a list")
    constraint_paths = []
    for constraint in constraints:
        if not isinstance(constraint, str) or not constraint.endswith(".xdc"):
            raise ValueError("each constraint must be a relative .xdc path")
        path = Path(constraint)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(
                f"constraint path '{constraint}' must be relative to the project root"
            )
        candidates = (
            project_file.parent / path,
            project_file.parent / "constraints" / path,
        )
        resolved = next(
            (candidate for candidate in candidates if candidate.is_file()), None
        )
        if resolved is None:
            raise ValueError(f"constraint file does not exist: '{constraint}'")
        constraint_paths.append(resolved.relative_to(project_file.parent).as_posix())

    return name, top, groups, constraint_paths


def tagged_project_name(base_name, project_root):
    try:
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise ValueError("Git is required to determine the project tag") from error
    except subprocess.CalledProcessError as error:
        raise ValueError(
            f"could not determine a Git tag in '{project_root}'; "
            "ensure the repository has fetched tags"
        ) from error

    tag = result.stdout.strip()
    project_name = f"{base_name}-{tag}"
    if not tag or not PROJECT_NAME.fullmatch(project_name):
        raise ValueError(f"Git tag '{tag}' is not valid in a Vivado project name")
    return project_name


def tcl_content(project_file, output_file):
    name, top, groups, constraints = load_project(project_file)
    name = tagged_project_name(name, project_file.parent)
    project_root_relative = Path(
        os.path.relpath(project_file.parent, output_file.parent)
    ).as_posix()
    lines = [
        "# Generated by gen_vivado.py; do not edit.",
        "set script_dir [file dirname [file normalize [info script]]]",
        "set project_root [file normalize [file join $script_dir "
        f"{tcl_word(project_root_relative)}]]",
        "",
        "# Digilent CMOD A7-35T (Artix-7 XC7A35T).",
        "create_project -force "
        f"{tcl_word(name)} [file join $project_root "
        f"{tcl_word('vivado/' + name)}] -part {FPGA_PART}",
        "set_property target_language VHDL [current_project]",
        "set_property simulator_language Mixed [current_project]",
        "set_property default_lib work [current_project]",
        "",
    ]

    def add_source(fileset, source_path, library, index):
        variable = f"source_file_{fileset}_{index}"
        lines.extend(
            [
                f"set {variable} [add_files -fileset {fileset} -norecurse "
                f"[file join $project_root {tcl_word(source_path)}]]",
                f"set_property library {tcl_word(library)} ${variable}",
                f"set_property file_type {{VHDL 2008}} ${variable}",
            ]
        )

    for index, (source_path, library) in enumerate(groups["common"], start=1):
        add_source("sources_1", source_path, library, index)
    for index, (source_path, library) in enumerate(groups["synthesis"], start=1):
        add_source("sources_1", source_path, library, len(groups["common"]) + index)
    if groups["common"] or groups["synthesis"]:
        lines.extend(
            [
                f"set_property top {tcl_word(top)} [get_filesets sources_1]",
                "",
            ]
        )

    for index, (source_path, library) in enumerate(groups["common"], start=1):
        add_source("sim_1", source_path, library, index)
    for index, (source_path, library) in enumerate(groups["simulation"], start=1):
        add_source("sim_1", source_path, library, len(groups["common"]) + index)

    if constraints:
        lines.append("")
        for constraint in constraints:
            lines.append(
                "add_files -fileset constrs_1 -norecurse "
                f"[file join $project_root {tcl_word(constraint)}]"
            )
    lines.extend(
        [
            "",
            "update_compile_order -fileset sources_1",
            "update_compile_order -fileset sim_1",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "project_yaml",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "project.yaml",
        help="project YAML input (default: project.yaml at the project root)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Tcl output file (default: vivado-project/vivado_project.tcl)",
    )
    args = parser.parse_args()
    project_file = args.project_yaml.resolve()
    output_file = (
        args.output or project_file.parent / "vivado-project" / "vivado_project.tcl"
    ).resolve()

    try:
        content = tcl_content(project_file, output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(content, encoding="utf-8")
    except (OSError, yaml.YAMLError, ValueError) as error:
        parser.error(str(error))

    print(f"Vivado Tcl generated at {output_file}")


if __name__ == "__main__":
    main()
