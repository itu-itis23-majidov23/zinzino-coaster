#!/usr/bin/env python3
"""Populate zinzino_coaster.kicad_pcb from the schematic using pcbnew directly.
Works with KiCad 9: makes a KiCad-9-loadable copy of the (KiCad-10-format) schematic, exports the netlist
with kicad-cli, then loads footprints, assigns nets, draws the outline and places parts.
Board coords: x = shell_X - 2.25, y = 76.25 - shell_Z (y down; USB/back wall at top, button/LED wall at right)."""
import os, subprocess, sys, tempfile, xml.etree.ElementTree as ET
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.abspath(os.path.join(HERE, ".."))
SCH = os.path.join(PRJ, "zinzino_coaster.kicad_sch"); PCB = os.path.join(PRJ, "zinzino_coaster.kicad_pcb")
KICAD_FP = "/usr/share/kicad/footprints"
PLACE = {  # ref: (x, y, rot)
 "J2": (48.0, 4.5, 180), "SW3": (60.5, 2.4, 180), "SW5": (70.5, 14.75, 270), "D3": (69.4, 28.5, 90), "U1": (11.5, 38.65, 90),
 "U2": (40, 11, 0), "C4": (52.75, 12.4, 90), "D2": (45, 12.8, 0), "R6": (48.5, 9.8, 0), "R7": (48.5, 12.8, 0),
 "U3": (52, 16, 0), "R8": (46, 14, 0), "R9": (46, 16.5, 0), "R10": (46, 19, 0), "R11": (58, 14, 0), "R12": (58, 16.5, 0), "R13": (58, 19, 0), "R14": (58, 21.5, 180), "C5": (55.6, 16, 90), "C6": (48.4, 16, 90),
 "U4": (61, 9, 0), "R15": (63.3, 9.0, 180), "C7": (63.3, 11.2, 0), "R16": (64, 17.5, 0), "Q1": (61, 14, 0),
 "J3": (58, 32, 0), "U5": (47, 27, 0), "L1": (43, 27, 0), "C9": (46, 30.5, 0), "C10": (47, 23.7, 0), "C11": (50.6, 26, 90), "R21": (55, 8.5, 0),
 "R19": (52, 35, 0), "R20": (55, 35, 0), "C8": (58, 36, 0),
 "C1": (11.6, 47.3, 90), "C2": (9.1, 47.0, 90), "R1": (20, 30, 0), "C3": (20, 27.5, 0), "SW1": (26, 30, 0), "SW2": (26, 24, 0), "R2": (20, 25, 0), "R3": (20, 22.5, 0), "R4": (20, 20, 0),
 "R5": (14, 28, 0), "D1": (14, 25, 0), "J1": (24, 14, 0), "TP1": (14, 20, 0),
 "SW4": (37, 33, 0), "J4": (34, 26, 0), "R22": (46, 34, 0), "C12": (48.5, 34, 0), "R23": (63.5, 29, 0), "C13": (63.5, 31.5, 0), "R24": (65, 27, 0),
 "H1": (12, 13.5, 0), "H2": (63, 24, 0), "H3": (12, 62, 0), "H4": (68, 62, 0)}
W, CUT = 74.0, 9.0
OUTLINE = [(9,0),(34.5,0),(34.5,2.5),(39.5,2.5),(39.5,0),(65,0),(65,9),(74,9),(74,34.5),(71.5,34.5),(71.5,39.5),(74,39.5),(74,65),(65,65),(65,74),(39.5,74),(39.5,71.5),(34.5,71.5),(34.5,74),(9,74),(9,65),(0,65),(0,58.75),(2.5,58.75),(2.5,53.75),(0,53.75),(0,9),(9,9)]

def netlist_xml():
    tmp = tempfile.mkdtemp(prefix="sch9_")
    subprocess.run([os.path.join(HERE, "sch_for_kicad9.sh"), SCH, tmp], check=True)
    out = os.path.join(tmp, "net.xml")
    r = subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, os.path.join(tmp, os.path.basename(SCH))], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        sys.exit("netlist export failed: " + r.stdout + r.stderr)
    return ET.parse(out).getroot()

def mm(v): return pcbnew.FromMM(float(v))

root = netlist_xml()
comps = [(c.get("ref"), c.findtext("value", ""), c.findtext("footprint", ""), (c.findtext("tstamps", "") or "").split()[0:1]) for c in root.findall("./components/comp")]
nets = [(n.get("name").lstrip("/"), [(nd.get("ref"), nd.get("pin")) for nd in n.findall("node")]) for n in root.findall("./nets/net")]
PADMAP = {"J2": {"A1": ["B12A1"], "A12": ["A12B1"], "A4": ["B9A4"], "A9": ["A9B4"], "1": ["17", "18", "19", "20"]}}
print(f"netlist: {len(comps)} components, {len(nets)} nets")

board = pcbnew.LoadBoard(PCB)
for fp in list(board.GetFootprints()): board.Remove(fp)
for z in list(board.Zones()): board.Remove(z)
for t in list(board.GetTracks()): board.Remove(t)   # tracks + vias: always start unrouted
for t in list(board.GetDrawings()):
    if isinstance(t, pcbnew.PCB_TEXT) and t.GetLayer() == pcbnew.F_SilkS: board.Remove(t)
for d in list(board.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts: board.Remove(d)
# footprints
missing = []
for ref, value, fpid, ts in comps:
    if ref.startswith("#") or ":" not in fpid: continue
    lib, name = fpid.split(":", 1)
    path = os.path.join(PRJ, "lib", "protoflow.pretty") if lib == "protoflow" else os.path.join(KICAD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None: missing.append((ref, fpid)); continue
    fp.SetReference(ref); fp.SetValue(value)
    if ts: fp.SetPath(pcbnew.KIID_PATH("/" + ts[0]))
    x, y, rot = PLACE.get(ref, (80 + 5 * (len(missing) % 5), 80, 0))
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    # reference designators on F.Fab (small), values hidden: keeps silkscreen clean
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6))); fp.Reference().SetTextThickness(mm(0.1))
    fp.Value().SetVisible(False)
    board.Add(fp)
print("footprints added:", len(list(board.GetFootprints())), "missing:", missing)
# nets
byref = {fp.GetReference(): fp for fp in board.GetFootprints()}
unassigned = []
for name, nodes in nets:
    net = board.FindNet(name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(board, name); board.Add(net)
    for ref, pin in nodes:
        fp = byref.get(ref)
        if not fp: continue
        hit = False
        targets = PADMAP.get(ref, {}).get(pin, [pin])
        for pad in fp.Pads():
            if pad.GetNumber() in targets: pad.SetNet(net); hit = True
        if not hit: unassigned.append((ref, pin, name))
print("nets:", board.GetNetCount() - 1, "unassigned pads:", unassigned[:10], len(unassigned))
# outline
pts = OUTLINE + [OUTLINE[0]]
for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); s.SetWidth(mm(0.1)); board.Add(s)
# design rules (JLCPCB 2-layer friendly)
ds = board.GetDesignSettings()
try:
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.15)); nc.SetTrackWidth(mm(0.25)); nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))
except Exception as e: print("netclass set failed:", e)
try:
    ds.m_TrackMinWidth = mm(0.15); ds.m_ViasMinSize = mm(0.5); ds.m_MinThroughDrill = mm(0.3); ds.m_MinClearance = mm(0.127); ds.m_CopperEdgeClearance = mm(0.25); ds.m_HoleClearance = mm(0.15)
except Exception as e: print("min rules failed:", e)
# antenna keep-out: no copper/tracks/vias under the module antenna (x 0..7.5, y 30.5..47)
ra = pcbnew.ZONE(board); ra.SetIsRuleArea(True)
for m in ("SetDoNotAllowZoneFills", "SetDoNotAllowCopperPour"):
    if hasattr(ra, m): getattr(ra, m)(True)
ra.SetDoNotAllowTracks(True); ra.SetDoNotAllowVias(True)
ra.SetLayerSet(pcbnew.LSET.AllCuMask(2)); ra.SetZoneName("ANT_KEEPOUT")
ol = ra.Outline(); ol.NewOutline()
for x, y in [(0, 30), (5.9, 30), (5.9, 47.5), (0, 47.5)]: ol.Append(mm(x), mm(y))
board.Add(ra)
# silkscreen labels
def silk(text, x, y, size=1.0, rot=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.15)); t.SetTextAngleDegrees(rot); board.Add(t)
silk("BAT  + -", 58, 29.2, 0.9); silk("GLASS SW", 34, 23.5, 0.9); silk("UART G 3V TX RX", 24, 10.2, 0.8)
silk("BOOT", 26, 21.5, 0.8); silk("RST", 26, 34, 0.8); silk("ON>", 57.5, 6.5, 0.8); silk("PROV", 67, 11.2, 0.8); silk("LED", 66.5, 30.5, 0.8)
silk("ANTENNA - KEEP CLEAR", 3, 48.5, 0.8)
# title text
t = pcbnew.PCB_TEXT(board); t.SetText("ZINZINO COASTER Rev A"); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(mm(37), mm(69))); t.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5))); t.SetTextThickness(mm(0.25)); board.Add(t)
pcbnew.SaveBoard(PCB, board)
print("saved", PCB)
