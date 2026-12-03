#!/usr/bin/env python3
"""
Convert a Julia Jupyter notebook (.ipynb) to a Julia script (.jl).

Rules:
- Markdown cells become Julia comment blocks, with "# " before each line.
- Single-line comments in code cells are changed from "#" to "##".
- Markdown display math ($$...$$) becomes ```math ... ```.
- Markdown inline math ($...$) becomes ``...``.
- Markdown list markers "-  " are normalized to "- ".
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def convert_markdown_math(text: str) -> str:
    # Convert display math first, including expressions spanning multiple lines.
    text = re.sub(
        r"\$\$(.*?)\$\$",
        lambda m: "```math\n" + m.group(1).strip("\n") + "\n```",
        text,
        flags=re.DOTALL,
    )

    # Convert remaining inline math. Do not match the dollar signs belonging
    # to display math (those have already been replaced).
    text = re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)", r"``\1``", text)

    # Normalize Markdown list spacing as requested.
    text = re.sub(r"(?m)^(\s*)-\s{2,}", r"\1- ", text)
    return text


def convert_code_comments(code: str) -> str:
    """Change leading single-hash Julia comments to double-hash comments.

    This intentionally targets comments at the beginning of a line (possibly
    indented), so '#' characters inside strings or inline expressions remain
    untouched. Existing '##' and Julia block comments '#=' are preserved.
    """
    return re.sub(r"(?m)^([ \t]*)#(?![#=])", r"\1##", code)


def notebook_to_julia(input_path: Path, output_path: Path) -> None:
    notebook = json.loads(input_path.read_text(encoding="utf-8"))
    output_parts: list[str] = []

    for cell in notebook.get("cells", []):
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(source)

        cell_type = cell.get("cell_type")

        if cell_type == "markdown":
            markdown = convert_markdown_math(source)
            # Prefix every Markdown line, including blank lines, with "# ".
            commented = "\n".join("# " + line for line in markdown.splitlines())
            output_parts.append(commented)
        elif cell_type == "code":
            output_parts.append(convert_code_comments(source))
        # Raw/unknown cell types are skipped.

    output_path.write_text("\n\n".join(output_parts).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a Julia .ipynb notebook to a commented .jl file."
    )
    parser.add_argument("input", type=Path, help="Input .ipynb file")
    parser.add_argument(
        "output", nargs="?", type=Path,
        help="Output .jl file (default: same name as input)"
    )
    args = parser.parse_args()

    output = args.output or args.input.with_suffix(".jl")
    notebook_to_julia(args.input, output)
    print(f"Julia file written to: {output}")


if __name__ == "__main__":
    main()
