#!/usr/bin/env python3
"""Generate the schematic command batch for the Zinzino coaster Rev A.

Writes tools/10_schematic.json for kicad_drive.py. Connections are made with
net labels at pin ends (batch_connect), so component placement only needs to
keep symbols from overlapping.

Pin identifiers are PIN NUMBERS (unambiguous for symbols with repeated names).
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.abspath(os.path.join(HERE, ".."))
SCH = os.path.join(PRJ, "zinzino_coaster.kicad_sch")
PRO = os.path.join(PRJ, "zinzino_coaster.kicad_pro")

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"

comps = []   # (ref, symbol, value, footprint, x, y, rotation)
conn = {}    # ref -> {pin: net}
nc = []      # (ref, pin)


def add(ref, symbol, value, fp, x, y, rot=0, pins=None, ncpins=()):
    comps.append({"reference": ref, "symbol": symbol, "value": value, "footprint": fp,
                  "position": {"x": x, "y": y}, "rotation": rot})
    if pins:
        conn[ref] = {str(k): v for k, v in pins.items()}
    for p in ncpins:
        nc.append((ref, str(p)))


def R(ref, val, x, y, a, b, fp=R0402):
    add(ref, "Device:R", val, fp, x, y, 0, {1: a, 2: b})


def C(ref, val, x, y, a, b, fp=C0402):
    add(ref, "Device:C", val, fp, x, y, 0, {1: a, 2: b})


def FLAG(ref, net, x, y):
    add(ref, "power:PWR_FLAG", "PWR_FLAG", "", x, y, 0, {1: net})


# ---------------------------------------------------------------- USB-C block (top-left)
add("J2", "protoflow:USB-TYPE-C-019", "USB-C 16P HX", "protoflow:TYPE-C-SMD_HX-TYPE-C-16PIN", 40, 60, 0,
    {"A1": "GND", "A12": "GND", "1": "GND", "A4": "VBUS", "A9": "VBUS",
     "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN"},
    ncpins=("A8", "B8"))
R("R6", "5.1k", 80, 40, "CC1", "GND")
R("R7", "5.1k", 95, 40, "CC2", "GND")
add("D2", "protoflow:RLSD52A051V_C14395", "TVS 5V SOD-523", "protoflow:SOD-523F_L1.2-W0.8-LS1.7-RD", 80, 75, 0,
    {1: "VBUS", 2: "GND"})
add("U2", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 100, 75, 0,
    {1: "USB_DN", 2: "GND", 3: "USB_DP", 4: "USB_DP", 5: "VBUS", 6: "USB_DN"})
FLAG("#FLG01", "VBUS", 40, 20)
FLAG("#FLG02", "GND", 55, 20)

# ---------------------------------------------------------------- Charger BQ24074 (top-centre)
add("U3", "protoflow:BQ24074RGTR", "BQ24074", "protoflow:QFN-16_L3.0-W3.0-P0.50-TL-EP1.7", 170, 60, 0,
    {1: "TS", 2: "BAT+", 3: "BAT+", 4: "GND", 5: "EN2", 6: "GND", 7: "nPGOOD", 8: "GND",
     9: "nCHG", 10: "VSYS", 11: "VSYS", 12: "ILIM", 13: "VBUS", 14: "TMR", 16: "ISET", 17: "GND"},
    ncpins=(15,))
C("C4", "1uF", 130, 40, "VBUS", "GND", C0603)
R("R8", "10k", 130, 60, "TS", "GND")           # TS: fixed 10k = thermistor function bypassed
R("R9", "1.8k", 130, 80, "ISET", "GND")        # ICHG = 890/1.8k = 494 mA
R("R10", "1.5k", 145, 40, "ILIM", "GND")       # IIN max = 1550/1.5k = 1.03 A
R("R11", "47k", 145, 100, "TMR", "GND")        # tMAXCHG = 10*48*47 = 6.3 h
R("R12", "100k", 210, 40, "VBUS", "EN2")       # EN2=1, EN1=0 -> ILIM mode
R("R13", "100k", 210, 60, "+3V3", "nCHG")
R("R14", "100k", 210, 80, "+3V3", "nPGOOD")
C("C5", "10uF", 225, 100, "VSYS", "GND", C0805)
C("C6", "4.7uF", 145, 120, "BAT+", "GND", C0603)
FLAG("#FLG03", "VSYS", 225, 20)
FLAG("#FLG04", "BAT+", 240, 20)

# ---------------------------------------------------------------- Battery + protection (bottom-left)
add("J3", "protoflow:B2B-PH-K-S", "BATTERY JST-PH", "protoflow:CONN-TH_B2B-PH-K-S", 30, 200, 0,
    {1: "BAT+", 2: "CELL-"})
add("U4", "protoflow:BQ29700DSER", "BQ29700", "protoflow:WSON-6_L1.5-W1.5-P0.50-TL", 80, 200, 0,
    {2: "COUT", 3: "DOUT", 4: "CELL-", 5: "PROT_BAT", 6: "PROT_VM"}, ncpins=(1,))
R("R15", "330R", 55, 175, "BAT+", "PROT_BAT")
C("C7", "100nF", 55, 225, "PROT_BAT", "CELL-")
R("R16", "2.2k", 110, 225, "PROT_VM", "GND")
add("Q1", "protoflow:YJQ3622A-F1-1100HF", "YJQ3622A dual N-FET", "protoflow:DFN-8_L3.3-W3.3-P0.65-BL_PED30D12M", 130, 200, 0,
    {1: "CELL-", 2: "DOUT", 3: "GND", 4: "COUT", 5: "FET_MID", 6: "FET_MID", 7: "FET_MID", 8: "FET_MID"})
R("R19", "470k", 30, 250, "BAT+", "VBAT_SENSE")
R("R20", "470k", 50, 250, "VBAT_SENSE", "GND")
C("C8", "100nF", 70, 250, "VBAT_SENSE", "GND")

# ---------------------------------------------------------------- 3V3 buck-boost TPS63031 (bottom-centre)
add("U5", "protoflow:TPS63031DSKR", "TPS63031 3.3V", "protoflow:SON-10_L2.5-W2.5-P0.50-TL-EP", 180, 200, 0,
    {1: "+3V3", 2: "L2", 3: "GND", 4: "L1", 5: "VSYS", 6: "REG_EN", 7: "GND", 8: "VSYS", 9: "GND", 10: "+3V3", 11: "GND"})
add("L1", "protoflow:MLP2016S1R5MT0S1", "1.5uH", "protoflow:L0805", 180, 170, 0, {1: "L1", 2: "L2"})
C("C9", "10uF", 150, 230, "VSYS", "GND", C0805)
C("C10", "10uF", 215, 230, "+3V3", "GND", C0805)
C("C11", "10uF", 230, 230, "+3V3", "GND", C0805)
add("SW3", "protoflow:SSSS811101", "POWER SSSS811101", "protoflow:SW-SMD_SSSS811101", 150, 260, 0,
    {1: "VSYS", 2: "REG_EN"}, ncpins=(3, 4, 5, 6, 7))
R("R21", "100k", 180, 260, "REG_EN", "GND")
FLAG("#FLG05", "+3V3", 250, 170)

# ---------------------------------------------------------------- MCU ESP32-C3-MINI-1 (right)
add("U1", "protoflow:ESP32-C3-MINI-1-N4", "ESP32-C3-MINI-1-N4", "protoflow:WIFIM-SMD_ESP32-C3-MINI-1", 330, 110, 0,
    {1: "GND", 2: "GND", 3: "+3V3", 5: "IO2", 6: "VBAT_SENSE", 8: "MCU_EN", 11: "GND", 12: "IO0", 13: "STATUS_LED",
     14: "GND", 16: "GLASS_LED", 18: "GLASS_SW", 19: "PROV_BTN", 20: "nCHG", 21: "nPGOOD", 22: "IO8", 23: "IO9",
     26: "USB_DN", 27: "USB_DP", 30: "RXD0", 31: "TXD0",
     **{p: "GND" for p in range(36, 54)}},
    ncpins=(4, 7, 9, 10, 15, 17, 24, 25, 28, 29, 32, 33, 34, 35))
C("C1", "10uF", 290, 30, "+3V3", "GND", C0603)
C("C2", "100nF", 305, 30, "+3V3", "GND")
R("R1", "10k", 290, 50, "+3V3", "MCU_EN")
C("C3", "1uF", 290, 70, "MCU_EN", "GND")
add("SW1", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_PTS810", 270, 90, 0, {1: "MCU_EN", 2: "GND"})
R("R2", "10k", 290, 110, "+3V3", "IO9")
add("SW2", "Switch:SW_Push", "BOOT", "Button_Switch_SMD:SW_SPST_PTS810", 270, 130, 0, {1: "IO9", 2: "GND"})
R("R3", "10k", 290, 150, "+3V3", "IO8")
R("R4", "10k", 290, 170, "+3V3", "IO2")
R("R5", "470R", 385, 40, "STATUS_LED", "LED1_A")
add("D1", "protoflow:BL-HUF36D-AV-TRB", "LED red 0603", "protoflow:LED0603-RD_RED", 385, 60, 0, {2: "LED1_A", 1: "GND"})
add("J1", "protoflow:B4B-PH-K-S", "UART JST-PH", "protoflow:CONN-TH_B4B-PH-K-S", 385, 100, 0,
    {1: "GND", 2: "+3V3", 3: "TXD0", 4: "RXD0"})
add("TP1", "Connector:TestPoint", "IO0", "TestPoint:TestPoint_Pad_D1.5mm", 385, 130, 0, {1: "IO0"})
FLAG("#FLG06", "CELL-", 270, 20)

# ---------------------------------------------------------------- User I/O (bottom-right)
add("SW4", "Switch:SW_SPDT", "GLASS microswitch", "protoflow:SW_Microswitch_D2F", 290, 220, 0, {1: "GLASS_SW", 2: "GLASS_SW", 3: "GND"})
add("J4", "protoflow:B2B-PH-K-S", "GLASS SW ALT JST-PH", "protoflow:CONN-TH_B2B-PH-K-S", 290, 250, 0, {1: "GLASS_SW", 2: "GND"})
R("R22", "10k", 320, 200, "+3V3", "GLASS_SW")
C("C12", "100nF", 320, 230, "GLASS_SW", "GND")
add("SW5", "Switch:SW_Push", "PROVISION", "Button_Switch_THT:SW_Tactile_SKHH_Angled", 350, 220, 0, {1: "PROV_BTN", 2: "GND"})
R("R23", "10k", 375, 200, "+3V3", "PROV_BTN")
C("C13", "100nF", 375, 230, "PROV_BTN", "GND")
R("R24", "220R", 400, 200, "GLASS_LED", "LED2_A")
add("D3", "Device:LED", "LED red 3mm", "LED_THT:LED_D3.0mm_Horizontal_O1.27mm_Z2.0mm", 400, 230, 0, {2: "LED2_A", 1: "GND"})

# ---------------------------------------------------------------- Mounting holes
for i, x in enumerate([30, 45, 60, 75], 1):
    add(f"H{i}", "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", x, 280)

# ---------------------------------------------------------------- Emit batch
cmds = [
    {"command": "open_project", "params": {"filename": PRO}},
    {"command": "batch_add_components", "params": {"schematicPath": SCH, "components": comps}, "label": f"{len(comps)} parts"},
    {"command": "batch_connect", "params": {"schematicPath": SCH, "connections": conn, "labelType": "label"},
     "label": f"{sum(len(v) for v in conn.values())} pins"},
]
for ref, pin in nc:
    cmds.append({"command": "add_no_connect", "params": {"schematicPath": SCH, "componentRef": ref, "pinNumber": pin}, "allow_fail": True})
cmds += [
    {"command": "list_schematic_components", "params": {"schematicPath": SCH}},
    {"command": "save_project", "params": {}},
]
out = os.path.join(HERE, "10_schematic.json")
json.dump(cmds, open(out, "w"), indent=1)
nets = sorted({n for m in conn.values() for n in m.values()})
print(f"{len(comps)} components, {len(conn)} connected refs, {len(nc)} no-connects, {len(nets)} nets -> {out}")
print("nets:", ", ".join(nets))
