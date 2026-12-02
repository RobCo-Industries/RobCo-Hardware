"""Placement and 3D preview of the Pip-Boy holotape cartridge board, 44 x 35.5 mm T-shaped.

Run with KiCad's bundled Python, which can import `pcbnew`:
    $KICAD_PY pipboy-cartridge/gen/board.py <netlist> [output folder]

The passive T-shaped ENIG gold board matches the Holotape Mk 1 shell
(65 x 45.7 x 9.5 mm). Its 44 x 21 mm upper body drops inside the hollow
02_lead_shielding cavity, clearing both reels, and its 16 x 14.5 mm lower
tongue drops between the reels to meet the bottom sliding optical door:
  - J1, bottom, rot=0: 12-pin 2.00 mm ENIG gold target pads centered on the upper body.
    Pin 1 is at -X and pin 12 at +X in top view, so face down on pipboy-holotape J2
    pins 1 to 12 mate 1-to-1.
  - J2, top, rot=180: Hirose DM3AT push-push microSD socket, opening at the top edge (-Y)
    aligned with the open top slot of 04_top_shell
  - SW1, top, rot=0: Alps SPVT110101 horizontal 2-way lever detector switch on the
    bottom edge of the tongue, tripped by the springless full-travel bottom slider
  - C1, top: 100 nF VDD decoupling beside J2 pin 4
  - H1, H2: 2x M2.0 grounded mounting and alignment holes in the upper wings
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

PROJECT = "pipboy-cartridge"

# Holotape Mk 1 T-shaped outline:
# Upper body: 44.0 mm wide x 21.0 mm tall (Holotape STL X=16..60, Z=-2..-23)
# Lower tongue: 16.0 mm wide x 14.5 mm tall (Holotape STL X=26..42, Z=-23..-37.5)
X0, Y0 = 88.0, 86.0
W, H_TOP, H = 44.0, 21.0, 35.5
TONGUE_X0, TONGUE_X1 = 10.0, 26.0
CHAMFER = 1.5

OUTLINE = [
    (0.0, 0.0),
    (W, 0.0),
    (W, H_TOP),
    (TONGUE_X1 + CHAMFER, H_TOP),
    (TONGUE_X1, H_TOP + CHAMFER),
    (TONGUE_X1, H),
    (TONGUE_X0, H),
    (TONGUE_X0, H_TOP + CHAMFER),
    (TONGUE_X0 - CHAMFER, H_TOP),
    (0.0, H_TOP),
]


def P(dx: float, dy: float, rot: float = 0.0, side: str = "top") -> Place:
    return Place(X0 + dx, Y0 + dy, rot=rot, side=side)


def build_placement() -> dict[str, Place]:
    return {
        # 2x M2.0 alignment and mounting holes in the left and right upper wings
        "H1": P(4.5, 10.5),
        "H2": P(39.5, 10.5),
        # Push-push microSD socket opening flush at the top edge (-Y, rot=180)
        "J2": P(22.0, 8.0, rot=180),
        # 100 nF VDD decoupling beside J2 back pins
        "C1": P(12.5, 15.5, rot=0),
        # Horizontal 2-way lever detector switch on the bottom edge of the tongue.
        # Lever reaches 1.45 mm past Y=H into the bottom optical slider's upright tab path.
        "SW1": P(18.0, H - 2.1, rot=0),
        # Bottom-face 12-pin ENIG gold target pads. rot=0 on the bottom puts pin 1 at -X
        # and pin 12 at +X in top view, so they mate 1:1 with pipboy-holotape J2.
        "J1": P(22.0, 11.0, rot=0, side="bottom"),
    }


def add_silk_label(board, text: str, x: float, y: float, size: float = 0.9,
                   layer: int = pcbnew.F_SilkS, mirrored: bool = False) -> None:
    label = pcbnew.PCB_TEXT(board)
    label.SetText(text)
    label.SetLayer(layer)
    label.SetPosition(pcb.pt((X0 + x, Y0 + y)))
    label.SetTextSize(pcbnew.VECTOR2I(pcb.mm(size), pcb.mm(size)))
    label.SetTextThickness(pcb.mm(0.18))
    label.SetMirrored(mirrored)
    board.Add(label)


def build(net_path: str):
    nl = netlist.load(net_path)
    board = pcb.new_board()
    fps = pcb.add_parts(board, nl, build_placement(), f"{PROJECT}.kicad_sch")

    for ref, offset_y in (("H1", 3.6), ("H2", -3.6)):
        fp = fps[ref]
        pos = fp.GetPosition()
        fp.Reference().SetPosition(pcbnew.VECTOR2I(pos.x, pos.y + pcb.mm(offset_y)))

    sw_ref = fps["SW1"].Reference()
    sw_ref.SetPosition(pcb.pt((X0 + 18.0, Y0 + 28.5)))
    sw_ref.SetTextAngleDegrees(0.0)

    c1_ref = fps["C1"].Reference()
    c1_ref.SetPosition(pcb.pt((X0 + 12.5, Y0 + 13.4)))
    c1_ref.SetTextAngleDegrees(0.0)

    j2_ref = fps["J2"].Reference()
    j2_ref.SetPosition(pcb.pt((X0 + 32.2, Y0 + 6.0)))
    j2_ref.SetTextAngleDegrees(0.0)

    j1_ref = fps["J1"].Reference()
    j1_ref.SetPosition(pcb.pt((X0 + 22.0, Y0 + 7.2)))
    j1_ref.SetTextAngleDegrees(0.0)

    pcb.outline(board, [(X0 + dx, Y0 + dy) for dx, dy in OUTLINE])

    # Top silkscreen
    add_silk_label(board, "ROBCO HOLOTAPE", 6.8, 3.2, size=0.75)
    add_silk_label(board, "MICROSD ^", 34.8, 3.2, size=0.75)
    add_silk_label(board, "WP DOOR", 18.0, 25.4, size=0.75)

    # Bottom silkscreen, on the gold contact face behind the shutter
    add_silk_label(board, "ROBCO HOLOTAPE CONTACTS", 22.0, 4.0, size=0.80,
                   layer=pcbnew.B_SilkS, mirrored=True)
    add_silk_label(board, "ENIG GOLD  (12 <- 1)", 22.0, 17.5, size=0.75,
                   layer=pcbnew.B_SilkS, mirrored=True)
    return board


def main() -> None:
    net_path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "kicad")
    board = build(net_path)
    pcb.save(board, os.path.join(out, f"{PROJECT}.kicad_pcb"), PROJECT)


if __name__ == "__main__":
    main()
