"""Placement and 3D preview of the Pip-Boy holotape cartridge board, 38 x 28 mm.

Run with KiCad's bundled Python, which can import `pcbnew`:
    $KICAD_PY pipboy-cartridge/gen/board.py <netlist> [output folder]

The passive 38 x 28 mm ENIG gold board mounts inside each 3D-printed
holotape shell:
  - J1, bottom, rot=0: 12-pin 2.00 mm ENIG gold target pads behind the shutter.
    Pin 1 is at -X and pin 12 at +X in top view, so face down on pipboy-holotape J2
    pins 1 to 12 mate 1-to-1.
  - J2, top: Hirose DM3AT push-push microSD socket, opening on the right edge (+X)
  - SW1, top: C&K PCM12 write-protect slide switch
  - C1, top: 100 nF VDD decoupling next to J2
  - H1, H2: 2x M2.0 mounting and alignment holes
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

# Cartridge board outline: 38 mm wide x 28 mm tall, sized for the holotape shell.
X0, Y0, W, H = 90.0, 90.0, 38.0, 28.0


def P(dx: float, dy: float, rot: float = 0.0, side: str = "top") -> Place:
    return Place(X0 + dx, Y0 + dy, rot=rot, side=side)


def build_placement() -> dict[str, Place]:
    return {
        # 2x M2.0 alignment and mounting holes on the left edge
        "H1": P(3.5, 3.5),
        "H2": P(3.5, H - 3.5),
        # Push-push microSD socket opening on the right edge (+X, rot=90), to load cards from a PC
        "J2": P(29.0, 14.0, rot=90),
        # 100 nF VDD decoupling behind the J2 pins
        "C1": P(16.0, 11.5, rot=90),
        # Write-protect slide switch near the bottom left edge, within reach
        "SW1": P(12.5, 20.5, rot=0),
        # Bottom-face 12-pin ENIG gold target pads. rot=0 on the bottom puts pin 1 at -X
        # and pin 12 at +X in top view, so they mate 1:1 with pipboy-holotape J2.
        "J1": P(19.0, 14.0, rot=0, side="bottom"),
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
    sw_ref.SetPosition(pcb.pt((X0 + 12.5, Y0 + 16.7)))
    sw_ref.SetTextAngleDegrees(0.0)

    c1_ref = fps["C1"].Reference()
    c1_ref.SetPosition(pcb.pt((X0 + 13.5, Y0 + 11.5)))
    c1_ref.SetTextAngleDegrees(0.0)

    j2_ref = fps["J2"].Reference()
    j2_ref.SetPosition(pcb.pt((X0 + 29.0, Y0 + 4.8)))
    j2_ref.SetTextAngleDegrees(0.0)

    j1_ref = fps["J1"].Reference()
    j1_ref.SetPosition(pcb.pt((X0 + 19.0, Y0 + 10.2)))
    j1_ref.SetTextAngleDegrees(0.0)

    pcb.rect_outline(board, X0, Y0, W, H)

    # Top silkscreen
    add_silk_label(board, "ROBCO HOLOTAPE v0.1", 21.0, 2.2, size=0.85)
    add_silk_label(board, "WP LOCK", 12.5, 25.8, size=0.70)
    add_silk_label(board, "MICROSD ->", 29.0, 25.2, size=0.75)

    # Bottom silkscreen, on the gold contact face behind the shutter
    add_silk_label(board, "ROBCO HOLOTAPE CONTACTS", 19.0, 5.0, size=0.80,
                   layer=pcbnew.B_SilkS, mirrored=True)
    add_silk_label(board, "ENIG GOLD  (12 <- 1)", 19.0, 20.8, size=0.75,
                   layer=pcbnew.B_SilkS, mirrored=True)
    return board


def main() -> None:
    net_path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "kicad")
    board = build(net_path)
    pcb.save(board, os.path.join(out, f"{PROJECT}.kicad_pcb"), PROJECT)


if __name__ == "__main__":
    main()
