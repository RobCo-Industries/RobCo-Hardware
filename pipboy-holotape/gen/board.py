"""Placement and 3D preview of the Pip-Boy holotape deck daughterboard, 50 x 44 mm.

Run with KiCad's bundled Python, which can import `pcbnew`:
    $KICAD_PY pipboy-holotape/gen/board.py <netlist> [output folder]

The 50 x 44 mm board sits behind the deck door and carries:
  - J1: 18-pin 0.5 mm FFC socket on the left edge (-X), to pipboy-carrier J7
  - J2: 12-pin 2.00 mm vertical SMD pogo-pin header, mates with pipboy-cartridge
  - SW1: door-closed detect switch, the last contact to close
  - U1, U2: SD bus ESD clamps, with C1, C2 decoupling and R1-R5 pull-ups on the bottom
  - U3: TI DRV8837 H-bridge reel motor driver, with J3, a 2-pin JST-PH motor plug
  - D1, R6: read-head LED next to the holotape's shutter window
  - H1-H4: 4x M2.5 corner mounting holes for the deck door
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

PROJECT = "pipboy-holotape"

# Deck board outline: 50 mm wide x 44 mm tall.
X0, Y0, W, H = 80.0, 80.0, 50.0, 44.0

LOCAL_3D_MODELS = {
    "U3": "${KIPRJMOD}/../../lib/RobCo.3dshapes/WSON_2x2.wrl",
}


def P(dx: float, dy: float, rot: float = 0.0, side: str = "top") -> Place:
    return Place(X0 + dx, Y0 + dy, rot=rot, side=side)


def build_placement() -> dict[str, Place]:
    return {
        # 4 corner M2.5 mounting holes that bolt the board to the deck door
        "H1": P(3.8, 3.8),
        "H2": P(W - 3.8, 3.8),
        "H3": P(3.8, H - 3.8),
        "H4": P(W - 3.8, H - 3.8),
        # 18-pin 0.5 mm FFC socket opening out the LEFT edge (-X, rot=270)
        "J1": P(5.2, 22.0, rot=270),
        # 12-pin 2.00 mm vertical SMD pogo-pin header in the middle of the cartridge bay
        "J2": P(32.0, 22.0, rot=0),
        # Door-closed detect switch below the pogo header
        "SW1": P(32.0, 31.5, rot=0),
        # SD bus ESD arrays and SD_3V3 decoupling between J1 and J2
        "U1": P(14.2, 16.5, rot=90),
        "U2": P(14.2, 26.5, rot=90),
        "C1": P(21.5, 14.5, rot=0),
        "C2": P(21.5, 29.5, rot=0),
        # Read-head LED and its 330 Ohm resistor above the pogo header
        "D1": P(30.0, 11.5, rot=0),
        "R6": P(35.0, 11.5, rot=0),
        # Reel motor corner, bottom left: DRV8837 H-bridge and JST-PH motor header
        "J3": P(14.0, 39.2, rot=180),
        "U3": P(12.5, 32.5, rot=0),
        "C3": P(19.0, 39.2, rot=90),
        # Bottom-side passives: R1-R5 47 kOhm SD pull-ups, motor C4, C5, R7
        "R1": P(26.0, 26.5, rot=90, side="bottom"),
        "R2": P(29.0, 26.5, rot=90, side="bottom"),
        "R3": P(32.0, 26.5, rot=90, side="bottom"),
        "R4": P(35.0, 26.5, rot=90, side="bottom"),
        "R5": P(38.0, 26.5, rot=90, side="bottom"),
        "C4": P(12.5, 30.5, rot=0, side="bottom"),
        "C5": P(12.5, 34.5, rot=0, side="bottom"),
        "R7": P(16.8, 32.5, rot=90, side="bottom"),
    }


def add_silk_label(board, text: str, x: float, y: float, size: float = 1.0,
                   layer: int = pcbnew.F_SilkS) -> None:
    label = pcbnew.PCB_TEXT(board)
    label.SetText(text)
    label.SetLayer(layer)
    label.SetPosition(pcb.pt((X0 + x, Y0 + y)))
    label.SetTextSize(pcbnew.VECTOR2I(pcb.mm(size), pcb.mm(size)))
    label.SetTextThickness(pcb.mm(0.20))
    board.Add(label)


def build(net_path: str):
    nl = netlist.load(net_path)
    board = pcb.new_board()
    fps = pcb.add_parts(board, nl, build_placement(), f"{PROJECT}.kicad_sch")
    for ref, model_path in LOCAL_3D_MODELS.items():
        models = fps[ref].Models()
        models.clear()
        model = pcbnew.FP_3DMODEL()
        model.m_Filename = model_path
        models.append(model)
    for ref, offset_y in (("H1", 4.2), ("H2", 4.2), ("H3", -4.2), ("H4", -4.2)):
        fp = fps[ref]
        pos = fp.GetPosition()
        fp.Reference().SetPosition(pcbnew.VECTOR2I(pos.x, pos.y + pcb.mm(offset_y)))
    j3_ref = fps["J3"].Reference()
    j3_ref.SetPosition(pcb.pt((X0 + 13.0, Y0 + 35.4)))
    j3_ref.SetTextAngleDegrees(0.0)
    c3_ref = fps["C3"].Reference()
    c3_ref.SetPosition(pcb.pt((X0 + 21.1, Y0 + 39.2)))
    c3_ref.SetTextAngleDegrees(0.0)
    pcb.rect_outline(board, X0, Y0, W, H)

    add_silk_label(board, "ROBCO HOLOTAPE DECK v0.3", 25.0, 2.8, size=0.95)
    add_silk_label(board, "FFC 18P", 5.2, 11.8, size=0.75)
    add_silk_label(board, "POGO 12P  (1 -> 12)", 32.0, 16.5, size=0.75)
    add_silk_label(board, "OPT LED", 32.5, 8.2, size=0.75)
    add_silk_label(board, "DOOR SW", 32.0, 35.8, size=0.75)
    add_silk_label(board, "MOTOR", 13.0, 42.5, size=0.75)
    return board


def main() -> None:
    net_path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "kicad")
    board = build(net_path)
    pcb.save(board, os.path.join(out, f"{PROJECT}.kicad_pcb"), PROJECT)


if __name__ == "__main__":
    main()
