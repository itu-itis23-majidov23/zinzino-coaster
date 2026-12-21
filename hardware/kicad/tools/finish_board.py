#!/usr/bin/env python3
"""After routing: add GND copper pours on both layers (respecting the antenna keep-out rule area) and fill them."""
import os, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ = os.path.abspath(os.path.join(HERE, ".."))
PCB = os.path.join(PRJ, "zinzino_coaster.kicad_pcb")
mm = lambda v: pcbnew.FromMM(float(v))
board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet("GND")
assert gnd is not None, "GND net missing"
for z in list(board.Zones()):
    if not z.GetIsRuleArea() and z.GetZoneName().startswith("GND_POUR"): board.Remove(z)
# pour outline: follow the board bounding box; the zone clips itself to Edge.Cuts
bb = board.GetBoardEdgesBoundingBox()
for layer, name in ((pcbnew.F_Cu, "GND_POUR_F"), (pcbnew.B_Cu, "GND_POUR_B")):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(gnd); z.SetZoneName(name)
    z.SetLocalClearance(mm(0.25)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())]:
        ol.Append(x, y)
    board.Add(z)
board.GetDesignSettings().m_MinResolvedSpokes = 1
filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("pours added and filled; zones:", [(z.GetZoneName(), z.GetIsRuleArea()) for z in board.Zones()])
