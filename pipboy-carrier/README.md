# Pip-Boy carrier board (MYC-Y6ULX-V2)

Status: proposal. Schematic drawn, ERC clean, netlist checked, `120 x 52 mm` PCB placed and rendered in 3D, not routed. Nobody has built, soldered or measured it. No part of the RobCo software suite runs on this module yet.

This is the Gen-2 carrier board for the forearm Pip-Boy. It replaces the Raspberry Pi Zero and HAT stack of `pipboy-hat/` with one board. It hosts the MYIR MYC-Y6ULX-V2 System-on-Module: NXP i.MX 6ULL Cortex-A7, 37 x 39 mm, 140 castellated pads, eMMC variant.

## Differences from `pipboy-hat/`

- SNVS off and wake (P6). USB-C 5 V input and a 1S LiPo charger with power path (`BQ24075RGT`). An `MCP1700T-3302E/TT` 3.3 V LDO and an optional CR1220 coin cell OR through `D3` (`BAT54C`) onto the always-on `VDD_BAT` rail, sitting near 3.1 V. A synchronous 3.3 V buck-boost (`TPS63001`) is gated by `PMIC_ON_REQ`. The board needs no DS1338 clock.
- Parallel RGB display. 16-bit RGB565 from the SOM's eLCDIF through a 40-pin 0.5 mm ZIF FPC connector (`Hirose FH12-40S-0.5SH`). A constant-current LED boost (`TPS61165DBV`) drives the backlight with PWM.
- I2S audio and FM radio (P3, P5). A `MAX98357A` class-D speaker amp (`U7`, `J6`) on `SAI1 TX`. A `Si4735-D60-GU` AM/FM/SW/RDS tuner (`U8`, I2C address `0x11`, `Y1` 32.768 kHz oscillator, `J14` u.FL antenna jack) sends I2S audio into `SAI1_RX_DATA` (`I2S_DIN`).
- Wrist flashlight driver. PWM on `PWM7_OUT` (`CSI_VSYNC`) drives an `AO3400A` low-side MOSFET (`Q8`) and an `18 Ohm` 1206 0.5 W ballast (`R113`) from `VSYS` to a 2-pin JST-PH LED header (`J15`). It draws `< 1 uA` in SNVS off.
- Holotape deck and cartridges. The board is `120 x 52 mm`, for a narrow forearm. The SOM is rotated (`39 x 37 mm`), the 40-pin display FPC (`J2`) stands vertical, and an 18-pin 0.5 mm FFC link (`J7`) carries 4-bit `USDHC1`. A `TXS0108EPW` isolator with `Ioff` and a soft-start `SD_3V3` switch sit in front of the link. It goes to the [`pipboy-holotape`](../pipboy-holotape/README.md) deck, `50 x 44 mm`, a motorized pogo-pin deck behind a hinged door. The deck mates face to face with passive [`pipboy-cartridge`](../pipboy-cartridge/README.md) boards, `44 x 35.5 mm` T-shaped microSD adapters with ENIG gold pads.
- All 7 controls on SOM GPIOs. The TCA9554 I2C expander is gone. The case headers stay the same (`J5`, `J8` to `J12`), so the cuff wiring still fits.
- eMMC boot and USB OTG1 rescue (P2). Pip-OS will boot from the SOM's eMMC once it is ported to the i.MX 6ULL. A 2-way boot DIP switch (`SW1`) selects the NXP Serial Downloader mode over the same USB-C port.

## Documents

- The spec, with the pad table, power budget, BOM, layout guidance and open items: [spec/SPEC.md](spec/SPEC.md)
- The pad map of the 140 pads of `U1`: [spec/pins.yaml](spec/pins.yaml). The pad table in the spec is generated from it.
- The bring-up checklist, in stages: [spec/BRINGUP.md](spec/BRINGUP.md)

## Generate and check

```sh
tools/build.sh gen pipboy-carrier
tools/build.sh check pipboy-carrier
tools/build.sh docs pipboy-carrier
```
