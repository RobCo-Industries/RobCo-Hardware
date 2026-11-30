# Terminal controller board

## 1. Status and scope

> **This is a proposal.** Nobody has built, measured or tested this board. Every electrical value below is a recommendation. Check each one against the current data sheet of the exact part you buy before you order boards.

> **Safety: low voltage only.** This board carries 5 V to 24 V DC and nothing else. Do not connect mains voltage to any terminal, trace or header on it. To switch mains loads, drive an external relay module that is rated for mains, sits in its own enclosure, and is wired by a qualified person with rated parts.

The board is a Raspberry Pi HAT for the RobCo terminal. It gives the software 8 switched outputs, 8 protected inputs, a real-time clock, a small speaker amplifier, a button header, a serial console header and a header of free Pi pins. Two knobs of the case, one for the volume and one for the screen brightness, can plug into four pins of that header.

It is for the owner of the project and for any hobbyist who solders one. It assumes you can read a schematic and solder SOIC parts.

Confidence marks used for data sheet figures:

| Mark | Meaning |
|---|---|
| known | A stable, widely published figure. Still check it. |
| typical, check | A figure from memory of the usual data sheet. Confirm it before use. |
| assumed | A design assumption, not a data sheet figure. |

Software references point to files in the RobCo-Core and UOS repositories. "BOARD_SUPPORT.md" means `docs/spec/BOARD_SUPPORT.md` in RobCo-Core. "audio.md", "buses.md" and "input.md" mean the files of that name in `docs/guide/api/` in RobCo-Core. "HARDWARE_VALIDATION.md", `include/robco/rtc.h` and the `examples/` folders are in RobCo-Core too. "UOS `dev.md`" means `docs/modules/dev.md` in UOS. "UOS `DEVICES.CFG`" means `card/UOS/DEVICES.CFG` in UOS.

## 2. What the board does

- Two PCA9554 I2C expanders, at `0x20` and `0x21`, give 16 lines.
- Expander 0 drives 8 low-side outputs through a ULN2803A, for 5 V to 24 V relay coils and small loads. Each output has a status LED and a screw terminal.
- An "arm" switch cuts the load supply while the Pi resets or reboots.
- Expander 1 reads 8 optocoupler inputs for 5 V to 24 V field signals and dry contacts.
- A DS1338 clock with a crystal and a CR2032 cell sits on the same I2C bus, at `0x68`.
- A class-D amplifier module plays the Pi's PWM audio through a low-pass filter and a volume trimmer.
- A header carries the 6 operator buttons. The board has no dial: UOS has six buttons and none.
- A 6-pin header carries the PL011 serial console at 3.3 V.
- A 2x9 header carries the 9 Pi pins that stay free, each beside a ground.
- Two knobs, volume and brightness, are parts of the case. They plug into four pins of J7 and stay off unless the software turns them on.
- An optional HAT ID EEPROM footprint is left unpopulated.

```mermaid
flowchart LR
    subgraph PI["Pi header J1"]
        P5V["+5V"]
        P3V3["+3V3"]
        ARM["GPIO25"]
    end
    subgraph SUPPLY["Load supply"]
        J2["J2 load supply<br/>5 V to 24 V"]
        JP1["JP1 supply select<br/>Pi 5 V or J2"]
        F1["F1 polyfuse"]
        D1["D1 reverse diode"]
        D2["D2 TVS clamp"]
        F2["F2 polyfuse"]
    end
    subgraph ARMSW["Arm switch"]
        Q2["Q2 NPN driver"]
        Q1["Q1 P-MOSFET"]
        JP8["JP8 arm bypass<br/>no shunt, test only"]
        LED8["LED8 armed"]
    end
    subgraph LOADS["Loads"]
        U4["U4 ULN2803A<br/>COM pin"]
        J3["J3 outputs<br/>V_SW terminals"]
    end
    subgraph SENSORS["Sensor supply"]
        J4["J4 inputs<br/>+V_S terminal"]
    end
    VSW["V_SW rail"]
    LOGIC["U1, U2, U3, U7<br/>pull-ups"]
    M1["M1 class-D module"]
    J2 -- "V_EXT" --> JP1
    P5V --> JP1
    JP1 -- "V_IN" --> F1 --> D1
    D1 -- "V_PROT" --- D2
    D1 -- "V_PROT" --> Q1
    D1 -- "V_PROT" --> F2
    F2 -- "+V_S" --> J4
    ARM -- "ARM" --> Q2 --> Q1
    D1 -- "V_PROT" --> JP8
    Q1 --> VSW
    JP8 --> VSW
    VSW --> U4
    VSW --> J3
    VSW --> LED8
    P5V --> M1
    P3V3 --> LOGIC
```

```mermaid
flowchart LR
    subgraph PI["Pi header J1"]
        I2C["GPIO2/3"]
        IDP["ID_SD, ID_SC"]
        UART["GPIO14/15"]
        PWM["GPIO18"]
        BTN["GPIO5, 6, 17, 22, 26, 27"]
        FREE["GPIO4, 12, 13, 16, 19, 20, 21, 23, 24"]
    end
    subgraph I2CBUS["I2C devices"]
        U1["U1 PCA9554 0x20<br/>outputs"]
        U2["U2 PCA9554 0x21<br/>inputs"]
        U3["U3 DS1338 0x68<br/>Y1, BT1"]
    end
    U7["U7 ID EEPROM<br/>not fitted"]
    J9["J9 expander INT"]
    subgraph OUTPUTS["Outputs"]
        U4["U4 ULN2803A"]
        J3["J3 outputs<br/>OUT0..7"]
    end
    subgraph INPUTS["Inputs"]
        J4["J4 inputs<br/>IN0..7"]
        U5["U5, U6 LTV-847"]
    end
    subgraph AUDIO["Audio"]
        RC["R30, C30 filter"]
        J10["J10 jack input<br/>R31, R32"]
        JP9["JP9 source select"]
        RV1["C31, RV1 volume"]
        M1["M1 class-D module"]
        J8["J8 speaker"]
    end
    J6["J6 serial<br/>FTDI order, 3.3 V only"]
    J5["J5 buttons"]
    J7["J7 free-pin header"]
    KNOBS["Volume and brightness knobs<br/>parts of the case"]
    I2C -- "I2C" --> U1
    I2C -- "I2C" --> U2
    I2C -- "I2C" --> U3
    IDP --> U7
    U1 -- "X0.0..7" --> U4
    U4 -- "OUT0..7" --> J3
    J4 --> U5
    U5 -- "X1.0..7" --> U2
    U1 -- "XINT" --> J9
    U2 -- "XINT" --> J9
    PWM -- "AUDIO_PWM" --> RC --> JP9
    J10 --> JP9
    JP9 --> RV1 --> M1 --> J8
    UART --> J6
    BTN --> J5
    FREE --> J7
    J7 -.-> KNOBS
```

## 3. The 40-pin header map

Sources: BOARD_SUPPORT.md, sections "UART policy" and "Pins" (including the button table and the table "Terminal knobs"), and UOS `dev.md`, section "Refused pins". "Refused" means UOS refuses the pin as a device pin.

<!-- pin-table:start -->
<!-- Generated by tools/gen_pin_table.py from pins.yaml. Edit pins.yaml, not this table. -->

| Pin | Pi function | Net | Software use (source) | This board connects | Status |
|---|---|---|---|---|---|
| 1 | 3V3 | `+3V3` | Power | Logic 3V3 rail: U1, U2, U3, pull-ups, TP1 | used |
| 2 | 5V | `+5V` | Power | 5V rail: M1, JP1, TP2 | used |
| 3 | GPIO 2, SDA1 | `I2C_SDA` | I2C SDA (BOARD_SUPPORT.md Pins) | I2C SDA to U1, U2, U3, TP4 | used |
| 4 | 5V | `+5V` | Power | Joined to pin 2 | used |
| 5 | GPIO 3, SCL1 | `I2C_SCL` | I2C SCL (BOARD_SUPPORT.md Pins) | I2C SCL to U1, U2, U3, TP5 | used |
| 6 | GND | `GND` | Ground | GND | used |
| 7 | GPIO 4 | `GPIO4` | free (UOS dev.md, free pin) | J7 free-pin header | free |
| 8 | GPIO 14, TXD | `UART_TX` | PL011 TXD (BOARD_SUPPORT.md UART policy and Pins) | J6 pin 5 | used |
| 9 | GND | `GND` | Ground | GND | used |
| 10 | GPIO 15, RXD | `UART_RX` | PL011 RXD (BOARD_SUPPORT.md UART policy and Pins) | J6 pin 4 | used |
| 11 | GPIO 17 | `BTN_LEFT` | LEFT (BOARD_SUPPORT.md Pins, input example) | J5 pin 4 (LEFT) through R42, 1 kOhm | used |
| 12 | GPIO 18 | `AUDIO_PWM` | Audio channel 1 (BOARD_SUPPORT.md Pins, audio table: Pi Zero at ALT5) | Audio filter input | used |
| 13 | GPIO 27 | `BTN_BACK` | BACK (BOARD_SUPPORT.md Pins, input example) | J5 pin 7 (BACK) through R45, 1 kOhm | used |
| 14 | GND | `GND` | Ground | GND | used |
| 15 | GPIO 22 | `BTN_RIGHT` | RIGHT (BOARD_SUPPORT.md Pins, input example) | J5 pin 5 (RIGHT) through R43, 1 kOhm | used |
| 16 | GPIO 23 | `GPIO23` | Volume knob A (BOARD_SUPPORT.md Terminal knobs) | J7 pin 15, ground on pin 16. Volume knob, signal A. | knob, free while the knobs are off |
| 17 | 3V3 | `+3V3` | Power | Joined to pin 1 | used |
| 18 | GPIO 24 | `GPIO24` | Volume knob B (BOARD_SUPPORT.md Terminal knobs) | J7 pin 17, ground on pin 18. Volume knob, signal B. | knob, free while the knobs are off |
| 19 | GPIO 10, MOSI | not connected | SPI0 MOSI (BOARD_SUPPORT.md Pins) | Not connected. Reserved for SPI0. | free on board, refused |
| 20 | GND | `GND` | Ground | GND | used |
| 21 | GPIO 9, MISO | not connected | SPI0 MISO (BOARD_SUPPORT.md Pins) | Not connected. Reserved for SPI0. | free on board, refused |
| 22 | GPIO 25 | `ARM` | ARM device in UOS DEVICES.CFG (UOS dev.md, free pin) | R22 to the Q2 base, arm switch | used |
| 23 | GPIO 11, SCLK | not connected | SPI0 SCLK (BOARD_SUPPORT.md Pins) | Not connected. Reserved for SPI0. | free on board, refused |
| 24 | GPIO 8, CE0 | not connected | SPI0 CE0 (BOARD_SUPPORT.md Pins) | Not connected. Reserved for SPI0. | free on board, refused |
| 25 | GND | `GND` | Ground | GND | used |
| 26 | GPIO 7, CE1 | not connected | SPI0 CE1 (BOARD_SUPPORT.md Pins) | Not connected. Reserved for SPI0. | free on board, refused |
| 27 | ID_SD, GPIO 0 | `ID_SD` | ID EEPROM (BOARD_SUPPORT.md Pins; avoided by the input example) | U7 SDA footprint, not fitted | optional |
| 28 | ID_SC, GPIO 1 | `ID_SC` | ID EEPROM (BOARD_SUPPORT.md Pins; avoided by the input example) | U7 SCL footprint, not fitted | optional |
| 29 | GPIO 5 | `BTN_UP` | UP (BOARD_SUPPORT.md Pins, input example) | J5 pin 2 (UP) through R40, 1 kOhm | used |
| 30 | GND | `GND` | Ground | GND | used |
| 31 | GPIO 6 | `BTN_DOWN` | DOWN (BOARD_SUPPORT.md Pins, input example) | J5 pin 3 (DOWN) through R41, 1 kOhm | used |
| 32 | GPIO 12 | `GPIO12` | free (UOS dev.md, free pin; avoided by the input example, BOARD_SUPPORT.md Pins) | J7 free-pin header | free |
| 33 | GPIO 13 | `GPIO13` | free (UOS dev.md, free pin; avoided by the input example, BOARD_SUPPORT.md Pins) | J7 free-pin header | free |
| 34 | GND | `GND` | Ground | GND | used |
| 35 | GPIO 19 | `GPIO19` | Brightness knob B (BOARD_SUPPORT.md Terminal knobs) | J7 pin 7, ground on pin 8. Brightness knob, signal B. | knob, free while the knobs are off |
| 36 | GPIO 16 | `GPIO16` | Brightness knob A (BOARD_SUPPORT.md Terminal knobs) | J7 pin 13, ground on pin 14. Brightness knob, signal A. | knob, free while the knobs are off |
| 37 | GPIO 26 | `BTN_SELECT` | SELECT (BOARD_SUPPORT.md Pins, input example) | J5 pin 6 (SELECT) through R44, 1 kOhm | used |
| 38 | GPIO 20 | `GPIO20` | free (UOS dev.md, free pin; avoided by the input example, BOARD_SUPPORT.md Pins) | J7 free-pin header | free |
| 39 | GND | `GND` | Ground | GND | used |
| 40 | GPIO 21 | `GPIO21` | free (UOS dev.md, free pin; avoided by the input example, BOARD_SUPPORT.md Pins) | J7 free-pin header | free |

<!-- pin-table:end -->

Notes on the map:

- The button pins are the mapping of `examples/input/robco_config.h`. BOARD_SUPPORT.md, section "Pins", calls it "an example, not a library default". UOS `dev.md` refuses the same pins, so the board follows them.
- On the Pi 1, 2 and 3, PWM audio uses GPIO 40, 41 and 45 (BOARD_SUPPORT.md, section "Pins"). Those pins are not on the header. They feed the Pi's analogue jack. See [the audio block](#45-audio).
- On the Zero, GPIO 12 and 13 at ALT0 can also carry two PWM channels (audio.md, section `audio.h`). If you use them for stereo, they leave the free-pin header.
- GPIO 25 is free in UOS `dev.md`. This board uses it for the arm switch.
- GPIO 25 is also the default D/C pin of the SPI display driver in RobCo-Core, and GPIO 4 its default reset pin (BOARD_SUPPORT.md, SPI display table). That display belongs to the Pip-Boy board, not to this one, so GPIO 25 stays ARM.
- SPI0 stays free for a later SPI device. An SPI display added to this board must not use the default D/C pin 25 or reset pin 4. Toggling GPIO 25 would switch the load rail `V_SW`.
- The input example maps a dial to GPIO 16, 23 and 24. This board has no dial of the input example. The table "Terminal knobs" puts the volume knob on GPIO 23 and 24 and the brightness knob on GPIO 16 and 19. All four reach the free-pin header J7. The pin check skips the input example for GPIO 16, 23 and 24 and takes the knob table for all four.
- GPIO 4, 12, 13, 20 and 21 stay free always. GPIO 16, 19, 23 and 24 are free only while the knobs are off.

## 4. Circuit blocks

Net names are in capitals and match the schematic: the rails `+3V3`, `+5V`, `GND`, `V_PROT`, `V_SW` and `+V_S`; the expander lines `X0.0` to `X0.7` and `X1.0` to `X1.7`; `ARM`, `AUDIO_PWM`, `I2C_SDA`, `I2C_SCL`, `UART_TX`, `UART_RX` and the button nets `BTN_UP` and so on. Every resistor is 1/4 W metal film, 1 %, through-hole, unless the row says otherwise. Every 100 nF capacitor is ceramic X7R, 50 V, 2.54 mm or 5.08 mm lead pitch.

### 4.1 Power

Nets: `+3V3` from header pins 1 and 17. `+5V` from header pins 2 and 4. `GND` from every header ground pin. `V_EXT`, `V_IN`, `V_FUSED`, `V_PROT`, `V_SW` and `+V_S` on the load side.

| Ref | Part | Connection |
|---|---|---|
| J2 | 2-way screw terminal, 3.5 mm pitch | Pin 1 `V_EXT`, pin 2 `GND`. Silkscreen "LOAD + 5-24 V DC" and "-". |
| JP1 | 3-pin header with shunt | Pin 1 `V_EXT`, pin 2 `V_IN`, pin 3 `+5V`. Shunt 1-2: terminal supply. Shunt 2-3: Pi 5 V. Silkscreen "EXT / PI5V". |
| F1 | Radial polyfuse, 1.1 A hold, 60 V or more | `V_IN` to `V_FUSED` |
| D1 | Schottky diode 3 A, 60 V, SB360 class, DO-201AD | Anode `V_FUSED`, cathode `V_PROT` |
| D2 | TVS diode, 600 W, unidirectional, about 26 V standoff, DO-15 | Cathode `V_PROT`, anode `GND` |
| C1 | 100 uF, 50 V electrolytic, radial, 8 mm diameter | `V_PROT` to `GND` |
| C2 | 100 nF | `V_PROT` to `GND` |
| C3 | 10 uF, 10 V ceramic, radial | `+3V3` to `GND`, near U1. Ceramic, not tantalum: no polarity to get wrong. |
| C4 | 47 uF, 10 V electrolytic | `+5V` to `GND`, near M1 |

The 3-pin jumper makes it impossible to tie the terminal supply to the Pi's 5 V. Only one source reaches `V_IN`.

Reverse polarity: D1 blocks a reversed supply. Its drop is about 0.55 V at 1 A and 0.35 V to 0.5 V under 0.2 A (typical, check: from memory of the SB360 class, to verify). At the 1 A total budget it dissipates 1 A x 0.55 V = 0.55 W. A DO-201 Schottky handles that in free air (typical, check). A P-channel MOSFET would drop less. It is left out to keep the part count low.

D2 clamps spikes on the load rail. A 26 V standoff lets a 24 V supply run below the clamp. A 24 V supply can sit at 24 V + 5 % = 25.2 V, which is still below 26 V. Check the standoff of the exact part.

At its rated pulse such a TVS clamps near 42 V (typical, check: from memory, to verify). Every part on the rails it protects is rated above that: D1 and D4 at 60 V, Q1 at 60 V or more, Q2 at 160 V, C1 and C9 at 50 V, the ULN2803A at 50 V, F1 and F2 at 60 V or more.

A tripped fuse sees the difference between its two sides. With a short on its far side that is the whole rail, so each fuse is rated 60 V to leave room above the clamp.

Pi 5 V for loads, JP1 at 2-3: the Pi's 5 V rail comes from its USB input. On the Pi 3 the input passes a polyfuse (typical, check). Budget at most 300 mA (assumed) for loads from the Pi 5 V. That covers two or three small 5 V relay coils at 70 to 90 mA each (typical, check the relay). Relay switching causes dips that can reset the Pi. Use the external supply for door strikes, lamps and anything above 300 mA.

The `+3V3` rail comes from the Pi's regulator. This board draws a few mA from it: two expanders, the clock, the pull-ups. No regulator is on the board.

Shorts on the supplies the board offers to the outside:

| Outward supply | Where | What limits a short | Enough? |
|---|---|---|---|
| `+V_S` sensor supply | J4 `+V` | F2, its own polyfuse, hold 200 mA. See [the input stage](#48-input-stage). | Yes |
| `V_SW` load rail | J3 `+V`, two positions | F1, hold 1.1 A, trip about 2.2 A (typical, check). F1, D1 and Q1 carry the fault until F1 trips. | Yes, see below |
| `+3V3` | J5 pin 9 | R59, 100 Ohm: 3.3 V / 100 Ohm = 33 mA | Yes |
| `+5V` | No header pin carries it. J6 pin 3 stays open. JP1 pin 3 is a jumper, not a terminal. | Not offered | Not applicable |
| Free pins | J7 | J7 has GPIO and ground only, no supply pin | Not applicable |

`V_SW` short: the fault current runs through F1, D1 and Q1. F1 trips within seconds at 2.2 A or more (typical, check the trip-time curve). Until then D1 dissipates about 2.2 A x 0.65 V = 1.4 W (0.65 V at 2.2 A, typical, check) and Q1 about 2.2 A x 2.2 A x 0.1 Ohm = 0.48 W. Both are short-term loads for a DO-201 and a TO-220. After the trip, F1 holds the fault current to tens of mA and dissipates its own trip power. A strong supply can push a larger first pulse. Check Q1's safe operating area for the supply you use. With JP1 at 2-3 the same fault draws up to 2.2 A from the Pi 5 V, which resets the Pi. The reset disarms Q1 and ends the fault.

### 4.2 I2C bus, expanders and clock

The Pi has fixed 1.8 kOhm pull-ups on GPIO 2 and 3 (BOARD_SUPPORT.md, section "Pins"; buses.md). The board adds none. R1 and R2 are footprints only, not fitted.

Arithmetic: with 1.8 kOhm to 3.3 V, a low line sinks 3.3 V / 1.8 kOhm = 1.83 mA. The I2C standard-mode limit is 3 mA per device (known). Adding 4.7 kOhm in parallel gives 1.30 kOhm and 2.54 mA, closer to the limit for no gain on a short bus. That is why R1 and R2 stay empty. buses.md also says: "Do not add pull-ups to 5 V." Every chip on this bus runs from `+3V3`.

| Ref | Part | Connection |
|---|---|---|
| R1, R2 | 4.7 kOhm, not fitted | `I2C_SDA` and `I2C_SCL` to `+3V3` |
| U1 | PCA9554, SOIC-16 | Expander 0, outputs |
| U2 | PCA9554, SOIC-16 | Expander 1, inputs |
| C5, C6 | 100 nF | U1 VDD and U2 VDD to `GND`, within 3 mm of the pin |
| JP2 to JP7 | 3-pad solder jumpers | Address pins, see below |
| R3 | 10 kOhm | `XINT` to `+3V3` |
| J9 | 2-pin header | Pin 1 `XINT`, pin 2 `GND`. Not tied to a Pi pin. |
| TP4, TP5 | Test points | `I2C_SDA`, `I2C_SCL` |

PCA9554 SOIC-16 pins (typical, check the data sheet): 1 A0, 2 A1, 3 A2, 4 to 7 P0 to P3, 8 VSS, 9 to 12 P4 to P7, 13 INT, 14 SCL, 15 SDA, 16 VDD.

U1 and U2: VDD to `+3V3`, VSS to `GND`, SDA to `I2C_SDA`, SCL to `I2C_SCL`, INT to `XINT`. INT is open-drain (typical, check), so both share R3.

Address: the PCA9554 address is `0100 A2 A1 A0` (typical, check), so `0x20` to `0x27`. Each address pin goes to the middle pad of a 3-pad jumper. One side pad is `GND`, the other `+3V3`. Default traces, cut to change:

| Chip | A2 | A1 | A0 | Address |
|---|---|---|---|---|
| U1 | GND (JP2) | GND (JP3) | GND (JP4) | `0x20` |
| U2 | GND (JP5) | GND (JP6) | 3V3 (JP7) | `0x21` |

The PCA9554A has the same pins with base `0x38` (typical, check). The board accepts it. The software must then use `0x38` and `0x39`.

Clock:

| Ref | Part | Connection |
|---|---|---|
| U3 | DS1338, 3.3 V version, SOIC-8 | Pins below |
| Y1 | 32.768 kHz crystal, 6 pF load, cylindrical through-hole | U3 pins 1 and 2 |
| BT1 | CR2032 holder, through-hole | Plus to `VBAT`, minus to `GND` |
| C7 | 100 nF | U3 VCC to `GND` |
| R4 | 10 kOhm, not fitted | `SQW` to `+3V3` |
| TP8 | Test point | `SQW` |
| JP12 | 2-pad solder jumper, open | `VBAT` to `GND` when closed. Close only with no cell in BT1. |

DS1338 SOIC-8 pins (typical, check; same as the DS1307): 1 X1, 2 X2, 3 VBAT, 4 GND, 5 SDA, 6 SCL, 7 SQW/OUT, 8 VCC. Connect VCC to `+3V3`, SDA and SCL to the bus, VBAT to BT1.

VBAT must not float. The DS1307 family asks for VBAT grounded when no battery is used (typical, check: from memory, to verify for the DS1338). Fit the cell before the first power-up. Without a cell, close JP12, a 2-pad solder jumper from `VBAT` to `GND`, open by default. A closed JP12 shorts a fitted cell: open it before you fit one.

Why the DS1338: `include/robco/rtc.h` and buses.md, section `rtc.h`, read a DS1307, DS1338 or DS3231 at `0x68`. The DS1338 reports as `chip=0`, the DS1307 code path. The DS1307 needs 5 V, and buses.md says to use "a DS1338 with a 3.3 V supply". Buy the 3.3 V grade. The DS1338 exists in a 3.0 V and a 3.3 V grade (typical, check the suffix).

Crystal: the DS1338 expects a 6 pF load crystal with no external load capacitors (typical, check). A 12.5 pF crystal runs slow. Do not fit capacitors on X1 and X2.

### 4.3 Output stage

| Ref | Part | Connection |
|---|---|---|
| U4 | ULN2803A, DIP-18 | Inputs from U1, outputs to J3 |
| RN1 | 10 kOhm x 8 bussed network, SIP-9 | Pin 1 common to `GND`, pins 2 to 9 to `X0.0` to `X0.7` |
| R10 to R17 | LED resistor, value from the table below | `V_SW` to the anode of LED0 to LED7 |
| LED0 to LED7 | 3 mm red LED, through-hole | Cathode to `OUT0` to `OUT7` |
| C8 | 100 nF | U4 pin 10 `COM` to `GND` |
| C9 | 100 uF, 50 V electrolytic, 8 mm diameter | `V_SW` to `GND`, near J3 |
| J3 | 10-way screw terminal, 3.5 mm pitch | `OUT0` to `OUT7`, then `V_SW`, `V_SW` |

Nets: U1 P0 to P7 drive `X0.0` to `X0.7`. `X0.n` goes to U4 input pin n+1. U4 pin 9 to `GND`. U4 pin 10 `COM` to `V_SW`. U4 output pin 18-n is `OUTn` (ULN2803A pin 18 is output 1, known). `OUTn` goes to J3 position n+1.

A load connects between a `V_SW` terminal and its `OUTn` terminal. The ULN2803A pulls `OUTn` to ground to turn the load on. The internal diode from each output to `COM` clamps the coil's flyback (known). Wire `COM` to the same rail as the loads, or the diodes do nothing.

Loads take their supply from `V_SW`. A load on its own supply, higher than `V_SW`, feeds `V_SW` through the `COM` diodes of U4 and the body diode of Q1. That defeats the arm switch and also powers `+V_S`.

Silkscreen on J3: `X0.0` to `X0.7`, then `+V`, `+V`. Beside each LED: `X0.n`.

Current per channel and in total:

| Figure | Value | Confidence |
|---|---|---|
| ULN2803A output rating | 500 mA per channel, 50 V | known |
| Input "on" voltage needed for 200 mA | 2.4 V max | typical, check |
| Input "on" voltage needed for 300 mA | 3.0 V max | typical, check |
| Saturation voltage at 200 mA | about 1.1 V max | typical, check |
| DIP-18 package dissipation in free air at 25 C | about 1.5 W | typical, check |
| PCA9554 output high at 3.3 V with about 1 mA load | above 2.9 V | typical, check |

The expander drives the ULN2803A from 3.3 V, not 5 V. At 200 mA the input needs 2.4 V. The expander gives about 2.9 V or more. The margin is 0.5 V. At 300 mA the margin is near zero. So the design limit is **200 mA per channel**.

Package heat: 8 channels at 200 mA dissipate 8 x 0.2 A x 1.1 V = 1.76 W. That exceeds the 1.5 W package figure before derating for a warm enclosure. Allow 1 W (assumed derated budget). At 1.1 V that is 1 W / 1.1 V = 0.9 A in total. So the design limit is **900 mA in total across all 8 channels**, for example 4 channels at 200 mA, or 8 relay coils at 100 mA. F1 at 1.1 A hold sits just above it.

Two channels can share one load to double the current (known for Darlington arrays). Drive both from the software at the same time. A typical 12 V door strike draws 250 to 500 mA (assumed). Drive door strikes through an external relay, or through two paralleled channels if the strike draws 400 mA or less.

Input pull-down, RN1: at reset the expander pin is an input with a weak pull-up of about 100 kOhm to 3.3 V (typical, check). RN1 pulls `X0.n` down with 10 kOhm. The divider gives 3.3 V x 10 / (100 + 10) = 0.30 V. The ULN2803A first transistor needs about 0.6 V across its internal base-emitter resistor plus the second stage, about 1.4 V at the input pin, to conduct (typical, check). 0.30 V is well below. The load stays off.

When the expander drives high, RN1 takes 3.3 V / 10 kOhm = 0.33 mA. The ULN2803A input takes about (3.3 V - 1.4 V) / 2.7 kOhm = 0.7 mA through its internal 2.7 kOhm (typical, check). The expander sources about 1 mA per pin, inside its rating (typical, check).

LED resistors: the LED sits from `V_SW` to `OUTn`, so it lights when the channel conducts, whether or not a load is connected. Target 2 mA, LED forward voltage 2.0 V (typical, check).

| Load supply | R10 to R17 | Current | Power in the resistor |
|---|---|---|---|
| 5 V | 1.5 kOhm | (5 - 2 - 1.1) / 1500 = 1.3 mA | 2.5 mW |
| 12 V | 4.7 kOhm | (12 - 2 - 1.1) / 4700 = 1.9 mA | 17 mW |
| 24 V | 10 kOhm | (24 - 2 - 1.1) / 10000 = 2.1 mA | 44 mW |

Fit the value for the supply you use. A 10 kOhm part on a 5 V supply gives 0.19 mA, a faint glow. Use high-efficiency LEDs.

### 4.4 Arm switch

This stage cuts every load whenever the Pi is not running the software. See [the safety analysis](#5-power-on-safety-analysis).

| Ref | Part | Connection |
|---|---|---|
| Q1 | P-channel MOSFET, 60 V or more, gate threshold 2.5 V or less in magnitude, Vgs max 20 V, Rds(on) 0.1 Ohm or less specified at Vgs = -4.5 V or a lower drive, TO-220 | Source `V_PROT`, drain `V_SW`, gate `ARM_G` |
| R20 | 100 kOhm | `V_PROT` to `ARM_G` |
| D3 | 12 V zener, 500 mW, DO-35 | Cathode `V_PROT`, anode `ARM_G` |
| R21 | 1 kOhm | `ARM_G` to Q2 collector |
| Q2 | NPN, 2N5551, 160 V, TO-92 | Emitter `GND`, base via R22 |
| R22 | 4.7 kOhm | `ARM`, GPIO 25 on header pin 22, to the Q2 base |
| R23 | 100 kOhm | Q2 base to `GND` |
| D4 | Schottky 3 A, 60 V, SB360 class, DO-201AD | Anode `GND`, cathode `V_SW` |
| C13 | 47 nF ceramic, 50 V, not fitted | Q1 gate `ARM_G` to drain `V_SW` |
| LED8 | 3 mm green LED | Anode via R24 from `V_SW`, cathode `GND` |
| R24 | Same value as R10 for the supply | |
| JP8 | 2-pin header, no shunt fitted | Shorts Q1 source to drain. Silkscreen "ARM BYPASS, TEST ONLY". |
| TP7 | Test point | `V_SW` |

Operation: `ARM` (GPIO 25) high turns Q2 on. Q2 pulls `ARM_G` down through R21. Q1 turns on and `V_SW` follows `V_PROT`. GPIO 25 low or floating leaves Q2 off. R20 holds Q1's gate at its source. `V_SW` is dead.

Gate voltage with Q2 on. R20 and R21 form a divider across `V_PROT` minus Q2's saturation voltage: Vgs = -(`V_PROT` - 0.2 V) x 100 / 101. `V_PROT` is the supply minus D1's drop. Q2 saturates at 0.2 V or less. The 2N5551 has a saturation voltage of 0.15 V at most at 10 mA with 1 mA of base current (from memory, to verify). Q2 runs with less base drive, so take 0.2 V. D3 clamps the result at -12 V.

| Supply | D1 drop | `V_PROT` | Divider Vgs | After D3 clamp |
|---|---|---|---|---|
| 5 V, lowest 4.75 V, 0.5 A load | 0.5 V | 4.25 V | -(4.25 - 0.2) x 100 / 101 = -4.0 V | -4.0 V |
| Pi 5 V through JP1, lowest 4.75 V (assumed), 0.3 A load | 0.45 V | 4.30 V | -(4.30 - 0.2) x 100 / 101 = -4.1 V | -4.1 V |
| 12 V, lowest 11.4 V, 0.9 A load | 0.55 V | 10.85 V | -(10.85 - 0.2) x 100 / 101 = -10.5 V | -10.5 V |
| 24 V, light load | 0.35 V | 23.65 V | -23.2 V | -12 V |
| 25.2 V, highest, light load | 0.35 V | 24.85 V | -24.4 V | -12 V, -12.6 V at the zener's +5 % |

The zener keeps Vgs below the 20 V limit. Worst case at 25.2 V, taken without D1's drop: R21 carries (25.2 - 12 - 0.2) / 1 kOhm = 13 mA. R20 takes 12 V / 100 kOhm = 0.12 mA. D3 carries 12.9 mA and dissipates 12 V x 12.9 mA = 155 mW, inside 500 mW. R21 dissipates 13 V x 13 mA = 169 mW, inside 1/4 W. Q2 collector current is 13 mA. Base current (3.3 - 0.7) / 4.7 kOhm = 0.55 mA. A 2N5551 has hFE 80 or more at 10 mA (from memory, to verify), so it saturates with a margin of 0.55 x 80 / 13 = 3.4. With a weak GPIO high of 3.0 V the base gets (3.0 - 0.7) / 4.7 kOhm = 0.49 mA. R23 takes 0.7 V / 100 kOhm = 0.007 mA. The margin is still 0.48 x 80 / 13 = 3.0. R22 and R23 stay as they are.

ARM floating or low: R23 holds Q2 off. R20 ties the gate to the source. Leakage of Q2 and of Q1's gate, 1 uA at most together (assumed), drops 1 uA x 100 kOhm = 0.1 V across R20. That is far below any gate threshold. Q1 stays off.

Turn-off: R20 alone discharges the gate. Take a gate charge of 60 nC at 12 V (assumed, check the part), about 5 nF in effect. The time constant is 100 kOhm x 5 nF = 0.5 ms. Q1 is off within about 2 ms. A Pi reset lasts far longer.

Gate drive at a 5 V supply: Vgs is about -4.0 V, below the -4.5 V at which Q1's Rds(on) is specified. So Rds(on) is not guaranteed at 5 V. Worst case: with a threshold of 2.5 V at most, the gate has 4.0 - 2.5 = 1.5 V of overdrive against 2.0 V at -4.5 V. Rds(on) rises roughly as the inverse of the overdrive, to 0.1 Ohm x 2.0 / 1.5 = 0.13 Ohm. Design on 0.2 Ohm at -4.0 V (assumed, twice the specified value). The board then supports **0.5 A on `V_SW` at a 5 V supply**: Q1 drops 0.5 A x 0.2 Ohm = 0.1 V and dissipates 0.5 x 0.5 x 0.2 = 50 mW. From the Pi 5 V through JP1 the load stays at 300 mA or less, see [section 4.1](#41-power). BRINGUP.md measures the drop across Q1.

At 12 V and 24 V the gate sees -10.5 V or more. Q1 loss at 0.9 A and 0.1 Ohm: 0.9 x 0.9 x 0.1 = 81 mW. No heat sink.

Example part, from memory, to verify: Vishay SQP50P06-15L, a logic-level 60 V P-channel MOSFET in TO-220. Check its threshold, its Rds(on) at -4.5 V and its pin order before you buy.

Arming inrush: when Q1 turns on, C9 charges through F1 and D1. With JP1 on the Pi 5 V this can dip the Pi's rail. C13, from gate to drain, not fitted, slows the turn-on. During turn-on the gate sits near its plateau, about 3.5 V below the source (assumed), and R21 carries (5 - 3.5 - 0.2) / 1 kOhm = 1.3 mA at 5 V. With 47 nF the drain rises at 1.3 mA / 47 nF = 28 V/ms, so C9 charges at 100 uF x 28 V/ms = 2.8 A for about 0.18 ms. With 10 nF the rate is 130 V/ms and the current about 13 A, which helps little. Fit 10 nF to 47 nF only if bring-up shows a dip. At 24 V the gate current is about 20 mA and C13 slows the turn-on much less.

C13 against turn-off, 47 nF fitted, worst case at 24 V: the gate first moves from -12 V to the plateau through R20 with C13 added, 100 kOhm x 52 nF x ln(12 / 3.5) = 6.4 ms. Then R20 carries 3.5 V / 100 kOhm = 35 uA while the drain falls 24 V: 47 nF x 24 V / 35 uA = 32 ms. Q1 is off within about 40 ms. With 10 nF the same sum gives about 9 ms. Both are short against a Pi reboot. During the 32 ms Q1 is in its linear region: at 0.9 A and 24 V it takes about 0.5 x 24 V x 0.9 A x 32 ms = 0.35 J. Check Q1's safe operating area for that pulse.

D4: when Q1 opens with coils energised, the coil current needs a path. The ULN2803A still conducts, so the current flows coil, output, ground, D4, back to `V_SW`. Without D4, `V_SW` would swing far below ground.

R23 holds Q2 off while the Pi is unpowered or its pin floats. BCM2835 GPIO 9 to 27 default to a pull-down at reset (typical, check the BCM2835 ARM Peripherals document). GPIO 25 is in that range, so the Pi side also pulls toward "disarmed".

Software requirement: UOS must drive GPIO 25 high only after it has written every expander output to off. See [section 7](#7-i2c-address-map-and-software-mapping).

### 4.5 Audio

How audio leaves the Pi (BOARD_SUPPORT.md, section "Pins"; audio.md, section "Wiring"):

| Board | PWM pin | Where it comes out |
|---|---|---|
| Pi Zero, Zero W, Zero 2 W | GPIO 18 at ALT5, mono | Header pin 12. Needs the filter on this board. |
| Pi 1, Pi 2 | GPIO 40 and 45 | The Pi's analogue jack, already filtered |
| Pi 3 | GPIO 40 and 41 | The Pi's analogue jack, already filtered |

The board designs for GPIO 18, the header-only boards. A Pi with a jack feeds the amplifier from the jack through J10 and a short 3.5 mm cable.

| Ref | Part | Connection |
|---|---|---|
| R30 | 270 Ohm | `AUDIO_PWM`, header pin 12, GPIO 18, to `AUD_F` |
| C30 | 33 nF film or C0G | `AUD_F` to `GND` |
| J10 | 3.5 mm stereo jack, through-hole | Tip and ring through R31 and R32 to `AUD_J`, sleeve `GND` |
| R31, R32 | 1 kOhm | Mix left and right into mono |
| JP9 | 3-pin header with shunt | Pin 1 `AUD_F`, pin 2 `AUD_SEL`, pin 3 `AUD_J`. Silkscreen "GPIO18 / JACK". |
| C31 | 10 uF, 16 V electrolytic or film | `AUD_SEL` to `AUD_DC`, DC block |
| RV1 | 10 kOhm trimmer, log taper if available, through-hole | Ends `AUD_DC` and `GND`, wiper `AUD_IN` |
| M1 | PAM8302A class-D mono amplifier module, 5 input pins on 2.54 mm and 2 output pads on the opposite edge | Vin `+5V`, GND `GND`, A+ `AUD_IN`, A- `GND`, SD not connected (the module pulls it high, typical, check the module), outputs to J8 |
| C32 | 100 nF | M1 Vin to `GND` |
| J8 | 2-way screw terminal | Speaker + and -. Silkscreen "SPK 4-8 Ohm. Do not ground either side." |

Filter corner: f = 1 / (2 x pi x R x C) = 1 / (2 x 3.1416 x 270 x 33e-9) = 17.9 kHz. These are the values in audio.md, section "Wiring", which says "low-pass near 18 kHz". The 3.3 V PWM swing passes the filter near full level in the audio band. RV1 sets the level into the amplifier.

M1's footprint `RobCo:PAM8302A_Module_In1x05_P2.54mm_Out1x02_P3.50mm` is drawn from memory of the common breakout, to verify against the module bought: a row of 5 input pins on 2.54 mm, pins 1 VIN, 2 GND, 3 SD, 4 A+, 5 A-, and the speaker terminal on the opposite edge, pins 6 OUT+ and 7 OUT- on 3.5 mm, 15.24 mm from the input row. Redraw it from the real module before any board is ordered. With pins soldered at both edges, OUT+ and OUT- reach J8 through the board. A builder may instead wire the speaker straight to the module's terminal.

The PAM8302A drives the speaker in bridge mode (typical, check). Neither speaker wire is ground. Never tie a speaker terminal to `GND`.

Package: the PAM8302A chip comes in a small surface-mount package that is hard to hand-solder (typical, check: MSOP-8 or DFN). Use the breakout module. Take the module's pin order and hole spacing from the module you buy. A through-hole fallback is the LM386 in DIP-8. It is class AB, gives less power, and needs its own gain and output parts. This document does not design that fallback.

Power: at 8 Ohm and 1 W the amplifier draws about 1 W / 5 V / 0.85 efficiency = 0.24 A from `+5V` (typical efficiency, check). Budget it in the Pi supply.

### 4.6 Buttons

Pins from BOARD_SUPPORT.md, section "Pins", and input.md. "Each button ties its pin to ground and uses the internal pull-up." `input_gpio_add_button()` takes a `GPIO_PULL_*` code, and the example passes `GPIO_PULL_UP`.

| J5 pin | Net | Pi pin | Header pin |
|---|---|---|---|
| 1 | GND | | |
| 2 | UP | GPIO 5 | 29 |
| 3 | DOWN | GPIO 6 | 31 |
| 4 | LEFT | GPIO 17 | 11 |
| 5 | RIGHT | GPIO 22 | 15 |
| 6 | SELECT | GPIO 26 | 37 |
| 7 | BACK | GPIO 27 | 13 |
| 8 | GND | | |
| 9 | 3V3 | | |

| Ref | Part | Connection |
|---|---|---|
| J5 | 1x9 pin header, 2.54 mm | As above |
| R40 to R45 | 1 kOhm | In series between each Pi pin and its J5 pin: R40 UP, R41 DOWN, R42 LEFT, R43 RIGHT, R44 SELECT, R45 BACK |
| R50 to R55 | 10 kOhm, not fitted | Each J5 signal pin to `+3V3`, in the same order |
| R59 | 100 Ohm | `+3V3` to J5 pin 9 |

R46 to R48 and R56 to R58 are retired. They served the dial. The designators stay unused.

R40 to R45 limit current if a cable fault puts a pin on a rail: 3.3 V / 1 kOhm = 3.3 mA. They also form a small filter with cable capacitance. With the internal pull-up of about 50 kOhm (typical, check), a pressed button reads 3.3 V x 1 / (50 + 1) = 0.065 V. That is a clean low.

R50 to R55 are for the BCM2711, where input.md says `gpio_set_pull()` fails. The BCM2711 is not supported (BOARD_SUPPORT.md, section "Supported boards"), so they stay empty. J5 pin 9 feeds an optional LED on the panel and nothing else. R59 limits a short on that pin to 3.3 V / 100 Ohm = 33 mA and 33 mA x 3.3 V = 0.11 W, inside the 1/4 W rating. A panel LED of 2.0 V (typical, check) gets (3.3 - 2.0) / 100 = 13 mA. Add a resistor on the panel for less.

### 4.7 Serial console

| J6 pin | FTDI cable signal | Board net | Pi pin |
|---|---|---|---|
| 1 | GND | GND | 6 |
| 2 | CTS | Not connected | |
| 3 | VCC | Not connected | |
| 4 | TXD, cable output | Pi RXD | GPIO 15, header pin 10 |
| 5 | RXD, cable input | Pi TXD | GPIO 14, header pin 8 |
| 6 | RTS | Not connected | |

J6 is a 1x6 right-angle or straight header, 2.54 mm. This is the usual FTDI 6-pin order (known). Pin 3 stays open so a 5 V cable cannot back-feed the Pi.

Silkscreen beside J6, large: **"3.3 V ONLY"**, plus "GND" at pin 1 and "115200 8N1". The UART policy in BOARD_SUPPORT.md gives 115200 baud, 8 data bits, no parity, 1 stop bit. The Pi's pins are not 5 V tolerant (known). Use a 3.3 V cable.

### 4.8 Input stage

Choice: optocouplers. Two quad parts, LTV-847 class, DIP-16.

Trade-off in plain words:

- An optocoupler takes 5 V to 24 V straight from a sensor. Its field side has no electrical tie to the Pi when you remove the ground jumper. A wiring fault or a spike on a long cable stays on the field side. It costs a few more parts and a supply on the field side.
- A plain protected input is a series resistor, a clamp and a pull-up to 3.3 V. It is cheaper and smaller. It only takes dry contacts to ground, and any fault on the cable reaches the expander through the clamp.

Door contacts and motion sensors in a prop often run on 12 V and sit on long cables. The optocoupler is the safer default. A dry contact still works: wire it between the `+V_S` terminal and the input.

| Ref | Part | Connection |
|---|---|---|
| U5, U6 | LTV-847 quad optocoupler, DIP-16 | Channels 0 to 3 and 4 to 7 |
| R60 to R67 | 2.2 kOhm or 1 kOhm by field voltage, 0.5 W | J4 `INn` to opto anode n |
| D10 to D17 | 1N4148, DO-35 | Across each opto LED, anode at the opto cathode |
| R70 to R77 | 47 kOhm | `X1.n` to `+3V3` |
| C10 | Retired, not on the board | Duplicated C6 on U2 VDD. The designator stays unused. |
| C11 | 100 nF | `+3V3` to `GND` at the R70 to R77 pull-ups |
| C40 to C47 | 10 nF, not fitted | `X1.n` to `GND`, optional filter |
| JP10 | 2-pin header with shunt | `IN_COM` to `GND`. Silkscreen "COM-GND". |
| F2 | Radial polyfuse, hold 200 mA or more, trip 400 mA or less, 60 V or more | `V_PROT` to `+V_S` |
| R78 | Retired, not on the board | Was a 100 Ohm series resistor in place of F2. The designator stays unused. |
| J4 | 10-way screw terminal, 3.5 mm pitch | `IN0` to `IN7`, `IN_COM`, `+V_S` |

Nets: each opto cathode goes to `IN_COM`. Each opto collector goes to `X1.n`, which is U2 pin Pn. Each opto emitter goes to `GND`. The LTV-847 pin order is anode and cathode pairs on pins 1 to 8, emitter and collector pairs on pins 9 to 16, in reverse order (typical, check).

Silkscreen on J4: `X1.0` to `X1.7`, `COM`, `+V`.

A signal on `INn`, positive against `IN_COM`, lights the opto LED. The transistor pulls `X1.n` low. So the expander reads **0 when the input is active**.

`+V_S` is `V_PROT` through F2. It powers sensors and dry contacts, and it stays live when the arm switch is off, so sensors work while outputs are disarmed.

Sensor supply load, worst case at 24 V:

- Eight inputs at their highest LED current. The supply is at most 24 V + 5 % = 25.2 V (assumed tolerance). D1 drops at least 0.35 V (typical, check). The LED drops at least 1.0 V (typical, check). Each input draws (25.2 - 0.35 - 1.0) / 2200 = 10.8 mA. Eight draw 87 mA.
- Powered sensors: 50 mA (assumed). A motion detector draws 10 to 25 mA (assumed, check the sensor). 50 mA covers two of them, or one with a small indicator lamp.
- Total: 87 + 50 = 137 mA.

F2 requirements:

- Hold at least 200 mA. A polyfuse holds less when warm, about 80 % at 50 C (typical, check the derating table). 137 mA / 0.8 = 171 mA, so 200 mA.
- Trip at most 400 mA.
- Rated 60 V or more, above D2's clamp voltage. See [section 4.1](#41-power).
- Resistance after a trip at most 8 Ohm, because the input stage counts its drop.
- Part family: radial PPTC resettable fuse. Example from memory, to verify: Bourns MF-R020 (200 mA hold, 400 mA trip, 60 V).

What happens in a sustained short from `+V_S` to `IN_COM` with JP10 fitted:

- First moment: the current is limited by the supply, F1, D1 and F2's own resistance. F2 alone allows at most 24 V / 1.8 Ohm = 13 A (1.8 Ohm minimum resistance, typical, check). A bench or plug-in supply limits it well below that. F1 may trip as well. Both reset.
- F2 heats and trips. At 1 A or more that takes well under a few seconds (typical, check the trip-time curve).
- Tripped: F2 holds a high resistance and dissipates about 0.5 W in its own body (typical, check). The current is then about 0.5 W / 24 V = 21 mA at 24 V and 0.5 W / 4.5 V = 0.11 A at 5 V. The power goes into F2, not into the cable or the board. It stays so for as long as the short lasts.
- At 5 V the short still trips F2: 4.5 V / 8 Ohm = 0.56 A, above the 400 mA trip.
- Remove the short. F2 cools and resets within a minute or so (typical, check).
- A partial short below 200 mA does not trip F2. F2 then dissipates at most 0.2 A x 0.2 A x 8 Ohm = 0.32 W. The heat sits in the fault, outside the board.

R78 is retired. A small series resistor is not a protection device: in a short it takes the full fault power. The old 100 Ohm part would have dissipated 24 V x 24 V / 100 Ohm = 5.76 W against its 0.5 W rating. F2 needs no series resistor.

Values to fit:

| Field voltage on `+V_S` | R60 to R67 | R70 to R77 |
|---|---|---|
| 5 V | 1 kOhm | 47 kOhm |
| 12 V | 2.2 kOhm | 47 kOhm |
| 24 V | 2.2 kOhm | 47 kOhm |

Mark the fitted input resistor on the board. Never put 24 V on 1 kOhm inputs: (25.2 - 0.35 - 1.0) / 1000 = 23.9 mA, and 23.9 mA x 23.9 V = 0.57 W, above the 0.5 W rating.

Figures used in the worst case:

| Figure | Value | Confidence |
|---|---|---|
| Supply tolerance | plus or minus 5 % | assumed |
| D1 drop at under 0.2 A | 0.35 V to 0.5 V | typical, check |
| F2 resistance after a trip | 8 Ohm at most | assumed, a requirement on F2 |
| Sensor load sharing F2 | 50 mA | assumed |
| LED forward voltage | 1.0 V to 1.4 V | typical, check |
| LTV-847 minimum transfer ratio | 50 % at 5 mA LED current, 5 V collector voltage | typical, check |
| Derating below 5 mA LED current | x 0.5 | assumed |
| Derating for age and temperature | x 0.7 | assumed |
| `+3V3` highest | 3.3 V + 5 % = 3.47 V | assumed |
| Opto low level at these currents | 0.4 V at most | assumed. The data sheet gives about 0.2 V at 20 mA and 1 mA collector current (typical, check). |
| PCA9554 internal pull-up | 100 kOhm, 50 kOhm at least | typical, check; the minimum is assumed |
| PCA9554 input low threshold at 3.3 V | 0.3 x 3.3 = 0.99 V | typical, check |
| PCA9554 input high threshold at 3.3 V | 0.7 x 3.3 = 2.31 V | typical, check |
| PCA9554 input leakage | 1 uA | typical, check |
| Opto dark current | 0.1 uA | typical, check |

Worst-case transfer ratio: 50 % x 0.7 = 35 % at 5 mA or more. 50 % x 0.5 x 0.7 = 17.5 % below 5 mA.

Current the transistor must sink to hold `X1.n` at 0.4 V: through R70 to R77, (3.47 - 0.4) / 47 kOhm = 0.065 mA. Through the internal pull-up, (3.47 - 0.4) / 50 kOhm = 0.061 mA. Total 0.13 mA.

Lowest `+V_S`: supply at -5 %, minus 0.5 V in D1, minus the drop in F2. The drop is (50 mA + n x LED current) x 8 Ohm, with n the number of active inputs. LED current: (`+V_S` - 1.4 V) / R60.

| Field voltage | Active | Lowest `+V_S` | LED current | Collector current | Margin over 0.13 mA |
|---|---|---|---|---|---|
| 5 V, 1 kOhm | 1 | 4.75 - 0.5 - 52.4 mA x 8 Ohm = 3.83 V | (3.83 - 1.4) / 1000 = 2.43 mA | 2.43 x 0.175 = 0.43 mA | 3.3 |
| 5 V, 1 kOhm | 8 | 4.75 - 0.5 - 68.4 mA x 8 Ohm = 3.70 V | (3.70 - 1.4) / 1000 = 2.30 mA | 2.30 x 0.175 = 0.40 mA | 3.1 |
| 12 V, 2.2 kOhm | 1 | 11.4 - 0.5 - 54.1 mA x 8 Ohm = 10.47 V | (10.47 - 1.4) / 2200 = 4.12 mA | 4.12 x 0.175 = 0.72 mA | 5.5 |
| 12 V, 2.2 kOhm | 8 | 11.4 - 0.5 - 82.2 mA x 8 Ohm = 10.24 V | (10.24 - 1.4) / 2200 = 4.02 mA | 4.02 x 0.175 = 0.70 mA | 5.4 |
| 24 V, 2.2 kOhm | 1 | 22.8 - 0.5 - 59.3 mA x 8 Ohm = 21.83 V | (21.83 - 1.4) / 2200 = 9.28 mA | 9.28 x 0.35 = 3.25 mA | 25 |
| 24 V, 2.2 kOhm | 8 | 22.8 - 0.5 - 122.4 mA x 8 Ohm = 21.32 V | (21.32 - 1.4) / 2200 = 9.05 mA | 9.05 x 0.35 = 3.17 mA | 24 |

The margin is at least 3.1 at every voltage with all eight inputs active. The 2.2 kOhm parts at 5 V, with `+V_S` at its lowest of 3.78 V, would give (3.78 - 1.4) / 2200 = 1.1 mA and 1.1 x 0.175 = 0.19 mA, a margin of 1.5. That is why 5 V takes 1 kOhm.

Input resistor dissipation at the highest voltage. The supply is at +5 %, D1 drops 0.35 V and the LED 1.0 V:

| Field voltage | R60 to R67 | Highest current | Power |
|---|---|---|---|
| 5 V | 1 kOhm | (5.25 - 0.35 - 1.0) / 1000 = 3.90 mA | 3.90 mA x 3.90 V = 15 mW |
| 12 V | 2.2 kOhm | (12.6 - 0.35 - 1.0) / 2200 = 5.1 mA | 5.1 mA x 11.25 V = 58 mW |
| 24 V | 2.2 kOhm | (25.2 - 0.35 - 1.0) / 2200 = 10.8 mA | 10.8 mA x 23.85 V = 0.26 W |

At 24 V each resistor dissipates 0.26 W. That is why R60 to R67 are 0.5 W parts. 10.8 mA is well below the LED's 50 mA rating (typical, check).

Expander side:

- Low level: the transistor holds `X1.n` at 0.4 V or less (assumed). The input low threshold is 0.99 V. The margin is 0.59 V.
- High level: leakage of 1 uA plus 0.1 uA dark current in 47 kOhm drops 1.1 uA x 47 kOhm = 0.05 V. With `+3V3` at 3.3 V - 5 % = 3.14 V, `X1.n` sits at 3.09 V or more. The internal pull-up only raises it. The input high threshold is 2.31 V. The margin is 0.78 V.
- Noise: 47 kOhm in parallel with the internal pull-up is about 24 kOhm. The trace from the opto to U2 is short and on the board. If a long field cable couples noise across the opto, fit C40 to C47. 24 kOhm x 10 nF = 0.24 ms, still fast for a door contact.

Reverse voltage: the opto LED stands about 6 V reverse (typical, check). D10 to D17 clamp a reversed input to about 0.7 V.

Leave JP10 fitted when the sensors use `+V_S`. Remove it when the sensors have their own isolated supply and return on `IN_COM`.

### 4.9 Free-pin header

J7, 2x9 pin header, 2.54 mm. Each signal sits beside a ground.

| J7 pin | Net | J7 pin | Net |
|---|---|---|---|
| 1 | GPIO 4 | 2 | GND |
| 3 | GPIO 12 | 4 | GND |
| 5 | GPIO 13 | 6 | GND |
| 7 | GPIO 19 | 8 | GND |
| 9 | GPIO 20 | 10 | GND |
| 11 | GPIO 21 | 12 | GND |
| 13 | GPIO 16 | 14 | GND |
| 15 | GPIO 23 | 16 | GND |
| 17 | GPIO 24 | 18 | GND |

No resistors. Silkscreen: **"3.3 V LOGIC, NO LOAD"**. These pins feed a relay module input or a logic input, never a coil or a lamp.

The two knobs of the case plug into J7 pins 7, 8 and 13 to 18. See [section 4.12](#412-knobs).

GPIO 16, 19, 23 and 24 default to a pull-down at reset (typical, check: the BCM2835 pulls GPIO 9 to 27 down). GPIO 4 defaults to a pull-up at reset (typical, check: BCM2835 GPIO 0 to 8). A relay module with an active-high input on GPIO 4 can switch on during boot, before UOS configures the pin. Use GPIO 4 for active-low modules or for inputs.

### 4.10 HAT ID EEPROM

| Ref | Part | Connection |
|---|---|---|
| U7 | 24C32 class I2C EEPROM, SOIC-8, not fitted | SDA to ID_SD, header pin 27. SCL to ID_SC, header pin 28. A0 to A2 to `GND`. VCC `+3V3`. |
| C12 | 100 nF, not fitted | U7 VCC to `GND` |
| R80, R81 | 3.9 kOhm, not fitted | ID_SD and ID_SC to `+3V3`. Value from the Raspberry Pi HAT design guide (from memory, to verify). |
| R82 | 1 kOhm, not fitted | U7 WP to `+3V3`. Value from the HAT design guide (from memory, to verify). |
| JP11 | 2-pad solder jumper, open | WP to `GND` when closed, so writes are allowed. Open, R82 pulls WP high and the chip stays write-protected. |

The software does not use this EEPROM. BOARD_SUPPORT.md, section "Pins", notes GPIO 0 and 1 as the ID EEPROM pins and the input example avoids them.

### 4.11 Test points

| Ref | Net |
|---|---|
| TP1 | `+3V3` |
| TP2 | `+5V` |
| TP3 | `GND`, a loop for a probe clip |
| TP4 | `I2C_SDA` |
| TP5 | `I2C_SCL` |
| TP6 | `V_PROT` |
| TP7 | `V_SW` |
| TP8 | `SQW`. Fit R4 to probe it: SQW is open drain (from memory, to verify), so TP8 floats without R4. |

### 4.12 Knobs

The terminal has two knobs beside its screen. The volume knob sets the volume and the brightness knob sets the screen brightness. BOARD_SUPPORT.md, section "Terminal knobs", fixes their pins.

Choice: two rotary encoders in the case, beside the screen, each on a short cable to J7. The board gains no part and no copper.

Why: J7 already carries the four pins, each beside a ground. The case decides where a knob sits, not the board.

Rejected:

- Encoders soldered to the board. That fixes their place before the case exists, on a board whose parts do not fit its outline yet.
- A knob behind an expander. BOARD_SUPPORT.md puts encoders on the SoC's own pins "because the tick samples those at 100 Hz, which an encoder needs", and says that a read of the expander every 20 ms "is too slow for an encoder".
- Potentiometers. The Pi has no analogue input, and a converter chip would need a driver.

#### The four lines

| Knob | Signal | GPIO | J1 pin | J7 pin | Ground beside it |
|---|---|---|---|---|---|
| Volume knob | A | 23 | 16 | 15 | J7 pin 16 |
| Volume knob | B | 24 | 18 | 17 | J7 pin 18 |
| Brightness knob | A | 16 | 36 | 13 | J7 pin 14 |
| Brightness knob | B | 19 | 35 | 7 | J7 pin 8 |

#### What sits at each knob

J7 has no resistor. So each of the four lines gets the circuit of the Pip-Boy board at the knob end of the cable, on the part's lugs or on a strip of board:

1. The wire from J7.
2. A 10 nF capacitor from that wire to ground.
3. 1 kOhm in series to the encoder's A or B pin.

The encoder's common pin goes to ground. So the capacitor sits on the Pi side of the resistor, as on the Pip-Boy board. Two knobs take four resistors and four capacitors. They are parts of the knob, not of this board, and they stay out of [section 6](#6-bill-of-materials).

| Part | Value | Per knob | Place |
|---|---|---|---|
| Series resistor | 1 kOhm | 2 | Between the capacitor and the encoder's A or B pin |
| Capacitor | 10 nF, ceramic | 2 | From the wire of J7 to ground |

#### The plugs

- The volume knob takes one 2x2 plug on J7 pins 15 to 18.
- The brightness knob takes two 1x2 plugs, one on pins 13 and 14 and one on pins 7 and 8, because its two pins are not neighbours on J7.

#### Pull-ups and filter

Pull-ups: the Pi's internal ones, about 50 kOhm (typical, check). The input backend turns them on, and each contact ties its line to ground (BOARD_SUPPORT.md). A closed contact reads 3.3 V x 1 / (50 + 1) = 0.065 V.

Filter, with the sums of the Pip-Boy spec for the same values:

- A release recharges the capacitor through the pull-up: 50 kOhm x 10 nF = 0.5 ms.
- A press discharges it through 1 kOhm: 1 kOhm x 10 nF = 10 us.
- The filter masks bounce that opens the contact for less than about 0.4 ms. Longer bounce passes.

#### Speed limit

The input backend samples the dials on the tick at 100 Hz, so each A or B state must last at least 10 ms. The library's test enforces 15 ms per state: 16.7 detents per second with equal states and 11.1 with the rest 3 times longer (input.md, "Dial speed"). Those are QEMU numbers. The states of a real encoder are not equal in length (assumed). Take about 11 detents per second as the safe limit of each knob.

#### The part

| Knob | Kind of part | What it must have |
|---|---|---|
| Volume knob, brightness knob | Rotary encoder, endless, with a threaded bush for a panel | One full quadrature cycle per detent, so 4 transitions per detent, for both knobs. `input_gpio_add_dial()` takes 1, 2 or 4. `examples/input` uses 4, as do the Pip-Boy encoders, and a stage of the terminal chain passes 4 for both knobs. A part with 1 or 2 transitions per detent does not suit. Example: Bourns PEC11R-4215F-S0024, 24 detents, 24 pulses per turn, so one full cycle and 4 transitions per detent, with a push switch (from memory, to verify). |

It is the example part of the Pip-Boy spec. Its push stays unwired, as BOARD_SUPPORT.md says. No part is chosen for good and none is bought.

#### What the software does

From BOARD_SUPPORT.md, section "Terminal knobs":

- The library reads no knob by itself. A stage of the terminal chain adds the two dials only when its configuration turns the knobs on.
- The volume knob is dial 0 and the brightness knob is dial 1.
- Nothing is validated on hardware.

The brightness is a level of the console in software, set with `console_set_brightness()` (RobCo-Core `docs/guide/API.md`). No UOS doc names the knobs yet.

#### Volume

RV1 stays on the board. It is the trim that sets how loud full volume is. The knob does not replace it.

#### Sharing the pins

At reset the four pins have pull-downs, so the lines read low until a stage turns the pull-ups on. UOS `dev.md` lists the four pins among its free device pins. A terminal with knobs gives none of the four to a device.

#### Protection

The resistor sits at the knob, so it does not protect the Pi's pin from a fault on the cable between J7 and the knob. J7 carries no supply pin, so a pinched cable can reach only ground, which a closed contact does anyway. Keep the cable inside the case.

## 5. Power-on safety analysis

Goal: an output stays off from power-up until the software turns it on. A door must not unlock when the terminal reboots. Two barriers do this: the pull-down at each driver input, and the arm switch on the load rail.

PCA9554 register defaults (typical, check): input port read-only; output port `0xFF`; polarity `0x00`; configuration `0xFF`, all pins inputs. Each pin has a pull-up of about 100 kOhm.

### 5.1 Power-up to the first software write

| Step | State | Load |
|---|---|---|
| 1. Supply on, Pi off | `+3V3` absent. U1 unpowered. `X0.n` at 0 V through RN1. GPIO 25 unpowered, R23 holds Q2 off, Q1 off, `V_SW` dead. | Off, twice over |
| 2. Pi powers up, firmware runs | U1 powers on with every pin an input. The 100 kOhm pull-up against 10 kOhm gives 0.30 V on `X0.n`. GPIO 25 is an input with a pull-down. Q1 off. | Off, twice over |
| 3. RobCo-Core starts, before UOS devices | No code touches U1 or GPIO 25. The library muxes only the pins a driver asks for (BOARD_SUPPORT.md, section "Pins": "It never touches a pin you do not use."). | Off |
| 4. Expander driver starts | It must write the output register to `0x00` first, then the configuration register to `0x00`. If it wrote configuration first, every pin would drive the default `0xFF` and turn every ULN2803A channel on. The arm switch is still off, so no load moves even then. | Off |
| 5. UOS boot operations | `dv_boot_ops()` gives one operation per device, at the level of its `initial` state (UOS `dev.md`, section "Boot"). With `initial = off`, outputs stay off. | Off |
| 6. UOS configures the ARM device | GPIO 25 goes high, Q1 turns on, `V_SW` comes up. Every channel is already off. | Off |
| 7. First command | A user command turns a channel on. | On by command only |

### 5.2 Software crash

The expander holds its last written state. A crash does not reset it. GPIO 25 also holds its last level. So a crash leaves every output as it was, including a door strike that was on.

Mitigations:

- Configure door strikes and locks with `pulse_ms` (UOS `dev.md`, section "Pulse rule"). Then "on" lasts a bounded time while the software runs. A crash in the middle of a pulse still leaves it on. This is a residual risk.
- Use fail-secure strikes, which lock when unpowered, for doors that must stay shut. Then any loss of `V_SW` locks the door.
- A hardware watchdog that resets the Pi would also cut the arm switch through step 8 below. Whether RobCo-Core arms the watchdog is not covered here. See the open questions.

### 5.3 Reboot or reset

| Step | State | Load |
|---|---|---|
| 8. Pi resets | The SoC resets its GPIO block: GPIO 25 returns to input with a pull-down (typical, check for a watchdog reset). Q2 off, Q1 off, `V_SW` dead. | Off |
| 9. Expander during the reboot | U1 keeps `+3V3`, so it keeps its old output state. Channels that were on still pull their outputs low, but `V_SW` is dead, so no current flows. | Off |
| 10. Software restarts | Steps 4 to 6 repeat: write off, configure outputs, then arm. | Off until step 6 |

Without the arm switch, step 9 would leave a door strike powered through the whole reboot. That is the reason for Q1.

Residual risks: Q1 failing short; JP8 left fitted; a load wired to `V_PROT` or the Pi 5 V instead of `V_SW`; a load wired to the free-pin header against its marking.

## 6. Bill of materials

"example" marks one manufacturer part number that fits. Buy any equivalent. Rows without a number list a generic description only.

| Designator | Qty | Value or part number | Package | Notes |
|---|---|---|---|---|
| U1, U2 | 2 | PCA9554, example TI PCA9554DW | SOIC-16 | 1.27 mm pitch, hand-solderable. Check the DIP option. |
| U3 | 1 | DS1338, 3.3 V grade, example DS1338Z-33+ | SOIC-8 | Check the suffix |
| U4 | 1 | ULN2803A, example Toshiba ULN2803APG | DIP-18 | |
| U5, U6 | 2 | Quad optocoupler, example Lite-On LTV-847 | DIP-16 | |
| U7 | 1 | 24C32 class EEPROM | SOIC-8 | Not fitted |
| M1 | 1 | PAM8302A mono class-D breakout module | 5 pins and 2 output pads | Check the module pinout and geometry |
| Q1 | 1 | P-channel MOSFET, 60 V or more, threshold 2.5 V or less, Rds(on) 0.1 Ohm or less at -4.5 V | TO-220 | See section 4.4. Example from memory, to verify: Vishay SQP50P06-15L |
| Q2 | 1 | 2N5551, NPN, 160 V | TO-92 | MPSA06, 80 V, also fits. Check the pin order. |
| D1, D4 | 2 | SB360, 3 A 60 V Schottky | DO-201AD | Any 3 A 60 V Schottky in DO-201AD |
| D2 | 1 | TVS 600 W, about 26 V standoff, unidirectional | DO-15 | Check the standoff |
| D3 | 1 | 12 V zener, 500 mW | DO-35 | |
| D10 to D17 | 8 | 1N4148 | DO-35 | |
| LED0 to LED7 | 8 | Red, 3 mm, high efficiency | THT | |
| LED8 | 1 | Green, 3 mm | THT | Armed indicator |
| F1 | 1 | Polyfuse, 1.1 A hold, 60 V or more, example Littelfuse RXEF110 | Radial | Example from memory, to verify. Bourns MF-R110 is rated 30 V: do not use it. |
| F2 | 1 | Polyfuse, 200 mA hold or more, 400 mA trip or less, 60 V or more, example Bourns MF-R020 | Radial | Example from memory, to verify |
| Y1 | 1 | 32.768 kHz, 6 pF load | Cylindrical THT | Check the load capacitance |
| BT1 | 1 | CR2032 holder | THT | Cell not included |
| RN1 | 1 | 10 kOhm x 8, bussed | SIP-9 | Pin 1 common |
| R1, R2, R4 | 3 | 4.7 kOhm, 4.7 kOhm, 10 kOhm | Axial | Not fitted |
| R3 | 1 | 10 kOhm | Axial | |
| R70 to R77 | 8 | 47 kOhm | Axial | Input pull-ups |
| R10 to R17, R24 | 9 | 1.5 kOhm, 4.7 kOhm or 10 kOhm by load supply | Axial | See section 4.3 |
| R20 | 1 | 100 kOhm | Axial | |
| R21 | 1 | 1 kOhm | Axial | |
| R22 | 1 | 4.7 kOhm | Axial | |
| R23 | 1 | 100 kOhm | Axial | |
| R30 | 1 | 270 Ohm | Axial | |
| R31, R32 | 2 | 1 kOhm | Axial | |
| R40 to R45 | 6 | 1 kOhm | Axial | R46 to R48 retired |
| R50 to R55 | 6 | 10 kOhm | Axial | Not fitted. R56 to R58 retired. |
| R59 | 1 | 100 Ohm | Axial | J5 pin 9 limit |
| R60 to R67 | 8 | 2.2 kOhm, 0.5 W, or 1 kOhm, 0.5 W for a 5 V field supply | Axial | See section 4.8 |
| R80, R81 | 2 | 3.9 kOhm | Axial | Not fitted. HAT design guide, to verify. |
| R82 | 1 | 1 kOhm | Axial | Not fitted. WP pull-up. |
| RV1 | 1 | 10 kOhm trimmer | THT | |
| C1, C9 | 2 | 100 uF 50 V electrolytic | Radial | 8 mm footprint, check the part's diameter |
| C2, C5 to C8, C11, C12, C32 | 8 | 100 nF X7R 50 V | THT | C12 not fitted, so 7 fitted. C10 retired. |
| C3 | 1 | 10 uF 10 V ceramic | THT | |
| C4 | 1 | 47 uF 10 V electrolytic | Radial | |
| C13 | 1 | 47 nF X7R 50 V | THT | Not fitted. 10 nF to 47 nF if arming dips the supply. |
| C30 | 1 | 33 nF film or C0G | THT | |
| C31 | 1 | 10 uF 16 V | Radial | |
| C40 to C47 | 8 | 10 nF | THT | Not fitted |
| J1 | 1 | 2x20 female header, 2.54 mm, tall stacking type if needed | THT | Pi header |
| J2 | 1 | 2-way screw terminal, 3.5 mm | THT | Load supply |
| J3 | 1 | 10-way screw terminal, 3.5 mm | THT | Outputs, or 2-way plus 8-way |
| J4 | 1 | 10-way screw terminal, 3.5 mm | THT | Inputs |
| J5 | 1 | 1x9 pin header | THT | Buttons |
| J6 | 1 | 1x6 pin header | THT | Serial |
| J7 | 1 | 2x9 pin header | THT | Free pins |
| J8 | 1 | 2-way screw terminal | THT | Speaker |
| J9 | 1 | 1x2 pin header | THT | Expander INT |
| J10 | 1 | 3.5 mm stereo jack | THT | Audio from the Pi's jack |
| JP1, JP9 | 2 | 1x3 pin header with shunt | THT | |
| JP8, JP10 | 2 | 1x2 pin header, shunt on JP10 only | THT | |
| JP2 to JP7, JP11, JP12 | 8 | Solder jumper | Pads | |
| TP1 to TP8 | 8 | Test point loop | THT | |
| H1 to H4 | 4 | M2.5 mounting hole | Hole | Not a part to buy. Positions from the HAT drawing. |

Fine-pitch parts: the PCA9554, the DS1338 and the 24C32 are SOIC, 1.27 mm pitch, which a hobbyist can solder with a fine tip. Do not choose their QFN or TSSOP versions. The PAM8302A chip is only small-package, so the board takes the module.

## 7. I2C address map and software mapping

| Address | Chip | Role | Driver |
|---|---|---|---|
| `0x20` | U1 PCA9554 | Outputs `X0.0` to `X0.7` | PCA9554 driver, in progress in RobCo-Core |
| `0x21` | U2 PCA9554 | Inputs `X1.0` to `X1.7` | PCA9554 driver, in progress |
| `0x68` | U3 DS1338 | Clock | `rtc.h`, `RTC_I2C_ADDR` |
| `0x50` | U7 24C32, not fitted, on the ID bus | HAT ID | Not used. Separate bus on GPIO 0 and 1. |

| Channel | Chip pin | Terminal | Logic for "on" |
|---|---|---|---|
| `X0.0` to `X0.7` | U1 P0 to P7 | J3 positions 1 to 8 | Pin high: load on |
| `X1.0` to `X1.7` | U2 P0 to P7 | J4 positions 1 to 8 | Pin low: input active |

Example `DEVICES.CFG`. The way to name an expander pin is **not final**. `gpio = X0.0` is a placeholder, pending the expander driver and a change to UOS `devcfg.c`. Today the `gpio` key takes only a BCM pin number (UOS `dev.md`, section "File format").

```
; Expander outputs first, so they are written off before the arm switch.
[device VAULT]
type = lock
gpio = X0.0        ; PLACEHOLDER, syntax pending
active = high      ; pin high turns the ULN2803A channel on
initial = off
pulse_ms = 2000
label = Vault door strike
privs = 2

[device VDOOR]
type = sensor
gpio = X1.0        ; PLACEHOLDER, syntax pending
active = low       ; the optocoupler pulls the pin low when the contact closes
label = Vault door contact

; Last: arm the load rail once every output is off.
[device ARM]
type = relay
gpio = 25
active = high
initial = on
label = Output arm
privs = 1
```

`active` per stage:

| Stage | `active` | Why |
|---|---|---|
| Outputs on expander 0 | `high` | The ULN2803A is not inverting. Pin high conducts. |
| Inputs on expander 1 | `low` | The optocoupler pulls the pin low when active. |
| ARM on GPIO 25 | `high` | Q2 turns Q1 on with a high level. |

Requirements on the software, pending:

- The expander driver writes the output register before the configuration register, every time it starts.
- UOS processes the ARM device after the expander devices. `dv_boot_ops()` gives one operation per device. That the order follows the file order is assumed, check.
- For a sensor, UOS sets a pull toward the inactive level (UOS `dev.md`, section "Boot"). On the expander there is no pull-down, only the 100 kOhm pull-up and R70 to R77. With `active = low` the pull-up is the inactive level, so this is consistent.
- `privs = 1` on ARM keeps it to `SYSTEM` (UOS `dev.md`, section "Commands per type"). An `OFF` on ARM is a manual "all outputs off".
- UOS reads at most 16 device sections. This board offers 16 expander lines, 9 free pins and the ARM line. Not all can be devices at once.

## 8. Layout guidance

Outline and header: 65 mm x 56 mm, 2x20 header on 2.54 mm pitch. Take the hole positions, the corner radii, the header position and the camera and display cut-outs from the official Raspberry Pi HAT mechanical drawing. Do not guess them.

Placement:

- Put J2, J3 and J4 on the long edge opposite the 40-pin header and on the short edge away from the Pi's USB and Ethernet ports. Check the Pi 3 port side against the drawing.
- At 3.5 mm pitch, 22 terminal positions need 77 mm of edge. Split them across two edges, or use pluggable terminal blocks. Check the fit early.
- Put U4, RN1 and the LEDs next to J3. Put U5, U6 and their resistors next to J4.
- Put Q1, D1, D2, D4, F1 and C1 next to J2. Put F2 next to J4.
- Put Y1 within 5 mm of U3 pins 1 and 2. No traces under Y1 or between Y1 and U3 on either layer. A ground pour under the crystal area connected only at U3 GND is common practice (typical, check the DS1338 layout note).
- Put BT1 away from U4, Q1, D1 and M1, which run warm.
- Put M1 and J8 away from the I2C lines and the crystal.
- Put J5, J6 and J7 along the header side, reachable with the HAT fitted.
- Put R60 to R67 at least 2 mm apart: each can dissipate 0.26 W at 24 V.

Trace widths, rule of thumb from IPC-2221 for outer layers, 1 oz copper, 10 C rise: I = 0.048 x dT^0.44 x A^0.725, A in square mils.

| Current | Cross-section | Width | Chosen width |
|---|---|---|---|
| 0.2 A per channel | (0.2 / (0.048 x 10^0.44))^(1/0.725) = 1.8 sq mil | 1.3 mil | 0.5 mm |
| 1 A rail | (1 / 0.1322)^1.379 = 16.3 sq mil | 11.8 mil = 0.30 mm | 1.0 mm |
| 2 A fault on the rail | (2 / 0.1322)^1.379 = 42.4 sq mil | 30.8 mil = 0.78 mm | 1.0 mm |

Here 0.048 x 10^0.44 = 0.048 x 2.754 = 0.1322, and 1 oz copper is 1.378 mil thick. Use 1.0 mm for `V_IN`, `V_FUSED`, `V_PROT`, `V_SW` and the load ground, 0.5 mm for `OUTn`, 0.25 mm for signals.

Ground strategy: one ground net. Route the load return from J3 and J2 to U4 pin 9 and D4 on a wide trace or pour on the bottom layer. Join that load ground to the logic ground pour at one point near J2. Keep load current out of the ground under U1, U2, U3 and the audio filter.

Creepage: the highest voltage is 24 V plus spikes clamped by D2. IPC-2221 asks for 0.1 mm between uncoated outer conductors up to 30 V (typical, check). Use 0.3 mm everywhere and 1 mm between the load nets and the logic nets as a margin for dirt and hand assembly.

Two layers are enough. Every part is through-hole or SOIC. Currents stay below 2 A. The I2C bus runs at 100 kHz or less (HARDWARE_VALIDATION.md, section "RTC module"). The only fast signal is the PWM audio, which the filter slows at once. A full ground pour on the bottom layer with signals mostly on top gives a good return path.

Silkscreen: channel names `X0.0` to `X0.7` and `X1.0` to `X1.7`, the supply range "5-24 V DC", "3.3 V ONLY" on J6, "3.3 V LOGIC, NO LOAD" on J7, "LOW VOLTAGE ONLY. NO MAINS." near J2 and J3, the jumper functions, and the board name with a version.

## 9. Bring-up

The bring-up and test checklist is in [BRINGUP.md](BRINGUP.md).

## 10. Open questions and risks

- PCA9554 output register default `0xFF` and configuration default `0xFF`: check the data sheet.
- PCA9554 pull-up value about 100 kOhm: check the minimum. A lower pull-up raises the 0.30 V at `X0.n`.
- PCA9554 pin order and address formula: check the data sheet.
- PCA9554 in DIP-16: check whether a through-hole version is still stocked.
- ULN2803A input on-voltage at 3.3 V drive: check; the 200 mA per-channel limit depends on it.
- ULN2803A package dissipation and derating: check; the 900 mA total depends on it.
- A non-inverting driver needs the "output register first" rule in the expander driver. An inverting stage would make both reset states safe at the cost of 8 more parts. Decide.
- The expander driver and its register write order are in progress in RobCo-Core: confirm the order.
- The `DEVICES.CFG` syntax for expander pins is pending in UOS. `gpio = X0.0` is a placeholder.
- The order of `dv_boot_ops()` against the file order: check, because ARM must come last.
- UOS reads at most 16 devices. This board offers more lines.
- GPIO 25 at reset and after a watchdog reset has a pull-down: check the BCM2835 to BCM2837 documents.
- Whether the Pi firmware touches GPIO 25 or GPIO 4 during boot: check.
- GPIO 4 has a pull-up at reset. The example `DEVICES.CFG` in UOS puts an `active = high` door on GPIO 4. A relay module there can switch on during boot. Raise it with UOS.
- Whether RobCo-Core or UOS arms the SoC watchdog after a crash: unknown.
- P-channel MOSFET for Q1: pick a part with a threshold of 2.5 V or less, specified at -4.5 V, Vgs max 20 V. The example SQP50P06-15L is from memory: check it. At a 5 V supply its Rds(on) is not guaranteed, see section 4.4.
- D2 standoff voltage against the highest supply you use: check.
- DS1338 crystal load 6 pF and no external capacitors: check.
- DS1338 3.3 V grade suffix: check.
- LTV-847 minimum transfer ratio 50 % at 5 mA: check. Derating x 0.5 below 5 mA and x 0.7 for age and temperature: assumed. Check the curve against LED current.
- Opto low level 0.4 V at most at the currents used: assumed. Check the saturation curve.
- PCA9554 input thresholds 0.3 and 0.7 x VDD, input leakage 1 uA, internal pull-up at least 50 kOhm: check.
- Supply tolerance plus or minus 5 % and D1 drop 0.3 V to 0.45 V at low current: check against the supply and the SB360 curve.
- LTV-847 pin order: check.
- PAM8302A module pinout and footprint: check the module you buy.
- PAM8302A chip package: check whether a hand-solderable version exists.
- F2 hold, trip, minimum resistance, tripped power and trip time: typical, check the data sheet of the part you buy.
- F1 and F2 example parts, RXEF110 and MF-R020, and their ratings: from memory, to verify.
- Q2 2N5551: 160 V collector to emitter, TO-92 pin order 1 emitter, 2 base, 3 collector, hFE 80 or more at 10 mA, saturation 0.15 V at 10 mA and 1 mA base: from memory, to verify.
- Sensor allowance on `+V_S`: 50 mA assumed. Larger sensors need their own supply with JP10 removed.
- F1 trip current near 2.2 A and Q1 safe operating area in a `V_SW` short: check.
- Pi 5 V budget for loads through JP1: 300 mA assumed. Check the Pi model's input fuse and supply.
- Terminal count against the 65 mm and 56 mm edges: check the fit.
- HAT EEPROM pull-ups 3.9 kOhm and WP pull-up 1 kOhm: from memory of the HAT design guide, check it.
- D2 clamp near 42 V at its rated pulse: from memory, check the part. C1, C9, D1, D4, Q1 and Q2 ratings rest on it.
- DS1338 VBAT grounded when no cell is used: from memory of the DS1307 family, check the DS1338 data sheet.
- Pi internal pull-up value about 50 kOhm: check.
- A door strike current above 200 mA needs an external relay or two paralleled channels.
- Mains loads: external rated relay modules only, in their own enclosure, wired by a qualified person.
- Holotape reader: the same SD slot as the Pip-Boy HAT, section 4.12 of its spec, is planned here for the terminal's holotape reader. Decide it with this board's shape.
- Knobs: whether the encoder bought gives one full cycle, 4 transitions, per detent. Its detent count and its pin order.
- Knobs: the direction of each knob. A knob that counts the wrong way gets its A and B swapped at its plug.
- Knobs: bounce on a real contact. A dial line has no debouncer, only the 10 nF.
- Knobs: how fast a hand can turn a knob before the 100 Hz sampling loses a step.
- Knobs: whether 10 nF suits the encoder bought.
- Brightness knob line B, GPIO 19: HARDWARE_VALIDATION.md says that "no image of the library reads a dial on these pins".
- The terminal keyboard needs `+3V3`, `GND`, `I2C_SDA` and `I2C_SCL` on a header. This board has none. The keyboard's scanner answers at `0x34`, clear of the three addresses of section 7.
- A later schematic change may give the knobs their own header, with the resistors and capacitors on the board. Decide it once a breadboard has shown the circuit.
