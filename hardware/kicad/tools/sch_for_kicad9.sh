#!/bin/bash
# Make a KiCad-9-loadable copy of the KiCad-10-format schematic the MCP backend writes.
# usage: sch_for_kicad9.sh <src.kicad_sch> <dest_dir>
src="$1"; dst="$2"; mkdir -p "$dst"
sed -E 's/\(version 20260101\)/(version 20250114)/; s/\(generator_version "10.0"\)/(generator_version "9.0")/' "$src" \
 | grep -vE '^\s*\((in_pos_files|show_name|do_not_autoplace) (yes|no)\)\s*$' \
 | grep -vE '^\s*\(body_style [0-9]+\)\s*$' > "$dst/$(basename "$src")"
d=$(dirname "$src"); cp "$d"/*.kicad_pro "$d"/sym-lib-table "$d"/fp-lib-table "$dst"/ 2>/dev/null; ln -sfn "$d/lib" "$dst/lib"
