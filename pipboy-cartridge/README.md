# Pip-Boy holotape cartridge

Status: proposal. Schematic drawn, ERC clean, the pogo contacts checked against the deck's netlist and pad positions, PCB placed and rendered in 3D, not routed. Nobody has built or tested it.

The board is a passive `44 x 35.5 mm` T-shaped microSD adapter with an ENIG gold finish, sized to the Holotape Mk 1 shell. Its `44 x 21 mm` upper body sits inside the hollow lead-shielding bay above the two reels, with `J2` facing the top slot and 12 gold target pads (`J1`) on the bottom face to mate with `pipboy-holotape` `J2`. A `16 x 14.5 mm` lower tongue drops between the reels to carry a low-force detector switch (`SW1`) tripped by the shell's full-travel bottom slider.

- The spec and the 12-pin pad pinout: [spec/SPEC.md](spec/SPEC.md)
- The pin map: [spec/pins.yaml](spec/pins.yaml). The pin table in the spec is generated from it.
- The netlist and pad alignment tests against `pipboy-holotape`: [../tests/test_pipboy_cartridge.py](../tests/test_pipboy_cartridge.py)

## Generate and check

```sh
tools/build.sh gen pipboy-cartridge
tools/build.sh check pipboy-cartridge
tools/build.sh render pipboy-cartridge
```
