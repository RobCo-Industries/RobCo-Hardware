# Pip-Boy holotape cartridge

Status: proposal. Schematic drawn, ERC clean, the pogo contacts checked against the deck's netlist and pad positions, PCB placed and rendered in 3D, not routed. Nobody has built or tested it.

The board is a passive `38 x 28 mm` microSD adapter with an ENIG gold finish. It mounts inside each 3D-printed holotape shell. Its 12 gold target pads, `J1` on the bottom face at `2.00 mm` pitch, sit behind the holotape's sliding shutter. When the deck door closes, they mate face to face with the vertical pogo-pin header `J2` of `pipboy-holotape`.

- The spec and the 12-pin pad pinout: [spec/SPEC.md](spec/SPEC.md)
- The pin map: [spec/pins.yaml](spec/pins.yaml). The pin table in the spec is generated from it.
- The netlist and pad alignment tests against `pipboy-holotape`: [../tests/test_pipboy_cartridge.py](../tests/test_pipboy_cartridge.py)

## Generate and check

```sh
tools/build.sh gen pipboy-cartridge
tools/build.sh check pipboy-cartridge
tools/build.sh render pipboy-cartridge
```
