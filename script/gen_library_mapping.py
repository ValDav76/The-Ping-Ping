#!/usr/bin/env python3
"""Generate a Sigasi library mapping file from a project YAML file."""

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


LIBRARY_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SIGASI_NAMESPACE = "com.sigasi.hdt.vhdl.scoping.librarymapping"
SIGASI_PREFIX = "com.sigasi.hdt.shared.librarymapping.model"
ET.register_namespace(SIGASI_PREFIX, SIGASI_NAMESPACE)

DEFAULT_MAPPINGS = (
    ("Common Libraries/IEEE", "ieee"),
    ("Common Libraries/IEEE Synopsys", "ieee"),
    ("Common Libraries/STD", "std"),
    ("Common Libraries/unisim", "unisim"),
    ("Common Libraries", "not mapped"),
    ("", "work"),
)


def load_sources(project_file):
    with project_file.open(encoding="utf-8") as source:
        project = yaml.safe_load(source)

    if not isinstance(project, dict):
        raise ValueError("the YAML root must be a mapping")

    sources_hdl = project.get("sources_hdl", {})
    if not isinstance(sources_hdl, dict):
        raise ValueError("'sources_hdl' must be a mapping")

    mappings = {}
    for group, entries in sources_hdl.items():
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
            if Path(file_path).is_absolute() or ".." in Path(file_path).parts:
                raise ValueError(
                    f"source path '{file_path}' must be relative to the project root"
                )
            if not isinstance(library, str) or not LIBRARY_NAME.fullmatch(library):
                raise ValueError(
                    f"each 'sources_hdl.{group}' entry must have a valid 'library'"
                )

            location = Path(file_path).as_posix()
            previous_library = mappings.get(location)
            if previous_library is not None and previous_library != library:
                raise ValueError(
                    f"source '{location}' is assigned to multiple libraries"
                )
            mappings[location] = library

    return mappings


def mapping_content(sources):
    root = ET.Element(
        f"{{{SIGASI_NAMESPACE}}}LibraryMappings",
        {"Version": "2"},
    )
    for location, library in sources.items():
        ET.SubElement(
            root,
            f"{{{SIGASI_NAMESPACE}}}Mappings",
            {"Location": location, "Library": library},
        )
    for location, library in DEFAULT_MAPPINGS:
        ET.SubElement(
            root,
            f"{{{SIGASI_NAMESPACE}}}Mappings",
            {"Location": location, "Library": library},
        )

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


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
    output_file = project_file.parent / ".library_mapping.xml"

    try:
        sources = load_sources(project_file)
        output_file.write_bytes(mapping_content(sources))
    except (OSError, yaml.YAMLError, ValueError) as error:
        parser.error(str(error))

    print(f"Sigasi library mapping generated at {output_file}")


if __name__ == "__main__":
    main()
