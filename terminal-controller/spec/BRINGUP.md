# Terminal controller bring-up

> **This is a proposal.** Nobody has built or tested this board. This checklist has never run on a real board.

This checklist was section 10 of the board specification. See [SPEC.md](SPEC.md) for the circuit, the nets and the test points.

## Bring-up and test checklist

Do each step in order. Stop at the first failure. Use a bench supply with a current limit. Fit the CR2032 cell in BT1 before the first power-up, or close JP12 if you run without a cell. VBAT must not float.

| Step | Action | Expected result | Software |
|---|---|---|---|
| 1 | Visual check: polarity of D1 to D4, D10 to D17, C1, C4, C9, C31, the LEDs, U1 to U6 pin 1, the zener. No solder bridges on the SOIC parts. | All parts oriented as the silkscreen shows | None |
| 2 | No Pi. Resistance from `+3V3`, `+5V`, `V_PROT` to `GND`. | No short. Several kOhm or more. | None |
| 2a | No Pi. Continuity from J7 pins 7, 13, 15 and 17 to J1 pins 35, 36, 16 and 18. Continuity from J7 pins 8, 14, 16 and 18 to `GND`. Resistance from each signal pin of J7, the odd pins 1 to 17, to `GND` and to the next signal pin. | Each pair continuous. Each signal pin reads open to `GND` and to the next signal pin. The ground pins, the even pins 2 to 18, read continuity with each other. | None |
| 3 | No Pi. 12 V on J2 with JP1 at 1-2, limit 100 mA. | TP6 about 11.6 V. TP7 near 0 V. LED8 off. Current a few mA. | None |
| 4 | No Pi. Reverse the supply on J2. | No current. Nothing warms. | None |
| 5 | No Pi. Fit JP8 briefly. | TP7 follows TP6. LED8 on. Remove JP8. | None |
| 6 | No Pi. 12 V on J2, limit 1 A. Fit JP10. Connect a 120 Ohm, 5 W resistor from J4 `+V` to J4 `COM` for 5 minutes. | 12 V / 120 Ohm = 0.1 A, below F2's 200 mA hold. `+V` stays near 11.5 V. F2 does not trip. The resistor runs warm at 1.2 W. | None |
| 7 | Same set-up. Replace the resistor with 10 Ohm, 5 W, for 1 minute. | About 12 V / (10 + 2) Ohm = 1 A at first, with F2 near 2 Ohm (typical, check). F2 trips within seconds. The current then falls to tens of mA. Only F2 warms. TP6 stays near 11.5 V. Remove the resistor: `+V` returns within a minute. | None |
| 8 | Fit the Pi, no load supply. Boot the RTC example. | `@RC stage=rtc ev=scan found=0x20,0x21,0x68 errors=0` | `examples/rtc` |
| 9 | Same run. | `ev=rtc present=1`, `chip=0`. A new chip gives `RTC_ERR_HALTED` until set. | `examples/rtc`, HARDWARE_VALIDATION.md section "RTC module" |
| 10 | Power off the Pi for an hour with the cell fitted, then boot. | The time moved on by the hour | `examples/rtc` |
| 11 | Load supply on, 12 V. Pi running UOS with no expander devices. | All output LEDs off. LED8 off. | Pending: UOS on hardware |
| 12 | Drive GPIO 25 high through the ARM device. | LED8 on. Output LEDs still off. | `SHOW DEVICES` in UOS, ARM `ON` |
| 12a | JP1 at 2-3, Pi 5 V feeds the loads. Watch TP2, `+5V`, on an oscilloscope while you arm, as in step 12. | `+5V` stays above 4.75 V and the Pi does not reset. If it dips, fit C13, 10 nF to 47 nF, and repeat. | ARM `ON` in UOS |
| 12b | JP1 at 1-2, 4.75 V on J2. Connect a 10 Ohm, 5 W resistor from J3 `+V` to J2 `-`, about 0.42 A. Arm. Measure from TP6 to TP7, across Q1. | 0.1 V or less. More means Q1's Rds(on) at the 5 V gate drive is above 0.2 Ohm: see SPEC.md section 4.4. | ARM `ON` in UOS |
| 13 | A 12 V LED with a 1 kOhm resistor on each output in turn. Turn the channel on, then off. | Only that LED and the status LED light. | Pending: the expander driver and the `X0.n` syntax |
| 14 | Reboot the Pi with output 0 on. | LED8 goes off at reset. Output 0 load stays dark through the reboot. | Pending, as above |
| 15 | Each input: bridge `+V` to `INn`. | The expander reads that bit as 0. The device shows `TRIPPED`. | Pending: the expander driver. `SHOW DEVICES` in UOS. |
| 16 | 5 V on J2 at its lowest, 4.75 V, with R60 to R67 at 1 kOhm and JP10 fitted. Bridge `+V` to all eight inputs at once. | The expander reads `0x00`. Each `X1.n` measures 0.4 V or less. With no sensors on `+V_S`, J4 `+V` measures 4.75 - 0.5 - 21 mA x 8 Ohm = 4.08 V or more, with 8 x 2.68 mA = 21 mA in the inputs. | Pending: the expander driver |
| 17 | Audio on a Zero, JP9 on GPIO18. Set RV1 to its minimum first, then raise it. The filtered PWM can reach about 1.1 Vrms, more than the amplifier module takes without clipping at its gain (typical, check: module gain from memory, to verify). | Beep, arpeggio and tune on the speaker, without distortion. RV1 sets the volume. | `examples/audio`, keys `b`, `s`, `t` |
| 18 | Audio on a Pi 3, JP9 on the jack, cable from the Pi's jack to J10. | Same sounds | `examples/audio` |
| 19 | Each button. The board has no dial. | One press and one release per click. `ev=gpio status=active`. | `examples/input` |
| 19a | Each knob alone, not plugged in. An ohmmeter from the cable's signal wire to its ground wire, for each of the knob's two lines. Turn one detent at a time. | Each line closes to about 1 kOhm and opens again. | None |
| 19b | The volume knob on J7 pins 15 to 18. `examples/input` reads 4 transitions per detent, the number SPEC.md section 4.12 fixes for both knobs. | One dial event per detent on dial 0, positive for clockwise. Swap A and B at the plug if the sign is wrong. | `examples/input`, HARDWARE_VALIDATION.md row "Terminal volume knob" |
| 19c | The brightness knob on J7 pins 13, 14, 7 and 8. Turn it. | No image of the library reads a dial on these pins. `examples/input` reads GPIO 16 as its dial push, so a turn shows presses and releases of `dial_push`. That proves line A and its pull-up only. Line B on GPIO 19 stays untested. | `examples/input`, HARDWARE_VALIDATION.md row "Terminal brightness knob" |
| 19d | The volume knob turned steadily at about 11 detents per second, both ways, then slowly. | One step per detent, none in the wrong direction | `examples/input` |
| 19e | The knobs in the terminal's own software. | The volume knob sets the volume and the brightness knob the screen brightness. | Pending: no UOS doc names the knobs yet |
| 20 | Serial console on J6 with a 3.3 V FTDI cable at 115200 8N1. | `@RC` lines appear, typed keys reach the Pi | Every example |
