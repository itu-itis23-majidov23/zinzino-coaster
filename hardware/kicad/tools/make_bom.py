#!/usr/bin/env python3
"""Turn KiCad's BOM/POS exports into JLCPCB-style files:
  fab/bom_jlcpcb.csv : Comment, Designator, Footprint, LCSC Part #
  fab/cpl_jlcpcb.csv : Designator, Mid X, Mid Y, Layer, Rotation
Generic passives have no LCSC number yet -> JLCPCB's BOM tool auto-matches by value + package; fill in if you want fixed basic parts."""
import csv, os, sys, re
KD = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FAB = os.path.join(KD, "fab")
def read_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f: return list(csv.DictReader(f))
bom = read_csv(os.path.join(FAB, "bom_raw.csv"))
def pkg(fp):
    fp = fp.split(":")[-1]
    m = re.search(r"_(0402|0603|0805|1206)_", fp)
    return m.group(1) if m else fp
def expand(refs):
    """KiCad groups references as 'R1-R4' or 'R1–R4'; JLCPCB wants every designator listed."""
    out = []
    for tok in re.split(r"[,\s]+", refs.strip()):
        m = re.match(r"^([A-Za-z]+)(\d+)[-–]([A-Za-z]+)?(\d+)$", tok)
        if m and (m.group(3) is None or m.group(3) == m.group(1)):
            out += [f"{m.group(1)}{i}" for i in range(int(m.group(2)), int(m.group(4)) + 1)]
        elif tok: out.append(tok)
    return out
# only designators present in the (SMD-only) CPL go to the JLCPCB BOM; THT parts are hand-soldered
pos_path = os.path.join(FAB, "cpl_raw.csv")
smd_refs = {r["Ref"] for r in read_csv(pos_path)} if os.path.exists(pos_path) else None
rows = []; skipped = []
for r in bom:
    refs = r.get("Reference", ""); val = r.get("Value", ""); fp = r.get("Footprint", ""); lcsc = r.get("LCSC", "")
    if refs.startswith("#") or not fp: continue
    if re.match(r"(H|TP)\d", refs.split(",")[0].strip()): continue   # holes / test points: not parts
    if r.get("DNP", "") not in ("", "0", "False", "false"): continue
    designators = expand(refs)
    if smd_refs is not None:
        tht = [d for d in designators if d not in smd_refs]
        designators = [d for d in designators if d in smd_refs]
        if tht: skipped.append((", ".join(tht), val))
        if not designators: continue
    comment = val
    if re.match(r"R\d", refs.split(",")[0]): comment = f"{val} 1% {pkg(fp)}"
    elif re.match(r"C\d", refs.split(",")[0]): comment = f"{val} {'25V' if val.lower().startswith('1u') or 'nF' in val else '10V'} X7R/X5R {pkg(fp)}"
    rows.append({"Comment": comment, "Designator": ",".join(designators), "Footprint": fp.split(":")[-1], "LCSC Part #": lcsc})
with open(os.path.join(FAB, "bom_jlcpcb.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #"]); w.writeheader(); w.writerows(rows)
if os.path.exists(pos_path):
    pos = read_csv(pos_path); out = []
    for r in pos:
        out.append({"Designator": r["Ref"], "Mid X": f'{float(r["PosX"]):.3f}mm', "Mid Y": f'{float(r["PosY"]):.3f}mm', "Layer": "Top" if r["Side"].lower().startswith("t") else "Bottom", "Rotation": r["Rot"]})
    with open(os.path.join(FAB, "cpl_jlcpcb.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]); w.writeheader(); w.writerows(out)
print("hand-solder (not in JLCPCB BOM):", skipped)
print(f"BOM lines: {len(rows)} (with LCSC: {sum(1 for r in rows if r['LCSC Part #'])}); CPL: {'yes' if os.path.exists(pos_path) else 'no'}")
for r in rows: print(f"  {r['Designator'][:28]:28s} {r['Comment'][:34]:34s} {r['Footprint'][:38]:38s} {r['LCSC Part #']}")
