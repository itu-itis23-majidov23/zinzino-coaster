#!/bin/bash
# Fabrication outputs for JLCPCB: gerbers + drill, pick&place (CPL), BOM, PDFs, renders.
# Usage: tools/export.sh   (run from hardware/kicad or anywhere)
set -e
KD="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$KD/fab"; rm -rf "$OUT"; mkdir -p "$OUT/gerbers" "$OUT/doc"
PCB="$KD/zinzino_coaster.kicad_pcb"

# --- board ---
kicad-cli pcb drc --severity-all --exit-code-violations -o "$OUT/doc/drc.rpt" "$PCB" || echo "DRC reported violations (see fab/doc/drc.rpt)"
kicad-cli pcb export gerbers --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
  --subtract-soldermask --no-x2 --use-drill-file-origin -o "$OUT/gerbers/" "$PCB"
kicad-cli pcb export drill --format excellon --excellon-units mm --generate-map --map-format gerberx2 -o "$OUT/gerbers/" "$PCB"
kicad-cli pcb export pos --format csv --units mm --side both --smd-only --use-drill-file-origin -o "$OUT/cpl_raw.csv" "$PCB"
kicad-cli pcb export pdf --layers "F.Cu,F.SilkS,F.Fab,Edge.Cuts" -o "$OUT/doc/top.pdf" "$PCB"
kicad-cli pcb export pdf --layers "B.Cu,B.SilkS,B.Fab,Edge.Cuts" --mirror -o "$OUT/doc/bottom.pdf" "$PCB"
kicad-cli pcb export svg --layers "F.Cu,B.Cu,F.SilkS,F.Fab,Edge.Cuts" --page-size-mode 2 --exclude-drawing-sheet -o "$OUT/doc/top.svg" "$PCB"
(cd "$OUT/gerbers" && zip -q -r ../zinzino_coaster_gerbers.zip .)

# --- schematic (KiCad-9-loadable copy if kicad-cli is 9.x) ---
SCH="$KD/zinzino_coaster.kicad_sch"
if kicad-cli version | grep -q '^9\.'; then TMP=$(mktemp -d); "$KD/tools/sch_for_kicad9.sh" "$SCH" "$TMP"; SCH="$TMP/zinzino_coaster.kicad_sch"; fi
kicad-cli sch erc --severity-all -o "$OUT/doc/erc.rpt" "$SCH" || true
kicad-cli sch export pdf -o "$OUT/doc/schematic.pdf" "$SCH"
kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,${QUANTITY},${DNP}' --labels "Reference,Value,Footprint,LCSC,Qty,DNP" \
  --group-by "Value,Footprint,LCSC" -o "$OUT/bom_raw.csv" "$SCH"
echo "exports written to $OUT"; ls -R "$OUT" | head -40
