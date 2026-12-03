# Pip-Boy carrier board (MYC-Y6ULX-V2)

## 1. Status and scope

> **This is a proposal.** Nobody has built, measured or tested this board, and no part of the RobCo software suite runs on this module yet (see section 8). Every electrical value below is a recommendation. Check each one against the current data sheet of the exact part you buy, and against MYIR's module documentation, before you order boards.

The board is the Gen-2 carrier for the forearm Pip-Boy. It hosts a MYIR MYC-Y6ULX-V2 System-on-Module: NXP i.MX 6ULL Cortex-A7, 37 x 39 mm, 140 castellated pads, eMMC variant `MYC-Y6ULY2-V2-4E512D-50-C` or `-I`. It carries:

- USB-C 5 V input with a 1S LiPo charger and power path (`BQ24075RGT`), NTC battery temperature sensing and a gated battery voltage ADC input.
- SNVS off and hardware wake with `PMIC_ON_REQ` and `ONOFF`. A 3.3 V `MCP1700T-3302E/TT` LDO and an optional CR1220 coin cell feed `VDD_BAT` through `D3`, giving about 3.1 V to keep the i.MX 6ULL's on-chip SNVS clock running.
- A 40-pin 0.5 mm ZIF FPC connector for a 16-bit RGB565 parallel display on the eLCDIF controller, with a PWM-dimmed constant-current LED boost backlight (`TPS61165DBV`).
- Full-duplex `SAI1` I2S audio. A mono class-D speaker amplifier (`U7` `MAX98357A`) on `SAI1 TX` runs from `VSYS`, with hardware shutdown on `AUDIO_SD`. An I2S AM/FM/SW/RDS tuner (`U8` `Si4735-D60-GU`) sits on `SAI1 RX` and `I2C1`, with the u.FL antenna jack `J14`.
- An 18-pin 0.5 mm FFC link (`J7`) on 4-bit `USDHC1` to the `pipboy-holotape` deck, `50 x 44 mm`, a motorized pogo-pin deck behind a hinged door. A soft-start P-MOSFET supply switch (`HOLO_PWR`) and a bidirectional bus isolator with `Ioff` (`TXS0108EPW`, `HOLO_BUS`) sit in front of it. The deck mates face to face with passive `pipboy-cartridge` boards, `44 x 35.5 mm` T-shaped microSD adapters with ENIG gold pads.
- Headers for the seven Pip-Boy cuff controls (`J5`, `J8` to `J12`), each on its own SOM GPIO, and a PWM wrist flashlight LED driver (`Q8` `AO3400A`, `J15`).
- A UART1 3.3 V debug console (`J4`), an I2C1 expansion header (`J13`), USB OTG1 serial downloader rescue over USB-C, and a 2-way boot-mode DIP switch (`SW1`).

Confidence marks used in this spec:

| Mark | Meaning |
|---|---|
| known | From NXP `IMX6ULLCEC` or `AN5345`, or the MYIR `MYC-Y6ULX` Pin List Ver 1.3 or overview. Still check it against the batch you buy. |
| typical, check | From memory of the usual data sheets (`BQ24075`, `TPS63001`, `TPS61165`, `MAX98357A`, `TXS0108E`, `MCP1700`). Confirm it before you order. |
| assumed | A design assumption or a mechanical estimate for the wrist, to measure during bring-up. |

## 2. System architecture

```mermaid
flowchart LR
    subgraph PWR["Power and SNVS"]
        USBC["J1 USB-C<br/>5 V + OTG1"]
        CHG["U2 BQ24075RGT<br/>1S LiPo + power path"]
        LIPO["J3 protected 1S LiPo<br/>with 10 kOhm NTC"]
        BUCK["U5 TPS63001<br/>gated +3V3 buck-boost"]
        SNVS["U3 MCP1700T-3302E/TT 3.3 V<br/>+ D3 + BT1 CR1220"]
    end
    SOM["U1 MYC-Y6ULX-V2<br/>i.MX 6ULL + eMMC"]
    DISP["J2 40-pin FPC<br/>16-bit RGB565 + U6 BL"]
    AUD["U7 MAX98357A amp -> J6<br/>U8 Si4735 FM I2S <- J14"]
    HOLO["J7 holotape FFC 18P<br/>U4 TXS0108E + Q4 switch<br/>-> pipboy-holotape pogo deck"]
    CTRL["J5, J8-J12 controls<br/>Q8 flashlight -> J15"]
    DBG["J4 UART1 console<br/>J13 I2C1 expansion"]

    USBC -- "VBUS_5V" --> CHG
    LIPO <--> CHG
    CHG -- "VSYS" --> BUCK
    CHG -- "VSYS" --> SNVS
    CHG -- "VSYS" --> AUD
    CHG -- "VSYS" --> CTRL
    SNVS -- "VDD_BAT" --> SOM
    BUCK -- "+3V3" --> SOM
    SOM -- "PMIC_ON_REQ" --> BUCK
    USBC <--> SOM
    SOM -- "eLCDIF + PWM1" --> DISP
    SOM <-- "Full-duplex SAI1 + I2C1" --> AUD
    SOM <--> HOLO
    CTRL <--> SOM
    SOM <--> DBG
```

### Design goals for the forearm

- Low and flat. All major parts are SMD (QFN, TSSOP, SOT-23, 0603). The display connects through a horizontal 0.5 mm ZIF FPC (`J2`). The SOM sits flat on the carrier, about 3.5 mm tall with its shield. The assembly fits inside a curved forearm cuff over a flat 1S LiPo pouch cell.
- Little heat on the skin. There is no linear 5 V to 3.3 V main regulator and no 5 V boost for audio. `U5` (`TPS63001`) is a synchronous buck-boost above 90 % efficiency. `U7` (`MAX98357A`) runs from `VSYS` at about 90 % class-D efficiency.
- Months of shelf life when off. `PMIC_ON_REQ` turns `+3V3` fully off. `U3` (`MCP1700T-3302E/TT`, 3.3 V, about 1.6 uA typical) feeds `VDD_BAT` at about 3.1 V through `D3`, while the i.MX 6ULL SNVS draws about 30 uA typical. The battery ADC divider is gated on the high side (`Q6`, `Q7`), so it draws no current when off.
- LiPo safety on the wrist. `J3` expects a protected 1S LiPo pack with a built-in 10 kOhm NTC thermistor, wired to `U2` `TS`. Charging pauses outside 0 C to 45 C.

## 3. The 140-pad SOM map

Every pad of `U1` (`MYC-Y6ULX-V2`, MYIR Pin List Ver 1.3) is listed below. Ten `CSI` pads, `CSI_DATA0..7`, `CSI_VSYNC` and `CSI_HSYNC` on pads 129 to 138, carry `SAI1` I2S audio, `Si4735` tuner control, holotape motor and LED control, and `FLASH_PWM`. The unused Ethernet, `SNVS_TAMPER`, `LCD_DATA16..23`, `JTAG`, `CSI_PIXCLK` and `CSI_MCLK` pads stay unconnected (`no_connect`). This keeps SNVS leakage low and avoids conflicts with the eMMC and boot straps. The shared table generator labels the second column "Pi function", which here lists the SOM pad function.

<!-- pin-table:start -->
<!-- Generated by tools/gen_pin_table.py from pins.yaml. Edit pins.yaml, not this table. -->

| Pin | Pi function | Net | Software use (source) | This board connects | Status |
|---|---|---|---|---|---|
| 1 | ONOFF (SNVS wake / forced off) | `PWR_ONOFF` | Power button hardware wake (Pip-Boy carrier) | D5 anode 1 (BAT54C) to J12 pin 3 power button | used |
| 2 | POR_B (10 kOhm pull-up on SOM) | `SOM_POR_B` | Hardware reset (MYC-Y6ULX-V2) | SW2 reset switch, C20 100 nF, TP11 | used |
| 3 | PMIC_ON_REQ (SNVS power enable) | `PMIC_ON_REQ` | Main 3.3 V buck-boost enable (MYC-Y6ULX-V2) | R10 1 kOhm to U5 TPS63001 EN, R11 1 MOhm to VDD_BAT, TP7 | used |
| 4 | BOOT_MODE0 (10 kOhm pull-up on SOM) | `BOOT_MODE0` | Boot mode bit 0 (low = internal boot) (MYC-Y6ULX-V2) | SW1 pos 1 via R20 1 kOhm to GND | used |
| 5 | BOOT_MODE1 (10 kOhm pull-up on SOM) | `BOOT_MODE1` | Boot mode bit 1 (low = serial downloader) (MYC-Y6ULX-V2) | SW1 pos 2 via R21 1 kOhm to GND | used |
| 6 | GND | `GND` | Ground | GND | used |
| 7 | SNVS_TAMPER8 | not connected | unused (none) | Not connected | free |
| 8 | SNVS_TAMPER7 | not connected | unused (none) | Not connected | free |
| 9 | SNVS_TAMPER6 | not connected | unused (none) | Not connected | free |
| 10 | SNVS_TAMPER5 | not connected | unused (none) | Not connected | free |
| 11 | SNVS_TAMPER4 | not connected | unused (none) | Not connected | free |
| 12 | SNVS_TAMPER3 | not connected | unused (none) | Not connected | free |
| 13 | SNVS_TAMPER2 | not connected | unused (none) | Not connected | free |
| 14 | SNVS_TAMPER1 | not connected | unused (none) | Not connected | free |
| 15 | SNVS_TAMPER0 | not connected | unused (none) | Not connected | free |
| 16 | GND | `GND` | Ground | GND | used |
| 17 | JTAG_TCK | not connected | unused (none) | Not connected | free |
| 18 | JTAG_TDI | not connected | unused (none) | Not connected | free |
| 19 | JTAG_NTRST | not connected | unused (none) | Not connected | free |
| 20 | JTAG_TMS | not connected | unused (none) | Not connected | free |
| 21 | JTAG_TDO | not connected | unused (none) | Not connected | free |
| 22 | JTAG_MOD | not connected | unused (none) | Not connected | free |
| 23 | GND | `GND` | Ground | GND | used |
| 24 | USB_OTG2_VBUS | not connected | unused (none) | Not connected | free |
| 25 | USB_OTG1_VBUS | `VBUS_5V` | USB-C VBUS detect (MYC-Y6ULX-V2) | Protected USB-C 5 V rail after F1 and D1 | used |
| 26 | GND | `GND` | Ground | GND | used |
| 27 | USB_OTG2_DP | not connected | unused (none) | Not connected | free |
| 28 | USB_OTG2_DN | not connected | unused (none) | Not connected | free |
| 29 | GND | `GND` | Ground | GND | used |
| 30 | USB_OTG1_DN | `USB_DN` | USB OTG1 D- (SDP rescue and sync) (MYC-Y6ULX-V2) | U9 USBLC6-2SC6 ESD to J1 USB-C D- | used |
| 31 | USB_OTG1_DP | `USB_DP` | USB OTG1 D+ (SDP rescue and sync) (MYC-Y6ULX-V2) | U9 USBLC6-2SC6 ESD to J1 USB-C D+ | used |
| 32 | GND | `GND` | Ground | GND | used |
| 33 | CLK1_N | not connected | unused (none) | Not connected | free |
| 34 | CLK1_P | not connected | unused (none) | Not connected | free |
| 35 | GND | `GND` | Ground | GND | used |
| 36 | GND | `GND` | Ground | GND | used |
| 37 | VDD_3V3 (3.3 V main SOM supply) | `+3V3` | Power | Main gated +3V3 rail from U5 TPS63001, C21-C23 decoupling | used |
| 38 | VDD_3V3 (3.3 V main SOM supply) | `+3V3` | Power | Joined to pad 37 on +3V3 | used |
| 39 | VDD_BAT (SNVS RTC backup supply) | `VDD_BAT` | Power | Always-on ~3.1 V after D3 BAT54C from U3 MCP1700T-3302E/TT 3.3 V LDO and optional BT1 CR1220 | used |
| 40 | GPIO1_IO00 / ADC1_IN0 | `VBAT_ADC` | Battery voltage ADC sense (Pip-Boy carrier) | Gated 100 kOhm / 100 kOhm divider R12, R13 via Q6, C14 | used |
| 41 | GPIO1_IO01 (ALT5) | `BAT_SENSE_EN` | Battery divider enable (Pip-Boy carrier) | Q7 MMBT3904 base via R14 to gate Q6 battery divider | used |
| 42 | GPIO1_IO02 / I2C1_SCL (ALT0) | `I2C1_SCL` | I2C1 SCL (Pip-Boy carrier) | J13 pin 4 expansion header, R70 2.2 kOhm pull-up, TP9 | used |
| 43 | GPIO1_IO03 / I2C1_SDA (ALT0) | `I2C1_SDA` | I2C1 SDA (Pip-Boy carrier) | J13 pin 3 expansion header, R71 2.2 kOhm pull-up, TP8 | used |
| 44 | GPIO1_IO04 (ALT5) | `CHG_STAT_N` | LiPo charger /CHG status (Pip-Boy carrier) | U2 BQ24075RGT pin 9 /CHG, R7 10 kOhm pull-up to +3V3 | used |
| 45 | GPIO1_IO05 (ALT5) | `PG_STAT_N` | USB power good /PGOOD status (Pip-Boy carrier) | U2 BQ24075RGT pin 7 /PGOOD, R8 10 kOhm pull-up to +3V3 | used |
| 46 | MDIO | not connected | unused (none) | Not connected | free |
| 47 | MDC | not connected | unused (none) | Not connected | free |
| 48 | GPIO1_IO08 / PWM1_OUT (ALT0) | `LCD_BL_PWM` | Display backlight PWM (Pip-Boy carrier) | U6 TPS61165DBV CTRL pin, R28 10 kOhm pull-down | used |
| 49 | GPIO1_IO09 (ALT5) | `BTN_PWR_SENS` | Power button software sense (Pip-Boy carrier) | D5 anode 2 (BAT54C) to J12 pin 3, R49 10 kOhm pull-up to +3V3 | used |
| 50 | GND | `GND` | Ground | GND | used |
| 51 | UART1_TXD (ALT0) | `UART_TX` | Debug console TXD (MYC-Y6ULX-V2) | J4 pin 5 via R72 470 Ohm | used |
| 52 | UART1_RXD (ALT0) | `UART_RX` | Debug console RXD (MYC-Y6ULX-V2) | J4 pin 4 via R73 470 Ohm | used |
| 53 | UART1_RTS / GPIO1_IO19 (ALT5) | `LIST_A` | List knob A (Pip-Boy controls) | J5 pin 1 via R40 1 kOhm, C40 10 nF, R80 10 kOhm pull-up | used |
| 54 | UART1_CTS / GPIO1_IO18 (ALT5) | `LIST_B` | List knob B (Pip-Boy controls) | J5 pin 3 via R41 1 kOhm, C41 10 nF, R81 10 kOhm pull-up | used |
| 55 | UART2_TXD / GPIO1_IO20 (ALT5) | `LIST_PUSH` | List knob Push (Pip-Boy controls) | J5 pin 4 via R48 1 kOhm, C48 10 nF, R82 10 kOhm pull-up | used |
| 56 | UART2_RXD / GPIO1_IO21 (ALT5) | `SUB_A` | Submenu wheel A (Pip-Boy controls) | J8 pin 1 via R42 1 kOhm, C42 10 nF, R83 10 kOhm pull-up | used |
| 57 | UART2_RTS / GPIO1_IO23 (ALT5) | `SUB_B` | Submenu wheel B (Pip-Boy controls) | J8 pin 3 via R43 1 kOhm, C43 10 nF, R84 10 kOhm pull-up | used |
| 58 | UART2_CTS / GPIO1_IO22 (ALT5) | `TUNE_A` | Radio tuner A (Pip-Boy controls) | J9 pin 1 via R44 1 kOhm, C44 10 nF, R85 10 kOhm pull-up | used |
| 59 | GND | `GND` | Ground | GND | used |
| 60 | UART3_TXD / GPIO1_IO24 (ALT5) | `TUNE_B` | Radio tuner B (Pip-Boy controls) | J9 pin 3 via R45 1 kOhm, C45 10 nF, R86 10 kOhm pull-up | used |
| 61 | UART3_RXD / GPIO1_IO25 (ALT5) | `VOL_A` | Volume wheel A (Pip-Boy controls) | J10 pin 1 via R46 1 kOhm, C46 10 nF, R87 10 kOhm pull-up | used |
| 62 | UART3_RTS / GPIO1_IO27 (ALT5) | `VOL_B` | Volume wheel B (Pip-Boy controls) | J10 pin 3 via R47 1 kOhm, C47 10 nF, R88 10 kOhm pull-up | used |
| 63 | UART3_CTS / GPIO1_IO26 (ALT5) | `MODE_0` | Mode selector Position 0, STAT (Pip-Boy controls) | J11 pin 2 via R90 1 kOhm, R95 10 kOhm pull-up | used |
| 64 | UART4_TXD / GPIO1_IO28 (ALT5) | `MODE_1` | Mode selector Position 1, INV (Pip-Boy controls) | J11 pin 3 via R91 1 kOhm, R96 10 kOhm pull-up | used |
| 65 | UART4_RXD / GPIO1_IO29 (ALT5) | `MODE_2` | Mode selector Position 2, DATA (Pip-Boy controls) | J11 pin 4 via R92 1 kOhm, R97 10 kOhm pull-up | used |
| 66 | UART5_TXD / GPIO1_IO30 (ALT5) | `MODE_3` | Mode selector Position 3, MAP (Pip-Boy controls) | J11 pin 5 via R93 1 kOhm, R98 10 kOhm pull-up | used |
| 67 | UART5_RXD / GPIO1_IO31 (ALT5) | `MODE_4` | Mode selector Position 4, RADIO (Pip-Boy controls) | J11 pin 6 via R94 1 kOhm, R99 10 kOhm pull-up | used |
| 68 | GND | `GND` | Ground | GND | used |
| 69 | ETH1_LED1 | not connected | unused (none) | Not connected | free |
| 70 | ETH1_LED2 | not connected | unused (none) | Not connected | free |
| 71 | GND | `GND` | Ground | GND | used |
| 72 | ETH1_TXN | not connected | unused (none) | Not connected | free |
| 73 | ETH1_TXP | not connected | unused (none) | Not connected | free |
| 74 | GND | `GND` | Ground | GND | used |
| 75 | ETH1_RXN | not connected | unused (none) | Not connected | free |
| 76 | ETH1_RXP | not connected | unused (none) | Not connected | free |
| 77 | GND | `GND` | Ground | GND | used |
| 78 | ENET2_TX_CLK / GPIO2_IO14 (ALT5) | `BTN_LIGHT` | Flashlight button (Pip-Boy controls) | J12 pin 2 via R100 1 kOhm, R101 10 kOhm pull-up | used |
| 79 | ENET2_RXD0 / GPIO2_IO08 (ALT5) | `HOLO_PWR` | Holotape slot power enable (Holotape slot) | Q5 base divider R65/R69 driving Q4 SD_3V3 switch, R64 10 kOhm pull-down | used |
| 80 | ENET2_CRS_DV / GPIO2_IO10 (ALT5) | `HOLO_BUS` | Holotape bus isolator OE (Holotape slot) | U4 TXS0108EPW OE pin, R63 10 kOhm pull-down | used |
| 81 | ENET2_RXER / GPIO2_IO15 (ALT5) | `HOLO_CD` | Holotape card detect (Holotape slot) | J7 18-pin FFC pin 12 (to pipboy-holotape SW1 -> J2 pogo pin 11), R58 10 kOhm pull-up to +3V3 | used |
| 82 | ENET2_RXD1 / GPIO2_IO09 (ALT5) | `HOLO_WP` | Holotape write protect (Holotape slot) | J7 18-pin FFC pin 13 (to pipboy-holotape J2 pogo pin 12), R59 10 kOhm pull-up to +3V3 | used |
| 83 | ENET2_TXEN / GPIO2_IO13 (ALT5) | `AUDIO_SD` | Audio amplifier shutdown / enable (Pip-Boy carrier) | U7 MAX98357A ~SD_MODE via R33 100 kOhm, R34 100 kOhm pull-down | used |
| 84 | ENET2_TXD1 | not connected | unused (none) | Not connected | free |
| 85 | ENET2_TXD0 | not connected | unused (none) | Not connected | free |
| 86 | GND | `GND` | Ground | GND | used |
| 87 | LCD_DATA0 (ALT0, RGB565 B0) | `LCD_DATA0` | Display Blue bit 0 (eLCDIF RGB565) | J2 40-pin FPC via RN1 33 Ohm | used |
| 88 | LCD_DATA1 (ALT0, RGB565 B1) | `LCD_DATA1` | Display Blue bit 1 (eLCDIF RGB565) | J2 40-pin FPC via RN1 33 Ohm | used |
| 89 | LCD_DATA2 (ALT0, RGB565 B2) | `LCD_DATA2` | Display Blue bit 2 (eLCDIF RGB565) | J2 40-pin FPC via RN1 33 Ohm | used |
| 90 | LCD_DATA3 (ALT0, RGB565 B3) | `LCD_DATA3` | Display Blue bit 3 (eLCDIF RGB565) | J2 40-pin FPC via RN1 33 Ohm | used |
| 91 | LCD_DATA4 (ALT0, RGB565 B4) | `LCD_DATA4` | Display Blue bit 4 (eLCDIF RGB565) | J2 40-pin FPC via RN2 33 Ohm | used |
| 92 | LCD_DATA5 (ALT0, RGB565 G0) | `LCD_DATA5` | Display Green bit 0 (eLCDIF RGB565) | J2 40-pin FPC via RN2 33 Ohm | used |
| 93 | LCD_DATA6 (ALT0, RGB565 G1) | `LCD_DATA6` | Display Green bit 1 (eLCDIF RGB565) | J2 40-pin FPC via RN2 33 Ohm | used |
| 94 | LCD_DATA7 (ALT0, RGB565 G2) | `LCD_DATA7` | Display Green bit 2 (eLCDIF RGB565) | J2 40-pin FPC via RN2 33 Ohm | used |
| 95 | GND | `GND` | Ground | GND | used |
| 96 | LCD_DATA8 (ALT0, RGB565 G3) | `LCD_DATA8` | Display Green bit 3 (eLCDIF RGB565) | J2 40-pin FPC via RN3 33 Ohm | used |
| 97 | LCD_DATA9 (ALT0, RGB565 G4) | `LCD_DATA9` | Display Green bit 4 (eLCDIF RGB565) | J2 40-pin FPC via RN3 33 Ohm | used |
| 98 | LCD_DATA10 (ALT0, RGB565 G5) | `LCD_DATA10` | Display Green bit 5 (eLCDIF RGB565) | J2 40-pin FPC via RN3 33 Ohm | used |
| 99 | LCD_DATA11 (ALT0, RGB565 R0) | `LCD_DATA11` | Display Red bit 0 (eLCDIF RGB565) | J2 40-pin FPC via RN3 33 Ohm | used |
| 100 | LCD_DATA12 (ALT0, RGB565 R1) | `LCD_DATA12` | Display Red bit 1 (eLCDIF RGB565) | J2 40-pin FPC via RN4 33 Ohm | used |
| 101 | LCD_DATA13 (ALT0, RGB565 R2) | `LCD_DATA13` | Display Red bit 2 (eLCDIF RGB565) | J2 40-pin FPC via RN4 33 Ohm | used |
| 102 | LCD_DATA14 (ALT0, RGB565 R3) | `LCD_DATA14` | Display Red bit 3 (eLCDIF RGB565) | J2 40-pin FPC via RN4 33 Ohm | used |
| 103 | LCD_DATA15 (ALT0, RGB565 R4) | `LCD_DATA15` | Display Red bit 4 (eLCDIF RGB565) | J2 40-pin FPC via RN4 33 Ohm | used |
| 104 | GND | `GND` | Ground | GND | used |
| 105 | LCD_DATA16 | not connected | unused (none) | Not connected | free |
| 106 | LCD_DATA17 | not connected | unused (none) | Not connected | free |
| 107 | LCD_DATA18 | not connected | unused (none) | Not connected | free |
| 108 | LCD_DATA19 | not connected | unused (none) | Not connected | free |
| 109 | LCD_DATA20 | not connected | unused (none) | Not connected | free |
| 110 | LCD_DATA21 | not connected | unused (none) | Not connected | free |
| 111 | LCD_DATA22 | not connected | unused (none) | Not connected | free |
| 112 | LCD_DATA23 | not connected | unused (none) | Not connected | free |
| 113 | GND | `GND` | Ground | GND | used |
| 114 | LCD_RESET (ALT0) | `LCD_RESET` | Display panel reset (eLCDIF RGB565) | J2 40-pin FPC pin 33, R26 10 kOhm pull-down | used |
| 115 | LCD_VSYNC (ALT0) | `LCD_VSYNC` | Display vertical sync (eLCDIF RGB565) | J2 40-pin FPC pin 35 via RN5 33 Ohm | used |
| 116 | LCD_HSYNC (ALT0) | `LCD_HSYNC` | Display horizontal sync (eLCDIF RGB565) | J2 40-pin FPC pin 34 via RN5 33 Ohm | used |
| 117 | LCD_DE (ALT0) | `LCD_DE` | Display data enable (eLCDIF RGB565) | J2 40-pin FPC pin 36 via RN5 33 Ohm | used |
| 118 | LCD_PCLK (ALT0) | `LCD_PCLK` | Display pixel clock (eLCDIF RGB565) | J2 40-pin FPC pin 32 via RN5 33 Ohm | used |
| 119 | NAND_DQS | not connected | unused (none) | Not connected | free |
| 120 | NAND_CE1 | not connected | unused (none) | Not connected | free |
| 121 | GND | `GND` | Ground | GND | used |
| 122 | SD1_DATA3 / USDHC1_DATA3 (ALT0) | `SD1_DATA3` | Holotape SD DAT3 (Holotape slot) | U4 TXS0108EPW A6 to J7 FFC pin 11 SD_DAT3 | used |
| 123 | SD1_DATA2 / USDHC1_DATA2 (ALT0) | `SD1_DATA2` | Holotape SD DAT2 (Holotape slot) | U4 TXS0108EPW A5 to J7 FFC pin 10 SD_DAT2 | used |
| 124 | SD1_DATA1 / USDHC1_DATA1 (ALT0) | `SD1_DATA1` | Holotape SD DAT1 (Holotape slot) | U4 TXS0108EPW A4 to J7 FFC pin 8 SD_DAT1 | used |
| 125 | SD1_DATA0 / USDHC1_DATA0 (ALT0) | `SD1_DATA0` | Holotape SD DAT0 (Holotape slot) | U4 TXS0108EPW A3 to J7 FFC pin 7 SD_DAT0 | used |
| 126 | SD1_CMD / USDHC1_CMD (ALT0) | `SD1_CMD` | Holotape SD CMD (Holotape slot) | U4 TXS0108EPW A2 to J7 FFC pin 6 SD_CMD | used |
| 127 | SD1_CLK / USDHC1_CLK (ALT0) | `SD1_CLK` | Holotape SD CLK (Holotape slot) | U4 TXS0108EPW A1 to J7 FFC pin 4 SD_CLK via R54 22 Ohm | used |
| 128 | GND | `GND` | Ground | GND | used |
| 129 | CSI_DATA7 / SAI1_TX_DATA (ALT6) | `I2S_DOUT` | I2S audio data out (Pip-Boy audio P5) | U7 MAX98357A DIN via R32 22 Ohm | used |
| 130 | CSI_DATA6 / SAI1_RX_DATA (ALT6) | `I2S_DIN` | I2S FM tuner audio in (Pip-Boy FM radio) | U8 Si4735-D60-GU DOUT via R105 22 Ohm | used |
| 131 | CSI_DATA5 / SAI1_TX_BCLK (ALT6) | `I2S_BCLK` | I2S audio bit clock (Pip-Boy audio P5) | U7 MAX98357A BCLK via R30 22 Ohm and U8 Si4735 DCLK via R107 22 Ohm | used |
| 132 | CSI_DATA4 / SAI1_TX_SYNC (ALT6) | `I2S_LRCLK` | I2S audio frame sync (Pip-Boy audio P5) | U7 MAX98357A LRCLK via R31 22 Ohm and U8 Si4735 DFS via R106 22 Ohm | used |
| 133 | CSI_DATA3 / GPIO4_IO24 (ALT5) | `HOLO_MOT_IN1` | Holotape reel motor IN1 (forward/PWM) (Pip-Boy holotape) | J7 18-pin FFC pin 16 -> pipboy-holotape U3 DRV8837 IN1 | used |
| 134 | CSI_DATA2 / GPIO4_IO23 (ALT5) | `FM_RST_N` | FM tuner active-low reset (Pip-Boy FM radio) | U8 Si4735-D60-GU ~RST, R108 10 kOhm pull-down | used |
| 135 | CSI_DATA1 / GPIO4_IO22 (ALT5) | `FM_INT_N` | FM tuner STC/RDS interrupt (Pip-Boy FM radio) | U8 Si4735-D60-GU GPO2/INT, R109 100 kOhm pull-down | used |
| 136 | CSI_DATA0 / GPIO4_IO21 (ALT5) | `HOLO_MOT_IN2` | Holotape reel motor IN2 (reverse/PWM) (Pip-Boy holotape) | J7 18-pin FFC pin 17 -> pipboy-holotape U3 DRV8837 IN2 | used |
| 137 | CSI_VSYNC / PWM7_OUT (ALT4) | `FLASH_PWM` | External wrist flashlight PWM (Pip-Boy flashlight) | Q8 AO3400A gate via R110 100 Ohm, R111 100 kOhm pull-down to J15 LED | used |
| 138 | CSI_HSYNC / GPIO4_IO20 (ALT5) | `HOLO_LED` | Holotape optical read-head LED (Pip-Boy holotape) | J7 18-pin FFC pin 18 -> pipboy-holotape D1 optical LED via R6 330 Ohm | used |
| 139 | CSI_PIXCLK | not connected | unused (none) | Not connected | free |
| 140 | CSI_MCLK | not connected | unused (none) | Not connected | free |

<!-- pin-table:end -->

## 4. Circuit blocks

### 4.1 Power input, 1S LiPo charger and SNVS rails (`power.kicad_sch`)

- USB-C input (`J1`, `F1`, `D1`, `U9`). A 16-pin USB 2.0 Type-C receptacle (`USB_C_Receptacle_USB2.0_16P`) works as a sink only, with 5.1 kOhm pull-downs (`R1`, `R2`) on `CC1` and `CC2`. A 1.5 A PTC polyfuse (`F1`) and a 5.8 V unidirectional TVS (`D1`) protect `VBUS_5V`. `U9` (`USBLC6-2SC6`) is a low-capacitance ESD clamp on `USB_DP` and `USB_DN`, which go to the SOM's `USB_OTG1` (pads 25, 30, 31).
- Power-path LiPo charger (`U2` `BQ24075RGT`). It takes 4.35 V to 6.4 V on `IN` (`VBUS_5V`). It switches `VSYS` (`OUT`, 3.0 V to 5.5 V) between USB and the 1S LiPo pack on `J3`, a 3-pin JST-PH: `1 VBAT`, `2 BAT_NTC`, `3 GND`. On battery, `VSYS` tracks the cell from 3.0 V to 4.2 V. On USB, `BQ24075` follows the input up to 5.5 V with or without a cell. `R4` (1.1 kOhm) sets the fast charge to about 800 mA (`ISET`). `R5` (1.18 kOhm) sets the input current limit to about 1.35 A (`ILIM`). `R6` (47 kOhm) sets the safety timer (`TMR`). `R3` (10 kOhm) allows bench tests without an NTC cell. Leave it unfitted with a 3-wire NTC pack. The open-drain `/CHG` and `/PGOOD` outputs pull up to gated `+3V3` only (`R7`, `R8`, 10 kOhm), so 5 V never back-feeds the unpowered 3.3 V SOM I/O.
- Always-on SNVS backup rail (`VDD_BAT`). `U3` (`MCP1700T-3302E/TT`, 3.3 V, 1.6 uA Iq, typical, check) regulates `VSYS` to `SNVS_LDO` at 3.3 V. `D3` (`BAT54C` dual Schottky) ORs it with an optional `BT1` CR1220 coin cell (`COIN_3V`) onto `VDD_BAT` (pad 39). At 3.3 V, `U3` stays above a fresh 3.2 V CR1220, so the coin cell does not drain while the LiPo or USB is attached. Below about 3.4 V on `VSYS`, `U3` drops out and a fitted coin cell shares the SNVS load again. After the `D3` Schottky drop, `VDD_BAT` sits at about 3.05 V to 3.15 V, well within the i.MX 6ULL 2.4 V to 3.6 V SNVS range. The on-chip SNVS clock keeps running while the main LiPo is unplugged or flat.
- Gated main `+3V3` rail (`U5` `TPS63001`). A synchronous buck-boost: 1.8 V to 5.5 V input, fixed 3.3 V output, up to 1.2 A in buck and 0.8 A in boost (typical, check). It uses the 1.5 uH inductor `L1` and 2 x 22 uF output capacitors. Its `EN` pin connects to the SOM's `PMIC_ON_REQ` (pad 3) through `R10` (1 kOhm). `R11`, a 1 MOhm pull-up, goes to the always-on `VDD_BAT` rail, never to `VSYS`. This keeps the SNVS pad within its rating while USB 5 V is attached. It holds `U5` `EN` near 3.1 V, well above its 1.2 V VIH, with `<0.1 uA` `EN` leakage. It draws about `3.1 uA` while `PMIC_ON_REQ` is held low in SNVS off.
- Gated battery gauge (`Q6`, `Q7`, `R12` to `R15`). `BAT_SENSE_EN` (`GPIO1_IO01`, pad 41) switches `Q7` (`MMBT3904`) and the high-side P-MOSFET `Q6` (`AO3401A`). They connect a 100 kOhm / 100 kOhm divider (`R12`, `R13`, filtered by `C14` 100 nF) to `VBAT_ADC` (`GPIO1_IO00` / `ADC1_IN0`, pad 40). Half of `VBAT`, 1.5 V to 2.1 V, sits inside the 3.3 V ADC range. The divider draws 0 uA when off and between samples.

#### Power budget (estimated, assumed where noted)

| Subsystem | Rail | Typical | Peak | Notes |
|---|---|---|---|---|
| MYC-Y6ULX-V2 SOM (528 MHz, DDR3L, eMMC) | `+3V3` | 220 mA | 350 mA | MYIR overview: 3.3 V / 0.3 A typical; peak during eMMC write |
| Parallel RGB LCD logic and boost backlight | `+3V3` | 90 mA | 180 mA | Backlight about 20 mA at about 18 V, about 130 mA from 3.3 V at 85 % efficiency, assumed |
| Holotape SD card (active read, USDHC1) | `SD_3V3` (`+3V3`) | 35 mA | 100 mA | Switched off (`0 mA`) when idle or with no tape loaded |
| `Si4735-D60-GU` FM/AM/SW/RDS tuner and `Y1` oscillator | `+3V3` | 20 mA | 25 mA | From gated `+3V3`: `0 uA` in SNVS off, with planned software power-down outside RADIO mode |
| Control pull-ups, ESD leakage, I2C1 | `+3V3` | 2 mA | 5 mA | Negligible |
| **Subtotal on `+3V3` (`U5` `TPS63001`)** | `+3V3` | **367 mA** | **660 mA** | Within the `TPS63001` 800 mA to 1.2 A rating; check the heat at 3.2 V LiPo |
| `MAX98357A` speaker amp (8 Ohm speaker) | `VSYS` | 60 mA | 450 mA | About 1 W peak at 3.7 V; `<1 uA` in shutdown through `AUDIO_SD` |
| Wrist flashlight LED (`Q8`, `R113`, `J15`) | `VSYS` | 0 mA | 135 mA | About 35 mA at 3.7 V, 105 mA at 5.0 V USB, up to 135 mA at 5.5 V. PWM-dimmed by `FLASH_PWM`, `<1 uA` off |
| SNVS off (clock running, `+3V3` off) | `VSYS` / `VDD_BAT` | ~35 uA | 500 uA | i.MX 6ULL SNVS (~30 uA) + `MCP1700T-3302E/TT` (~1.6 uA) + `R11` 1 MOhm (~3.1 uA). Measure on the bench |

### 4.2 SOM core, boot straps and reset (`som_core.kicad_sch`, `som_io.kicad_sch`)

- `U1` (`MYC-Y6ULX-V2`) is drawn as four units (`U1A` to `U1D`) on two A3 sheets.
- Boot switch (`SW1` `SW_DIP_x02`). `BOOT_MODE0` (pad 4) and `BOOT_MODE1` (pad 5) each have a 10 kOhm pull-up to 3.3 V on the SOM (known, MYIR pin list). `SW1` pulls either line to `GND` through 1 kOhm (`R20`, `R21`):
  - Normal eMMC boot (`BOOT_MODE[1:0] = 10`): `SW1.1` (`BOOT_MODE0`) ON, `SW1.2` (`BOOT_MODE1`) OFF.
  - Rescue, Serial Downloader (`BOOT_MODE[1:0] = 01`): `SW1.1` OFF, `SW1.2` ON. NXP SDP then runs over the USB-C port (`USB_OTG1`) or `UART1`, for recovery and flashing (P2).
- Reset (`SW2`). A tactile switch pulls `POR_B` (pad 2, 10 kOhm pull-up on the SOM) low, with the 100 nF filter `C20` and the test point `TP11`.

### 4.3 Parallel RGB565 display and backlight (`display.kicad_sch`)

- Display connector (`J2`). A horizontal 40-pin 0.5 mm pitch ZIF FPC socket (`Hirose FH12-40S-0.5SH`) with the common 40-pin RGB TFT flex pinout: 1 to 2 `LED-`, 3 to 4 `LED+`, 5 `GND`, 6 `+3V3`, 7 to 14 `R0..R7`, 15 to 22 `G0..G7`, 23 to 30 `B0..B7`, 31 `GND`, 32 `PCLK`, 33 `DISP`/`RESET`, 34 `HSYNC`, 35 `VSYNC`, 36 `DE`, 37 to 40 touch or NC. Check the pin order against the data sheet of the chosen 2.8 inch to 4.3 inch panel before you order.
- RGB565 mapping. `LCD_DATA11..15` drive `R3..R7`, `LCD_DATA5..10` drive `G2..G7` and `LCD_DATA0..4` drive `B3..B7`. `R0..R2` go to `GND` here; some panels prefer them tied to the MSB. Five 4 x 33 Ohm resistor arrays (`RN1` to `RN5`) damp ringing on the 16 data bits and on `PCLK`, `HSYNC`, `VSYNC` and `DE`.
- Boot straps. The i.MX 6ULL samples `LCD_DATA0..23` as `BT_CFG` at reset. `R26`, a 10 kOhm pull-down on `LCD_RESET`, holds the panel in reset during power-up. The panel's high-impedance CMOS inputs then never load the SOM's internal boot strap resistors.
- Backlight boost (`U6` `TPS61165DBV`). It runs from gated `+3V3`, so the screen stays dark when the board is off. It uses a 10 uH shielded inductor (`L2`), a Schottky rectifier (`D4`), a 1 uF 25 V ceramic output capacitor (`C27`) and `R27`: 10 Ohm gives 20 mA by default, `I_LED = 0.2 V / R27` (typical, check). `LCD_BL_PWM` (`GPIO1_IO08` / `PWM1_OUT`, pad 48) drives `CTRL`. `R28`, a 10 kOhm pull-down, keeps the backlight dark during reset.

### 4.4 I2S audio amplifier and FM/AM/SW/RDS tuner (`audio.kicad_sch`)

- `U7` (`MAX98357A`, TQFN-16). A filterless mono class-D I2S DAC and amplifier on `SAI1`: `CSI_DATA5` = `BCLK`, `CSI_DATA4` = `LRCLK`, `CSI_DATA7` = `DIN`, each through a 22 Ohm damping resistor (`R30` to `R32`). `SAI1` avoids the JTAG pads and needs no `MCLK`.
- Power and shutdown (P3, P5). `U7` runs from `VSYS` (2.5 V to 5.5 V) with 10 uF and 100 nF decoupling. `AUDIO_SD` (`GPIO2_IO13`, pad 83) drives `~{SD_MODE}` through `R33` (100 kOhm), with `R34` (100 kOhm) as pull-down to `GND`. With `AUDIO_SD` low, in reset, standby or SNVS off, `U7` shuts down below `1 uA`. With it high, `R33` biases `SD_MODE` to select the mono left or mixed output. Check the `SD_MODE` resistor ratio for `VSYS` = 3.0 V to 5.5 V against the `MAX98357A` data sheet.
- Speaker output (`J6`). A 2-pin JST-PH header for `LS1`, an 8 Ohm speaker, behind the ferrite beads `FB1`, `FB2` and the 220 pF EMI shunt capacitors `C33`, `C34`. `R35` is left unfitted by default so `GAIN_SLOT` floats for the +9 dB default gain, enough for a 1 W speaker. Fit `0 Ohm` to `GND` for +12 dB or `100 kOhm` to `GND` for +15 dB.
- I2S AM/FM/SW/RDS tuner (`U8` `Si4735-D60-GU`, SSOP-24). It runs from gated `+3V3` only: `VA` and `VD` on pins 20 and 21 with `C60`, `C61` decoupling, and `DBYP` on pin 22 decoupled by `C64` 100 nF. It draws `0 uA` in SNVS off. A future tuner driver will control it over `I2C1` at address `0x11`, with `SEN` (pin 16) tied to `GND`. `FM_RST_N` (`CSI_DATA2`, pad 134, `R108` 10 kOhm pull-down) holds the tuner in reset until that driver starts it. `FM_INT_N` (`CSI_DATA1`, pad 135) has `R109` (100 kOhm pull-down), and `GPO1` floats on its internal pull-up. This straps `GPO1=1, GPO2=0` on the `~RST` rising edge, which selects 2-wire I2C boot.
- Tuner clock, I2S and antenna (`Y1`, `R105` to `R107`, `J14`). The external 32.768 kHz CMOS oscillator `Y1` (`Oscillator:SG-210STF`, decoupled by `C63`) clocks `RCLK` (pin 19). The I2S output (`DOUT` pin 1, `DFS` pin 2, `GPO3/DCLK` pin 3) goes through the 22 Ohm damping resistors `R105` to `R107` into `SAI1`: `I2S_DIN` pad 130, `I2S_LRCLK` pad 132, `I2S_BCLK` pad 131. Once ported, Pip-OS will mix the radio with the interface sounds in software before sending audio to `U7`. The antenna path starts at the u.FL jack `J14`, for a whip or a wire hidden in the cuff. It runs through the low-capacitance (`<1 pF`) ESD diode `D6` (`PESD5V0U1UL`), the 270 nH RF shunt choke `L3` and the 1 nF coupling capacitor `C62` into `FMI` (pin 8).

### 4.5 Holotape deck FFC link on USDHC1 (`holotape.kicad_sch`)

- FFC link (`J7`). An 18-pin 0.5 mm horizontal ZIF FFC socket (`Hirose FH12-18S-0.5SH`). A short Type-A cable, `<= 80 mm`, links it 1-to-1 to the `pipboy-holotape` deck, `50 x 44 mm`, a motorized pogo-pin deck behind a hinged door. The deck carries the 12-pin `2.00 mm` vertical pogo header `J2`, the series door switch `SW1`, the SD bus ESD clamps `U1` and `U2`, the 47 kOhm pull-ups `R1` to `R5`, the `DRV8837` reel motor driver `U3` with `J3`, and the read-head LED `D1`. It mates face to face with passive `pipboy-cartridge` boards, `44 x 35.5 mm` T-shaped microSD adapters with ENIG gold pads.
- Bidirectional bus isolator (`U4` `TXS0108EPW`). It bridges the six 4-bit `USDHC1` signals (`SD1_CLK`, `SD1_CMD`, `SD1_DATA0..3`) between `+3V3` (`VCCA`) and the switched `SD_3V3` (`VCCB`). `HOLO_BUS` (`GPIO2_IO10`, pad 80, pulled low by `R63` 10 kOhm) enables it. The `TXS0108E` isolates with `Ioff` while `SD_3V3` is at 0 V. `R54` (22 Ohm) damps `SD_CLK` at the carrier end.
- Soft-start power switch (`Q4`, `Q5`). The Miller-plateau slow-start P-MOSFET switch of `pipboy-hat`: `Q4` `AO3401A`, `Q5` `MMBT3904`, the `R65`/`R69` 22 kOhm / 10 kOhm threshold divider, the `C54` 22 nF Miller capacitor and the `R68` 1 kOhm discharge bleed. `HOLO_PWR` (`GPIO2_IO08`, pad 79, pulled down by `R64` 10 kOhm) controls it.
- Detect and write-protect lines, carrier ESD (`U10`). `HOLO_CD` (pad 81) and `HOLO_WP` (pad 82) pull up to gated `+3V3` through `R58`, `R59` (10 kOhm). `U10` (`USBLC6-2SC6`, referenced to `+3V3`) protects them at the FFC entry. On the deck and cartridge side, `HOLO_CD` runs through the series door switch (`SW1`) and the cartridge's microSD card detect (`DM3AT` `DET_A`/`DET_B`) to `GND`. The card contacts therefore mate before power and break after it, at 0 V.
- Motor and LED lines (`J7` pins 15 to 18). `GND` on pin 14 shields the SD bus. `J7` carries `VSYS` (pin 15), `HOLO_MOT_IN1` (pad 133, pin 16), `HOLO_MOT_IN2` (pad 136, pin 17) and `HOLO_LED` (pad 138, pin 18) to `pipboy-holotape`.

### 4.6 Pip-Boy controls and wrist flashlight driver (`inputs.kicad_sch`)

The seven cuff controls plug into the same six headers as on `pipboy-hat` (`J5`, `J8` to `J12`), so the cuff harnesses fit unchanged. Every signal lands on its own SOM GPIO, with no I2C expander.

- Four quadrature encoders and the list push (`J5`, `J8`, `J9`, `J10`): `LIST_A`, `LIST_B`, `LIST_PUSH`, `SUB_A`, `SUB_B`, `TUNE_A`, `TUNE_B`, `VOL_A`, `VOL_B`. Each line has a 10 kOhm pull-up to `+3V3`, a 1 kOhm series resistor and a 10 nF debounce capacitor to `GND`. The RC gives about 10 us charge and about 0.1 ms discharge with the internal or external R. Adjust C40 to C48 to the bounce of each encoder.
- 5-position mode selector (`J11`): `MODE_0` (STAT) to `MODE_4` (RADIO), one line per stop, with 10 kOhm pull-ups to `+3V3` and 1 kOhm series resistors.
- Flashlight and power buttons (`J12`):
  - `BTN_LIGHT` (pin 2) goes through 1 kOhm (`R100`), with a 10 kOhm pull-up (`R101`), to `ENET2_TX_CLK` (`GPIO2_IO14`, pad 78).
  - `BTN_PWR_SW` (pin 3) connects to the common cathode (pin 3) of `D5` (`BAT54C`). Anode 1 pulls the SOM's `ONOFF` (pad 1, SNVS domain) low, wired to wake the module from SNVS off or force a hardware off once SNVS shutdown (P6) is supported. Anode 2 pulls `BTN_PWR_SENS` (`GPIO1_IO09`, pad 49, 10 kOhm pull-up to `+3V3`) low, wired for a future port's screen toggle, 3 s halt and rescue chord (P2). The two Schottky diodes block any current between the always-on `VDD_BAT` domain and gated `+3V3`.
- Wrist flashlight LED driver (`Q8`, `R110`, `R111`, `R113`, `J15`). `FLASH_PWM` (`CSI_VSYNC` / `PWM7_OUT` ALT4, pad 137) drives the gate of the low-side logic-level N-MOSFET `Q8` (`AO3400A`, SOT-23) through `R110` (100 Ohm). `R111` (100 kOhm pull-down to `GND`) keeps the LED off during reset and SNVS standby (`<1 uA`). `VSYS` feeds `J15` pin 1 (`LED+`) through `R113`, an 18 Ohm 1206 0.5 W ballast. `J15` pin 2 (`LED-`) returns through the `Q8` drain to `GND`. Across a 3.1 V white LED, current runs about 35 mA at 3.7 V, 60 mA at 4.2 V, 105 mA on 5.0 V USB, and up to 135 mA at 5.5 V, dissipating at most 0.32 W in `R113`. `FLASH_PWM` dims it.

### 4.7 Serial console, I2C1 expansion and test points (`serial.kicad_sch`)

- Debug serial (`J4`). A 1x06 2.54 mm header with the FTDI pinout of `pipboy-hat`: `1 GND`, `4 UART_RX` through `R73` 470 Ohm, `5 UART_TX` through `R72` 470 Ohm. 3.3 V only.
- I2C1 expansion (`J13`). A 1x04 2.54 mm header (`+3V3`, `GND`, `I2C1_SDA`, `I2C1_SCL`) with 2.2 kOhm pull-ups (`R70`, `R71`), for later sensors such as an accelerometer, a compass or an external codec.
- Test points and mounting holes. `TP1` to `TP11` on every supply rail, `PMIC_ON_REQ`, `POR_B` and `I2C1`. `H1` to `H4` are M2.5 mounting holes.

## 5. Mechanical and layout guidance

The board is placed and rendered in 3D in `pipboy-carrier/kicad/pipboy-carrier.kicad_pcb`, not routed. It measures `120 x 52 mm`, for a narrow forearm cuff.

| Zone | Placement | Reason |
|---|---|---|
| Board outline | `120 x 52 mm`, 4-layer target (Sig / GND / PWR / Sig) | The `52 mm` width fits along a forearm cuff behind a 2.8 inch to 3.5 inch screen, with no part overlapping on top and bottom |
| `U1` MYC-Y6ULX-V2 | Middle of the board (`rot=270`), solid GND plane beneath | Short escape to the vertical `J2` FPC on the right and the `J7` holotape FFC at the top |
| `J1` USB-C, `SW1`, `SW2` | Rear, wrist-side edge | Reachable for charging and USB OTG1 recovery without removing the cuff |
| `J2` 40-pin FPC | Right edge, vertical | A flat ribbon bend to the screen module with no twist |
| `J7` holotape 18-pin FFC | Top edge | Short flat ribbon (`<= 80 mm`) to the `pipboy-holotape` deck (`50 x 44 mm`) |
| `J3` LiPo, `U2`, `U5` | Grouped near `J1`, away from the `U7` speaker path | Keeps the high di/dt buck-boost and charger loops small and their heat away from the skin |
| `U8`, `Y1`, `J14` FM radio | An RF zone along one edge, with a short `C62`/`L3`/`D6` antenna path | Keeps the 88 MHz to 108 MHz FM front end away from the switching noise of the buck-boost (`U5`) and the class-D amp (`U7`) |
| `Q8`, `R113`, `J15` flashlight | Edge near the front lip of the cuff | Short 2-wire run to the wrist-mounted white LED |
| `J5`, `J8` to `J12`, `J6` | Headers along the edge, facing the cuff walls | Short, strain-relieved harness runs to the case encoders, mode switch, buttons and speaker |

## 6. Bill of materials summary

`tools/build.sh docs pipboy-carrier` writes the full BOM. The main semiconductors and connectors:

| Ref | Part | Package / Footprint | Role |
|---|---|---|---|
| `U1` | MYIR `MYC-Y6ULY2-V2-4E512D-50-C` (or `-I`) | `RobCo:MYC-Y6ULX-V2_37x39mm_P1.0mm` | i.MX 6ULL SOM, 512 MB DDR3L, 4 GB eMMC |
| `U2` | TI `BQ24075RGT` | `VQFN-16` (3 x 3 mm) | 1S LiPo charger with power path and NTC |
| `U3` | Microchip `MCP1700T-3302E/TT` | `SOT-23` | 3.3 V low-Iq LDO for the `VDD_BAT` SNVS rail |
| `U4` | TI `TXS0108EPW` | `TSSOP-20` | 8-bit bidirectional SD bus isolator with `Ioff` |
| `U5` | TI `TPS63001DRCR` | `VSON-10` | 3.3 V synchronous buck-boost, gated by `PMIC_ON_REQ` |
| `U6` | TI `TPS61165DBVR` | `SOT-23-6` | Constant-current white LED boost backlight driver |
| `U7` | Analog Devices `MAX98357AETE+` | `TQFN-16` (3 x 3 mm) | Mono I2S class-D amplifier (3.2 W max) |
| `U8` | Skyworks / Silicon Labs `Si4735-D60-GU` | `SSOP-24` | I2S AM/FM/SW/RDS broadcast radio receiver |
| `Y1` | Epson `SG-210STF` 32.768 kHz | `Oscillator_SMD_SeikoEpson_SG210` | 32.768 kHz CMOS reference oscillator for `U8` `RCLK` |
| `U10` | ST `USBLC6-2SC6` | `SOT-23-6` | 2-line ESD protection on `HOLO_CD`/`HOLO_WP` at the FFC entry; the `SD_CLK/CMD/DAT0..3` ESD sits on `pipboy-holotape` |
| `U9` | ST `USBLC6-2SC6` | `SOT-23-6` | USB 2.0 ESD protection on `USB_OTG1` |
| `Q4`, `Q6` | `AO3401A` | `SOT-23` | High-side P-MOSFET switches (`SD_3V3`, `VBAT_ADC`) |
| `Q8` | `AO3400A` | `SOT-23` | Low-side N-MOSFET PWM driver for the wrist flashlight LED (`J15`) |
| `Q5`, `Q7` | `MMBT3904` | `SOT-23` | Low-side NPN gate drivers |
| `D3`, `D5` | `BAT54C` | `SOT-23` | Dual common-cathode Schottky (`VDD_BAT` OR, `ONOFF` isolation) |
| `D6` | Nexperia `PESD5V0U1UL` | `SOD-523` | Low-capacitance (`<1 pF`) RF ESD protection on the `J14` FM antenna |
| `J1` | USB-C 2.0 16-pin receptacle | `USB_C_Receptacle_G-Switch_GT-USB-7051x` | 5 V charging and USB OTG1 SDP rescue |
| `J2` | Hirose `FH12-40S-0.5SH` | 40-pin 0.5 mm horizontal FPC | 16-bit RGB565 display connector |
| `J3`, `J6`, `J15` | JST PH 3-pin / 2-pin | `JST_PH` 2.0 mm | Protected 1S LiPo with NTC (`J3`), 8 Ohm speaker (`J6`), wrist flashlight LED (`J15`) |
| `J7` | Hirose `FH12-18S-0.5SH` | 18-pin 0.5 mm ZIF FFC | Flat ribbon link to the `pipboy-holotape` deck (`50 x 44 mm`) |
| `J14` | Hirose `U.FL-R-SMT` coaxial jack | `Coaxial_U.FL_Hirose_U.FL-R-SMT-1` | FM antenna: a whip or a wire hidden in the cuff |

## 7. Open items to check before fabrication

- MYC-Y6ULX-V2 module schematic, unknown. Confirm whether `VDD_BAT` has an internal diode drop, where the SOM's 10 kOhm pull-ups on `BOOT_MODE0/1` and `POR_B` go, and whether the SOM fits a 32.768 kHz crystal. Get MYIR's castellated pad geometry and reflow stencil guidance.
- NXP `IMX6ULLHDG` and `IMX6ULLRM`. Check the `ONOFF` debounce and long-press defaults, the `PMIC_ON_REQ` pull-up and sequencing rules, and the `BT_CFG` strap needs on `LCD_DATA0..23` for the eMMC SOM variant.
- Target 40-pin RGB panel. Pick the 2.8 inch to 3.5 inch parallel RGB565 TFT module for the cuff. Confirm its 40-pin FPC pin order, its LED string forward voltage and current (`R27`) and its `DISP`/`RESET` polarity.
- `TXS0108EPW` SDIO timing margin. Check trace length and pull-up interaction at 25 MHz and 50 MHz on 4-bit USDHC1. If the edges are too slow, use a TI `TXS0206` SD level translator or an `SN74CB3Q3257` FET bus switch instead.
- `MAX98357A` `SD_MODE` resistor value. Check the `R33`/`R34` divider against `MAX98357A` Table 1 over the full `VSYS` range (3.0 V to 5.5 V) and `AUDIO_SD` at 3.3 V, so the amp selects the `(Left+Right)/2` mono mix when on.
- Wrist flashlight brightness. The 18 Ohm ballast `R113` keeps dissipation safe up to 5.5 V on USB, but delivers only about 35 mA on a 3.7 V battery versus about 105 mA on USB. If steady, brighter output is wanted across battery and USB, replace `R113` and `Q8` with a constant-current LED driver.
- SOM supply. Check stock in Canada, for example at Mouser Canada, for `MYC-Y6ULY2-V2-4E512D-50-C` or `-I` before you order a PCB.

## 8. Software status

No part of the RobCo software suite (`RobCo-Core`, `Pip-OS` or `Deitrix`) runs on this module yet. The suite currently targets bare-metal Raspberry Pi Broadcom SoCs. Running it on `pipboy-carrier` requires porting `RobCo-Core` and `Pip-OS` to the NXP i.MX 6ULL.

### What carries over unchanged

- Cuff harness. The seven controls plug into the same six headers (`J5`, `J8` to `J12`) as on `pipboy-hat`.
- Holotape format. Each `pipboy-cartridge` holds a standard microSD card with the same files and layout.
- Pip-OS ABI and programs. ROMs and holotape programs are AArch32 ARMv6 code drawing on a logical 320 by 240 surface. The display ABI needs no change, so existing programs will run unchanged once `Pip-OS` is ported.

### Drivers and port work needed

- Boot and startup: a new start path and NXP boot ROM image header (IVT and DCD) for eMMC or USB SDP, replacing the Pi firmware handoff.
- Core `RobCo-Core` drivers: `UART1` console, GIC interrupt controller, chip timers and watchdog, i.MX 6ULL pad mux and five GPIO banks, and `I2C1`.
- Storage and display: 4-bit `USDHC1` for holotapes with `HOLO_CD` covering both the cartridge card-detect and the series deck door switch, `USDHC2` for eMMC, the eLCDIF parallel RGB565 controller, and PWM backlight dimming.
- Audio and clock: `SAI1` I2S output for `MAX98357A` and the on-chip SNVS clock.
- `Pip-OS` integration: a second pin table without the `0x20` I2C expander, `ONOFF` and SNVS true off (P6), and charger status and battery voltage sensing.
- New features needing new ABI rows: `Si4735` FM/AM/SW/RDS tuner over `I2C1` and `SAI1 RX`, the PWM wrist flashlight (`FLASH_PWM`), and the holotape reel motor (`DRV8837`) and read-head LED.

### Open item for the port: MIDR clash with Raspberry Pi 2

`RobCo-Core` detects the board from the `MIDR` part number. Both the i.MX 6ULL and the Raspberry Pi 2 BCM2836 use Cortex-A7, part `0xC07`. An unchanged image would mistake this module for a Pi 2 and access `0x3F000000`, faulting or hanging without an error. The port must distinguish the two boards by another means.

### Scope of the hardware pin check

`tools/build.sh check pipboy-carrier` verifies that `spec/pins.yaml` matches the schematic netlist. Because `pins.yaml` uses `header: generic` and lists the Pi tables in `ignore_sources`, the check does not compare this board against `RobCo-Core` until the library gains a pin table for this module.
