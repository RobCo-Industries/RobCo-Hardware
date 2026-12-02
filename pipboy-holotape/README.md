# Pip-Boy holotape deck

Status: proposal. Schematic drawn, ERC clean, the FFC link checked against the carrier's netlist, PCB placed and rendered in 3D, not routed. Nobody has built or tested it.

The board is a `50 x 44 mm` motorized holotape deck that sits behind a hinged deck door on the forearm Pip-Boy. A short 18-pin 0.5 mm Type-A FFC cable, `<= 80 mm`, links its `J1` 1-to-1 to `pipboy-carrier` `J7`. It carries:

- `J2`, a 12-pin `2.00 mm` vertical pogo-pin header. It mates face to face with the ENIG gold pads of a `pipboy-cartridge` board.
- `SW1`, a door switch. It closes last, after the pogo pins touch the pads.
- `U3`, a `DRV8837` H-bridge for the reel gearmotor on `J3`. It sleeps below `120 nA` when idle.
- `D1`, a read-head LED.

- The spec and the FFC pinout: [spec/SPEC.md](spec/SPEC.md)
- The pin map: [spec/pins.yaml](spec/pins.yaml). The pin table in the spec is generated from it.
- The netlist tests, with the check of the 18-pin FFC pinout against `pipboy-carrier`: [../tests/test_pipboy_holotape.py](../tests/test_pipboy_holotape.py)

## Generate and check

```sh
tools/build.sh gen pipboy-holotape
tools/build.sh check pipboy-holotape
tools/build.sh render pipboy-holotape
```
