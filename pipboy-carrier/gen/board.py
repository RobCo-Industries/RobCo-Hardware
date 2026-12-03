"""Placement and 3D preview of the Pip-Boy Carrier Board (MYIR MYC-Y6ULX-V2).

Run with KiCad's bundled Python, which can import `pcbnew`:
    $KICAD_PY pipboy-carrier/gen/board.py <netlist> [output folder]

Places all components from the schematic netlist on a narrow 120 x 52 mm
forearm carrier PCB. The width stays at 52 mm with the MYC-Y6ULX-V2 SOM,
the vertical 40-pin display FPC, the 18-pin holotape FFC, the MAX98357A I2S
speaker amp, the Si4735 digital I2S FM/AM/SW tuner with u.FL antenna, and the
PWM wrist flashlight LED driver on board.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

import netlist  # noqa: E402
import pcb  # noqa: E402
import pcbnew  # type: ignore  # noqa: E402
from pcb import Place  # noqa: E402

PROJECT = "pipboy-carrier"

# Narrow forearm carrier: 120 mm along forearm x 52 mm across wrist.
X0, Y0, W, H = 50.0, 50.0, 120.0, 52.0

# Fallback 3D models in lib/RobCo.3dshapes/ for stock footprints lacking a .step in KiCad 10.
LOCAL_3D_MODELS = {
    "J1": "${KIPRJMOD}/../../lib/RobCo.3dshapes/USB_C_16P.wrl",
    "U2": "${KIPRJMOD}/../../lib/RobCo.3dshapes/QFN_3x3.wrl",
    "U5": "${KIPRJMOD}/../../lib/RobCo.3dshapes/QFN_3x3.wrl",
    "U7": "${KIPRJMOD}/../../lib/RobCo.3dshapes/QFN_3x3.wrl",
    "BT1": "${KIPRJMOD}/../../lib/RobCo.3dshapes/CR1220_Holder.wrl",
}


def P(dx: float, dy: float, rot: float = 0.0, side: str = "top") -> Place:
    return Place(X0 + dx, Y0 + dy, rot=rot, side=side)


def build_placement() -> dict[str, Place]:
    pl: dict[str, Place] = {}

    # ---- Mounting holes (4 corners, M2.5 grounded) ----
    pl["H1"] = P(3.8, 3.8)
    pl["H2"] = P(W - 3.8, 3.8)
    pl["H3"] = P(3.8, H - 3.8)
    pl["H4"] = P(W - 3.8, H - 3.8)

    # ---- MYIR MYC-Y6ULX-V2 SOM (39 mm along forearm x 37 mm across wrist, rot=270) ----
    pl["U1"] = P(44.0, 26.0, rot=270)
    pl["C21"] = P(28.0, 14.0, rot=0, side="bottom")
    pl["C22"] = P(28.0, 17.5, rot=0, side="bottom")
    pl["C23"] = P(28.0, 21.0, rot=0, side="bottom")
    pl["C24"] = P(28.0, 24.5, rot=0, side="bottom")
    pl["BT1"] = P(43.0, 14.5, rot=0, side="bottom")

    # ---- Left zone (x = 3..23): USB-C, 1S LiPo charger, SNVS 3.0 V, gated +3V3 ----
    pl["J1"] = P(3.6, 25.0, rot=270)
    pl["F1"] = P(10.0, 20.5, rot=0)
    pl["D1"] = P(16.5, 20.5, rot=0)
    pl["C1"] = P(21.5, 20.5, rot=90)
    pl["U9"] = P(11.0, 26.0, rot=0)
    pl["R1"] = P(16.0, 26.0, rot=90)
    pl["R2"] = P(18.8, 26.0, rot=90)

    # BQ24075RGT 1S LiPo charger & power-path (upper left)
    pl["U2"] = P(14.5, 11.5, rot=0)
    pl["C2"] = P(9.0, 8.5, rot=90)
    pl["C3"] = P(20.0, 8.5, rot=90)
    pl["C4"] = P(20.0, 12.0, rot=90)
    pl["C5"] = P(20.0, 15.5, rot=90)
    pl["R3"] = P(9.0, 12.5, rot=90)
    pl["R4"] = P(9.0, 16.0, rot=90)
    pl["R5"] = P(13.0, 16.5, rot=0)
    pl["R6"] = P(16.8, 16.5, rot=0)
    pl["R7"] = P(13.0, 6.2, rot=0)
    pl["R8"] = P(16.8, 6.2, rot=0)

    # J3 3-pin JST-PH 1S LiPo battery + NTC (left-lower edge)
    pl["J3"] = P(5.2, 36.5, rot=270)

    # SNVS always-on 3.3 V LDO (MCP1700T-3302E/TT) + BAT54C D3 -> VDD_BAT (~3.1 V)
    pl["U3"] = P(14.5, 31.5, rot=0)
    pl["D3"] = P(20.0, 31.5, rot=0)
    pl["C6"] = P(13.5, 36.0, rot=0)
    pl["C7"] = P(17.5, 36.0, rot=0)
    pl["C8"] = P(21.5, 36.0, rot=90)
    pl["C9"] = P(21.5, 26.0, rot=90)

    # TPS63001 gated +3V3 buck-boost (bottom left)
    pl["U5"] = P(15.5, 43.0, rot=0)
    pl["L1"] = P(10.0, 44.0, rot=90)
    pl["C10"] = P(10.0, 48.5, rot=0)
    pl["C11"] = P(21.0, 42.5, rot=90)
    pl["C12"] = P(21.8, 46.8, rot=90)
    pl["R10"] = P(14.5, 48.5, rot=0)
    pl["R11"] = P(18.3, 48.5, rot=0)

    # Gated VBAT ADC divider (Q6/Q7 + R12..R16 + C14) on bottom side under left power zone
    pl["Q6"] = P(12.5, 30.0, rot=0, side="bottom")
    pl["Q7"] = P(18.5, 30.0, rot=0, side="bottom")
    pl["R12"] = P(11.5, 35.5, rot=0, side="bottom")
    pl["R13"] = P(16.0, 35.5, rot=0, side="bottom")
    pl["R14"] = P(20.5, 35.5, rot=0, side="bottom")
    pl["R15"] = P(11.5, 39.0, rot=0, side="bottom")
    pl["R16"] = P(16.0, 39.0, rot=0, side="bottom")
    pl["C14"] = P(20.5, 39.0, rot=0, side="bottom")

    # ---- Center-right: 40-pin flat-ribbon display FPC (vertical beside SOM) + backlight boost ----
    for idx, ref in enumerate(("RN1", "RN2", "RN3", "RN4", "RN5")):
        pl[ref] = P(67.2, 16.0 + idx * 5.0, rot=90)
    pl["J2"] = P(74.2, 26.0, rot=90)
    pl["C25"] = P(67.5, 11.0, rot=0)
    pl["C26"] = P(67.5, 8.2, rot=0)
    pl["R26"] = P(67.5, 40.5, rot=0)

    # TPS61165DBV PWM constant-current LED boost driver directly above J2
    pl["U6"] = P(72.0, 6.0, rot=0)
    pl["L2"] = P(78.0, 5.2, rot=0)
    pl["D4"] = P(84.5, 5.5, rot=0)
    pl["C27"] = P(89.5, 5.5, rot=90)
    pl["C28"] = P(72.0, 10.5, rot=0)
    pl["C29"] = P(76.0, 10.5, rot=0)
    pl["R27"] = P(80.0, 10.5, rot=0)
    pl["R28"] = P(84.0, 10.5, rot=0)

    # ---- Boot DIP SW1 & Reset button SW2 below J2 ----
    pl["SW1"] = P(72.5, 44.5, rot=0)
    pl["R20"] = P(70.5, 49.0, rot=0)
    pl["R21"] = P(75.0, 49.0, rot=0)
    pl["SW2"] = P(82.0, 43.2, rot=0)
    pl["C20"] = P(82.5, 49.0, rot=0)
    pl["TP11"] = P(78.0, 49.0)

    # ---- Right-upper: Holotape Deck 18-pin FFC J7 + TXS0108E + Soft-start SD_3V3 switch ----
    pl["J7"] = P(115.2, 16.5, rot=90)
    pl["U4"] = P(85.5, 18.5, rot=0)
    pl["C50"] = P(82.5, 13.0, rot=0)
    pl["C51"] = P(88.5, 13.0, rot=0)
    pl["R54"] = P(92.0, 16.5, rot=90)
    pl["R63"] = P(82.0, 24.5, rot=0)
    pl["U10"] = P(97.5, 22.0, rot=90)
    pl["R58"] = P(97.5, 13.0, rot=90)
    pl["R59"] = P(94.5, 13.0, rot=90)
    pl["Q4"] = P(92.0, 23.0, rot=0)
    pl["Q5"] = P(86.5, 26.5, rot=0)
    pl["C57"] = P(94.5, 17.5, rot=90)
    pl["C53"] = P(97.5, 17.5, rot=90)
    for i, ref in enumerate(("R64", "R65", "R66", "R67", "R68", "R69", "C54")):
        pl[ref] = P(78.0 + i * 3.8, 16.5, rot=90, side="bottom")

    # ---- RF FM/AM/SW/RDS radio corner (Si4735-D60-GU + Y1 32.768 kHz + u.FL J14) ----
    pl["U8"] = P(105.0, 16.5, rot=0)
    pl["J14"] = P(106.5, 5.2, rot=0)
    pl["D6"] = P(103.0, 9.2, rot=0)
    pl["L3"] = P(106.5, 9.2, rot=0)
    pl["C62"] = P(110.0, 9.2, rot=0)
    pl["Y1"] = P(105.0, 24.2, rot=0)
    # FM tuner decoupling & I2S/control passives on bottom side directly under U8/Y1
    for i, ref in enumerate(("C60", "C61", "C63", "C64")):
        pl[ref] = P(101.5 + i * 3.5, 11.0, rot=90, side="bottom")
    for i, ref in enumerate(("R105", "R106", "R107", "R108", "R109")):
        pl[ref] = P(100.0 + i * 3.5, 22.0, rot=90, side="bottom")

    # ---- Right-middle: MAX98357A I2S Class-D Audio + Speaker JST-PH J6 ----
    pl["U7"] = P(86.5, 33.0, rot=0)
    pl["C30"] = P(82.0, 31.5, rot=90)
    pl["C31"] = P(82.0, 35.0, rot=90)
    pl["FB1"] = P(93.0, 31.5, rot=0)
    pl["FB2"] = P(93.0, 34.5, rot=0)
    pl["C33"] = P(97.0, 30.8, rot=90)
    pl["C34"] = P(97.0, 35.2, rot=90)
    pl["J6"] = P(113.5, 29.5, rot=90)
    for i, ref in enumerate(("R30", "R31", "R32", "R33", "R34", "R35")):
        pl[ref] = P(78.0 + i * 3.8, 25.0, rot=90, side="bottom")

    # ---- Right-lower: External Wrist Flashlight PWM Driver (Q8 + R113 + JST-PH J15) ----
    pl["J15"] = P(113.5, 39.0, rot=90)
    pl["Q8"] = P(104.5, 35.5, rot=0)
    pl["R113"] = P(104.5, 40.5, rot=0)
    pl["R110"] = P(103.0, 35.0, rot=90, side="bottom")
    pl["R111"] = P(106.8, 35.0, rot=90, side="bottom")

    # ---- Control & Debug Headers along top margin and bottom margin ----
    pl["J4"] = P(27.0, 3.2, rot=90)
    pl["R72"] = P(43.5, 3.2, rot=0)
    pl["R73"] = P(47.5, 3.2, rot=0)
    pl["J13"] = P(51.5, 3.2, rot=90)
    pl["R70"] = P(63.8, 3.2, rot=0)
    pl["R71"] = P(67.5, 3.2, rot=0)
    pl["J12"] = P(95.0, 4.0, rot=90)

    pl["J5"] = P(26.5, 48.8, rot=90)
    pl["J11"] = P(45.0, 48.8, rot=90)
    pl["J8"] = P(90.0, 48.4, rot=90)
    pl["J9"] = P(101.0, 48.4, rot=90)
    pl["J10"] = P(93.5, 42.5, rot=90)

    # BAT54C D5 and the RC filters of the 7 controls on the bottom side, under U1
    pl["D5"] = P(72.0, 29.0, rot=0, side="bottom")
    ctrl_bot = [
        "R40", "R80", "C40", "R41", "R81", "C41", "R48", "R82", "C48", "R42",
        "R83", "C42", "R43", "R84", "C43", "R44", "R85", "C44", "R45", "R86",
        "C45", "R46", "R87", "C46", "R47", "R88", "C47", "R90", "R95", "R91",
        "R96", "R92", "R97", "R93", "R98", "R94", "R99", "R100", "R101", "R49",
    ]
    for i, ref in enumerate(ctrl_bot):
        row, col = divmod(i, 10)
        pl[ref] = P(33.5 + col * 3.8, 25.0 + row * 4.5, rot=90, side="bottom")

    # ---- Test points TP1..TP10 on bottom side along left edge / top-left ----
    tps = ["TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7", "TP8", "TP9", "TP10"]
    for i, ref in enumerate(tps):
        if i < 5:
            pl[ref] = P(11.0 + i * 3.5, 14.0, side="bottom")
        else:
            pl[ref] = P(11.0 + (i - 5) * 3.5, 20.0, side="bottom")

    return pl


def add_silk_label(board, text: str, x: float, y: float, size: float = 1.1,
                   layer: int = pcbnew.F_SilkS) -> None:
    label = pcbnew.PCB_TEXT(board)
    label.SetText(text)
    label.SetLayer(layer)
    label.SetPosition(pcb.pt((X0 + x, Y0 + y)))
    label.SetTextSize(pcbnew.VECTOR2I(pcb.mm(size), pcb.mm(size)))
    label.SetTextThickness(pcb.mm(0.20))
    board.Add(label)


def attach_local_models(fps: dict[str, object]) -> None:
    """Replace missing stock 3D model paths with local RobCo VRML models so renders are complete."""
    for ref, model_path in LOCAL_3D_MODELS.items():
        fp = fps[ref]
        models = fp.Models()
        models.clear()
        model = pcbnew.FP_3DMODEL()
        model.m_Filename = model_path
        models.append(model)


def build(net_path: str):
    nl = netlist.load(net_path)
    board = pcb.new_board()
    placement = build_placement()
    fps = pcb.add_parts(board, nl, placement, f"{PROJECT}.kicad_sch")
    attach_local_models(fps)
    for ref, offset_y in (("H1", 4.2), ("H2", 4.2), ("H3", -4.2), ("H4", -4.2)):
        fp = fps[ref]
        pos = fp.GetPosition()
        fp.Reference().SetPosition(pcbnew.VECTOR2I(pos.x, pos.y + pcb.mm(offset_y)))
    pcb.rect_outline(board, X0, Y0, W, H)

    # Crisp silkscreen labels for the narrow forearm carrier
    add_silk_label(board, "ROBCO PIP-BOY v0.2", 16.0, 2.2, size=1.0)
    add_silk_label(board, "UART1", 34.0, 5.8, size=0.85)
    add_silk_label(board, "I2C1", 57.0, 5.8, size=0.85)
    add_silk_label(board, "FPC 40P", 74.2, 39.2, size=0.8)
    add_silk_label(board, "FM ANT", 106.5, 1.8, size=0.8)
    add_silk_label(board, "HOLO FFC", 114.5, 24.5, size=0.75)
    add_silk_label(board, "SPK 8R", 105.0, 29.5, size=0.8)
    add_silk_label(board, "FLASH", 105.0, 44.0, size=0.8)
    add_silk_label(board, "USB-C", 9.0, 30.8, size=0.85)
    add_silk_label(board, "LIST", 32.0, 46.2, size=0.85)
    add_silk_label(board, "MODE", 51.5, 46.2, size=0.85)

    return board


def main() -> None:
    net_path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "kicad")
    board = build(net_path)
    pcb.save(board, os.path.join(out, f"{PROJECT}.kicad_pcb"), PROJECT)


if __name__ == "__main__":
    main()
