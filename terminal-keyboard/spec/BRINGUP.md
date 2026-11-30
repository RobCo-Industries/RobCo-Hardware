# Terminal keyboard bring-up

> **This is a proposal.** Nobody has built or tested this board. This checklist has never run on a real board.

See [SPEC.md](SPEC.md) for the circuit and the nets, and [keys.yaml](keys.yaml) for the row and column of each key. The steps with the Pi follow the section "Matrix keyboard" of HARDWARE_VALIDATION.md in RobCo-Core, on the board's own keys. Each expected line comes from that section and from `examples/kbd/main.c`. Every line of `examples/kbd` starts with `@RC stage=kbd`.

Do each step in order. Stop at the first failure. Use a bench supply with a current limit.

## Before power

| Step | Action | Expected result | Software |
|---|---|---|---|
| 1 | Visual check. The band of every diode, D1 to D77, toward the column side. LED1, the module's sockets and J1 pin 1 the right way round. No solder bridges. | All parts oriented as the silkscreen shows | None |
| 2 | No module fitted. Resistance from `+3V3` to `GND`. | No short. Several kOhm or more. | None |
| 3 | No module fitted. Each of the 65 keys with a diode tester, by `keys.yaml`: the red lead on the key's row pin of the module socket, the black lead on its column pin. Press the key, release it, then swap the leads and do it again. | Pressed, a diode's forward drop. Released, open. With the leads swapped, open, pressed or not. | None |

## First power

| Step | Action | Expected result | Software |
|---|---|---|---|
| 4 | No module, no Pi. 3.3 V from a bench supply on J1, pins 2 and 1, with a limit of 20 mA. A wire from the socket pin of column 9 to `GND`. | The lamp lights at about 2 mA. It goes dark when the wire comes off. | None |
| 5 | The module fitted, no Pi. The same supply. | Note the current. SDA and SCL read near 3.3 V. The lamp is dark. | None |

## With the Pi

Wire J1 to the Pi's header as SPEC.md section 4.6 says, and boot `examples/kbd`.

| Step | Action | Expected result | Software |
|---|---|---|---|
| 6 | Boot. | `ev=kbd i2c=0 attach=0 start=0 status=active` and a small `ms`, then `ev=ready`. `attach=-41` and `status=absent` mean nothing answered at `0x34`. | `examples/kbd`, row "Chip answers" |
| 7 | The same boot. | `attach=0` proves the register read with a STOP: the attach reads each of its 18 registers back. `attach=-43` means a register did not read back as written. Then the chip does not keep its register pointer across the STOP. Write that down. | `examples/kbd`, row "Register read with a STOP" |
| 8 | Tap the keys 1 to 4, `` ` ~ ``, `1 !`, `2 @` and `3 #`, on row 0 and columns 0 to 3. | One `type=char src=kbd` line per tap, codes 96, 49, 50 and 51, and no line at the release | `examples/kbd`, row "One key" |
| 9 | Tap `BACK`, key 45, on row 4 and column 4. | `code=back value=1`, then `code=back value=0`, per tap | `examples/kbd`, row "Press and release" |
| 10 | Hold `BACK` for two seconds. Then hold `1 !` for two seconds. | For `BACK`: `value=1`, then `value=2` lines from about half a second on, then `value=0`. For `1 !`: one line. | `examples/kbd`, row "Repeat" |
| 11 | 50 fast taps on `BACK`. | 50 lines with `value=1` and 50 with `value=0` | `examples/kbd`, row "Bounce" |
| 12 | Tap `LOCK`, key 21, on row 2 and column 0. With the lamp lit, tap `A`, key 22. Tap `LOCK` again. | The lamp lights at the first tap of `LOCK` and goes dark at the second. No event line comes for a tap of `LOCK`. With the lamp lit, `A` gives code 65. | `examples/kbd`, row "Lamp" |
| 13 | Hold `BACK`. Pull the SDA wire of J1 pin 3. Put it back. | One `code=back value=3` within a second of the pull. After the wire is back, keys type again within about two seconds. The held key stays silent until it is pressed again. A lamp that was lit lights again. | `examples/kbd`, row "Lost and found" |
| 14 | Hold one key. Restart the Pi in a way that keeps the board powered. | No event line for the held key after the restart, and none at its release. A new press types. | `examples/kbd`, row "Handoff" |
| 15 | Tap each of the 65 keys, by `keys.yaml`. Compare each line with the table "The terminal's layout" of kbd.md in RobCo-Core. | Each key gives the code of its plain column. `SHIFT`, `CTRL`, `ALT` and `LOCK` print no line by themselves. | `examples/kbd` |
| 16 | Hold `Q`, `W` and `A`, the keys 12, 13 and 22, on rows 1 and 2 and columns 1 and 2. | Codes 113, 119 and 97. No 115: no `s` appears. | `examples/kbd`, rows "Ghost" and "Diodes" |
| 17 | Hold one key. Watch its row pin at the module socket against `GND` with an oscilloscope. | Each time the chip pulls the row low through the held key, the low level is under 0.99 V. Between those times the row is high. A multimeter shows only the average of the two, so it cannot judge this step. | None |
| 18 | The terminal controller on the same bus. Boot `examples/rtc`, then `examples/kbd`. | `@RC stage=rtc ev=scan found=0x20,0x21,0x34,0x68 errors=0`. Then `ev=kbd ... status=active`. | `examples/rtc` and `examples/kbd`, row "Shared bus" |

The board cannot run the checklist's row "Ghost" as written: that row uses four switches without diodes, and every key here has its diode. Step 16 runs the row "Diodes" on the real matrix.
