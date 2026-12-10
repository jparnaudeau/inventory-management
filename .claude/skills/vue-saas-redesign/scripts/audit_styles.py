#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jerome PARNAUDEAU
"""List hard-coded colors left in the styles of a Vue app.

After a redesign, every color in .vue style blocks and .css files should come
from the design tokens (var(--color-...)). This script reports the literal
colors that remain (hex, rgb/rgba, hsl/hsla, common named colors such as
white or black), file by file, so they can be
replaced or deliberately kept.

Reads: .vue and .css files under the given directory (node_modules, dist and
hidden directories are skipped). Writes nothing, runs nothing, no network.
The tokens file itself (any file named tokens.css) is skipped, because it is
where the literal colors belong.

Known limit: an id selector made only of hex letters (#add, #fade) is
reported as a color; a person checks each finding before changing it.

Usage: python3 audit_styles.py <src-dir> [--json]
Exit codes: 0 no literal color found, 1 literal colors found, 2 usage error.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SKIPPED_DIRS = {"node_modules", "dist", "build", "coverage"}
COLOR_PATTERN = re.compile(
    r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b"
    r"|\b(?:rgba?|hsla?)\([^)]*\)"
    # Named colors as declaration values only: the lookarounds skip
    # property names (white-space), class names (.red) and custom properties.
    r"|(?<=[:\s,(])(?:white|black|red|green|blue|gray|grey|orange|yellow|purple|pink|navy|silver)(?![-\w])"
)
STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.DOTALL | re.IGNORECASE)


def style_sections(path: Path, text: str):
    """Yield (start_line, css_text) for the parts of a file that hold CSS."""
    if path.suffix == ".css":
        yield 1, text
        return
    for match in STYLE_BLOCK.finditer(text):
        start_line = text.count("\n", 0, match.start(1)) + 1
        yield start_line, match.group(1)


def strip_comments(css: str) -> str:
    # Keep newlines so reported line numbers stay right.
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.DOTALL)


def find_literal_colors(path: Path, text: str):
    findings = []
    for start_line, css in style_sections(path, text):
        for offset, line in enumerate(strip_comments(css).split("\n")):
            for match in COLOR_PATTERN.finditer(line):
                findings.append({"line": start_line + offset, "value": match.group(0)})
    return findings


def iter_style_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".vue", ".css"}:
            continue
        relative_parts = path.relative_to(root).parts
        if any(part in SKIPPED_DIRS or part.startswith(".") for part in relative_parts[:-1]):
            continue
        if path.name == "tokens.css":
            continue
        yield path


def audit(root: Path):
    report = {}
    for path in iter_style_files(root):
        findings = find_literal_colors(path, path.read_text(encoding="utf-8", errors="replace"))
        if findings:
            report[str(path.relative_to(root))] = findings
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="List hard-coded colors left in a Vue app's styles.")
    parser.add_argument("src_dir", help="directory to scan, usually the app's src/")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    root = Path(args.src_dir)
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2

    report = audit(root)
    if args.json:
        print(json.dumps(report, indent=2))
    elif not report:
        print("No literal color found in style blocks.")
    else:
        total = sum(len(items) for items in report.values())
        print(f"{total} literal color(s) in {len(report)} file(s):")
        for file_name, items in report.items():
            print(f"\n{file_name}")
            for item in items:
                print(f"  line {item['line']}: {item['value']}")
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main())
