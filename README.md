# RobCo-Hardware

Status: proposals. Nothing here is built, tested or validated on hardware.

This repository holds the board designs for the RobCo suite. Three boards are planned: a terminal controller HAT and a Pip-Boy HAT for the Raspberry Pi, and a keyboard for the terminal. None exists yet.

## Boards

| Folder | Board | Status |
|---|---|---|
| `toy/` | Toolchain test: a 3-pin header, a resistor and an LED | Test bed. Schematic, routed board, renders. |
| `toy2/` | Hierarchy test: an expander, a clock and eight LED channels on two sheets | Test bed. Schematic only. |
| `terminal-controller/` | Terminal controller HAT | Schematic drawn, ERC clean. The parts do not fit the HAT yet. See its [README](terminal-controller/README.md). |
| `pipboy-hat/` | Pip-Boy HAT: display, headers for the seven Pip-Boy controls with a port expander, speaker, clock and holotape slot for a Pi Zero | Schematic drawn, ERC clean. Holotape slot and controls in the spec and schematic. Board not started. See its [README](pipboy-hat/README.md). |
| `pipboy-carrier/` | Gen-2 Pip-Boy carrier, `120 x 52 mm`, for the MYIR MYC-Y6ULX-V2 (i.MX 6ULL) SOM: 1S LiPo, USB-C and SNVS off, 40-pin RGB565 display with PWM backlight, I2S class-D speaker amp, Si4735 I2S FM/AM/SW tuner with u.FL antenna, PWM wrist flashlight driver, 18-pin FFC link to the motorized holotape deck on USDHC1, and the seven controls on SOM GPIOs | Schematic drawn, ERC clean, netlist checked. PCB placed and rendered in 3D, not routed. See its [README](pipboy-carrier/README.md). |
| `pipboy-holotape/` | Motorized holotape deck, `50 x 44 mm`, behind a hinged door: 12-pin `2.00 mm` vertical pogo-pin header `J2`, series door switch `SW1`, `DRV8837` reel motor driver, read-head LED, SD bus ESD and 47 kOhm pull-ups. An 18-pin 0.5 mm FFC links it 1-to-1 to `pipboy-carrier` `J7` | Schematic drawn, ERC clean, FFC link checked against the carrier's netlist. PCB placed and rendered in 3D, not routed. See its [README](pipboy-holotape/README.md). |
| `pipboy-cartridge/` | Passive holotape cartridge board, `38 x 28 mm`, ENIG gold: push-push microSD `DM3AT` socket with card detect, write-protect slide switch `SW1`, and 12 gold target pads on the bottom face that mate 1-to-1 with `pipboy-holotape` `J2` | Schematic drawn, ERC clean, netlist and pad positions checked against the deck. PCB placed and rendered in 3D, not routed. See its [README](pipboy-cartridge/README.md). |
| `terminal-keyboard/` | Terminal keyboard: 65 keys on a matrix, read by a keypad scanner module on I2C | Spec and key map only. No schematic yet. |

The terminal controller spec is in [terminal-controller/spec/SPEC.md](terminal-controller/spec/SPEC.md), with its bring-up checklist in [BRINGUP.md](terminal-controller/spec/BRINGUP.md) and its header map in [pins.yaml](terminal-controller/spec/pins.yaml). The Pip-Boy HAT spec is in [pipboy-hat/spec/SPEC.md](pipboy-hat/spec/SPEC.md), with [BRINGUP.md](pipboy-hat/spec/BRINGUP.md) and [pins.yaml](pipboy-hat/spec/pins.yaml). The terminal keyboard spec is in [terminal-keyboard/spec/SPEC.md](terminal-keyboard/spec/SPEC.md), with [BRINGUP.md](terminal-keyboard/spec/BRINGUP.md), its connector map in [pins.yaml](terminal-keyboard/spec/pins.yaml) and its key map in [keys.yaml](terminal-keyboard/spec/keys.yaml).

## Safety

The boards are for low voltage only, 5 to 24 V. They never switch mains. Mains loads need an external, rated relay module.

## Tools

- KiCad 10.0.8 with `kicad-cli`. On macOS the scripts find it in `/Applications/KiCad`. On Linux they look in `/usr/bin` and `/usr/share/kicad`.
- The Python that ships with KiCad. It can import `pcbnew`, which the board generator needs.
- Python 3.9 or later with `pytest` for the tests. `tools/build.sh test` makes a venv under `build/`.
- RobCo-Core, for the pin check. Set `ROBCO_BOARD_SUPPORT` to the path of its `docs/spec/BOARD_SUPPORT.md`. The script also finds a RobCo-Core clone next to this one, or two levels up from a worktree. RobCo-Core also serves the key check: set `ROBCO_KBD_LAYOUT` to the path of its `src/lib/kbd_terminal.c`, or let the script find it the same way.

## Generate, check and export a board

```sh
tools/build.sh gen toy     # rewrite toy/kicad/ from toy/gen/
tools/build.sh check toy   # regen-diff, ERC, pin check, DRC
tools/build.sh out toy     # PDF, SVG, netlist, BOM, renders, gerbers, drill
tools/build.sh test        # Python tests
```

Every output goes to `build/<board>/`. Run `tools/build.sh` with no command for the full list and the variables it reads.

`check` fails when:

- the committed KiCad files differ from a fresh generation,
- ERC finds any violation,
- a header pin in the netlist differs from `spec/pins.yaml`, or `pins.yaml` gives a GPIO another use than the software,
- an expander line in the netlist differs from `pins.yaml`, or `pins.yaml` gives an expander bit another use than the software,
- a knob row of BOARD_SUPPORT.md names a pin that is not a header GPIO or a GPIO that another row names,
- a GPIO of a terminal knob has another use in BOARD_SUPPORT.md and `ignore_sources` settles neither. A knob line is not an alternative: the board ignores the other use or the knob row,
- the part and the address pins of the expander do not give `expander_address`, or the checker does not know the part, or a board that takes the controls wiring gives its expander another address than BOARD_SUPPORT.md,
- two GPIO or expander lines share one net, in the netlist when there is one, or an expander line sits on a rail,
- the pin table in `spec/SPEC.md` differs from the one `tools/gen_pin_table.py` writes from `pins.yaml`,
- a board's key map `spec/keys.yaml` breaks the key number rule, puts two keys on one position or a key outside the matrix, has a width that adds up wrong, or differs from the key table that the library's board names in its `.layout`,
- a board whose `board.env` names netlist tests with `NETTEST` fails one of them,
- DRC finds a violation, on a board whose `board.env` says `ROUTED=yes`. On other boards DRC only writes a report.

A board with no board file yet is checked as a schematic. `check` runs the regen-diff, ERC and the pin checks, and prints a line for each step it skips. A board with no generator yet gets the pin checks only. When the owner routes a board, `board.env` says `OWNER_ROUTED=yes`. The committed board file is then the source: `gen` and the regen-diff cover the schematic and project files only.

## Where the PDFs and renders come from

Nobody commits them. CI builds them on every push and pull request and keeps them as run artifacts: `toy-outputs` holds the schematic PDFs, SVGs, netlists, BOMs and reports of both toys and the fab files of `toy/`, and `toy-renders` holds the 3D pictures. Locally, `tools/build.sh out` writes the same files.

The render job runs in `kicad/kicad:10.0-full`, the image with the stock 3D models. `kicad/kicad:10.0` has none. Before it renders, `tools/check_models.py` lists every model the board file references and prints a `::warning::` line for each one it cannot find, with the count.

## Layout

```
lib/       own symbols and footprints, shared by the boards
tools/     generators, checks and build script
tests/     pytest for the tools
toy/       the toolchain test board
  spec/    pins.yaml
  gen/     circuit.py writes the schematic, board.py writes the board
  kicad/   generated KiCad files, committed
toy2/      the hierarchy test, same shape, no board file
terminal-controller/
  spec/    SPEC.md, BRINGUP.md, pins.yaml
  gen/     circuit.py and one module per sheet in sheets/
  kicad/   generated KiCad files, committed
pipboy-hat/
  spec/    SPEC.md, BRINGUP.md, pins.yaml
  gen/     circuit.py and one module per sheet in sheets/
  kicad/   generated KiCad files, committed
pipboy-carrier/
  spec/    SPEC.md, BRINGUP.md, pins.yaml
  gen/     circuit.py and one module per sheet in sheets/
  kicad/   generated KiCad files, committed
terminal-keyboard/
  spec/    SPEC.md, BRINGUP.md, pins.yaml, keys.yaml
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the conventions and [LICENSE.md](LICENSE.md) for the licences.
