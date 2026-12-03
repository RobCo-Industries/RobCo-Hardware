# Pip-Boy carrier board bring-up checklist

Status: proposal. Run every step from a current-limited bench supply, before you fit the SOM or connect a LiPo cell.

## Stage 1: power tree, without the `U1` SOM or a LiPo

1. Continuity. Check for no short, `>10 kOhm`, between `VBUS_5V`, `VSYS`, `VBAT`, `+3V3`, `VDD_BAT`, `SD_3V3` and `GND`.
2. USB-C 5 V input. Feed 5.0 V, limited to 150 mA, into `J1` or `TP1`. Check `VBUS_5V` = 5.0 V and `VSYS` (`TP2`) at about 4.4 V to 5.5 V from `U2` (`BQ24075RGT`). Check that `PG_STAT_N` pulls low.
3. SNVS backup rail. Check that `U3` puts 3.3 V on `SNVS_LDO` and that `VDD_BAT` (`TP5`) sits at about 3.05 V to 3.15 V after the `D3` Schottky drop. With `U1` unfitted and `U5` disabled, measure the current from a simulated 3.7 V battery on `J3`. Expect under 25 uA here, before the ~30 uA SOM SNVS draw is added in stage 2.
4. Main `+3V3` buck-boost (`U5`). Leave `TP7` (`PMIC_ON_REQ`) pulled up to `VDD_BAT` by `R11` (`1 MOhm`). Check that `+3V3` (`TP4`) regulates to 3.30 V +/- 2 %. Pull `TP7` to `GND`. Check that `+3V3` falls to 0 V and `SD_3V3` stays at 0 V. With USB 5 V attached, check that `R11` adds only about `3.1 uA` and that `TP7` sees no overvoltage.
5. LiPo charger and NTC (`U2`). Put a 10 kOhm resistor across `J3` pins 2 and 3 (`BAT_NTC` to `GND`). Put a 3.7 V electronic load or cell simulator on `J3` pins 1 to 3. Check about 800 mA charge current and `CHG_STAT_N` low. Open `BAT_NTC` and check that charging pauses.

## Stage 2: SOM, boot mode and console, `U1` fitted

6. Boot straps. Set `SW1.1` OFF and `SW1.2` ON (`BOOT_MODE[1:0] = 01`, Serial Downloader). Attach a 3.3 V USB-UART adapter to `J4` (115200 8N1) and a USB-C cable to the host PC.
7. Power-on and USB SDP. Power the board with a 500 mA limit. Check `+3V3` = 3.30 V and `SOM_POR_B` (`TP11`) = 3.3 V. Check that the host enumerates NXP `0x15a2:0x0080` (i.MX 6ULL SDP) over USB-C.
8. SNVS off and `ONOFF` wake (P6). Load a test binary over SDP and set SNVS `LPCR[TOP]=1` and `DP_EN=1`. Check that `PMIC_ON_REQ` goes low, `+3V3` falls to 0 V and the total `VBAT` draw drops below 100 uA. Press the `J12` power button (`BTN_PWR_SW`). Check that `PMIC_ON_REQ` rises and the SOM boots.
9. eMMC boot. Flash an IVT, DCD and stage 1 image to the SOM's eMMC. Set `SW1.1` ON and `SW1.2` OFF (`10`), press `SW2` reset, and check for the UART1 console banner on `J4`. Measure the cold-start time from the button press to the first UART character, and to a lit screen.

## Stage 3: peripherals

10. Controls (`J5`, `J8` to `J12`). Check in the GPIO registers that the four encoders, the list push, the five mode selector stops (`MODE_0` to `MODE_4`), `BTN_LIGHT` and `BTN_PWR_SENS` toggle without bounce. Check that nothing back-feeds into `ONOFF` while `+3V3` is off.
11. Battery ADC (`VBAT_ADC`). Set `BAT_SENSE_EN` high and read `ADC1_IN0` (`GPIO1_IO00`). Check `VBAT / 2` within 2 %. Set `BAT_SENSE_EN` low and check that the divider current drops to 0 uA.
12. Parallel RGB display and backlight (`J2`, `U6`). Attach the 40-pin FPC panel with power off. Boot, set `LCD_RESET` high, set eLCDIF to 16-bit RGB565 and ramp `LCD_BL_PWM` (`PWM1_OUT`). Check the colour bars and the backlight current.
13. I2S audio (`U7`, `J6`). Connect an 8 Ohm speaker to `J6`. With `AUDIO_SD` low, check for silence. Set `AUDIO_SD` high and play a 1 kHz sine over `SAI1`. Check the output for distortion and `+3V3` for droop.
14. Holotape deck and cartridge (`J7`, `U4`, `Q4`, `pipboy-holotape`, `pipboy-cartridge`). Link `J7` to `pipboy-holotape` `J1` with an 18-pin Type-A FFC, `<= 80 mm`. With `HOLO_PWR` = 0 and `HOLO_BUS` = 0, check `0 V` on all 12 pogo pins (`pipboy-holotape` `J2`). Check that `HOLO_CD` stays high with the door open, and with an empty `pipboy-cartridge`, no microSD fitted. Put a microSD card in `pipboy-cartridge`, mate it face to face on `J2` and press the door switch `SW1`. Check that `HOLO_CD` pulls low while `SD_3V3` stays at 0 V. Check that `HOLO_WP` follows the cartridge's `SW1`. Turn on `HOLO_PWR` and check the soft-start ramp: about 1 ms, with a dip of `<50 mV` on `+3V3`. Turn on `HOLO_BUS` and read blocks at 4-bit 25 MHz on `USDHC1`. Check that `HOLO_LED` lights `D1`, and that `HOLO_MOT_IN1` and `HOLO_MOT_IN2` turn a 3 V gearmotor on `J3` forward and in reverse. Turn off `HOLO_BUS`, then `HOLO_PWR`. Check that `SD_3V3` falls below 0.3 V within 50 ms and that the `DRV8837` returns to sleep below `120 nA`.
15. I2S FM/AM/SW/RDS tuner (`U8` `Si4735-D60-GU`, `Y1`, `J14`). Attach an FM whip or wire antenna to `J14`. Check that `Y1` puts 32.768 kHz on `U8` pin 19 (`RCLK`). Release `FM_RST_N` high while `R109` holds `GPO2` low, and probe `I2C1` address `0x11`. Send `POWER_UP` with digital I2S output on, then `FM_TUNE_FREQ` to a strong local station. Capture `SAI1_RX_DATA` (`I2S_DIN`) and check the mixed audio out of `U7` and `J6`.
16. Wrist flashlight LED driver (`Q8`, `R113`, `J15`). Attach a white LED across `J15`: `LED+` on pin 1, `LED-` on pin 2. Check that the LED stays dark and leaks `<1 uA` during reset and SNVS off (`R111`, 100 kOhm gate pull-down). Sweep the `FLASH_PWM` (`PWM7_OUT`) duty cycle from 10 % to 100 %. Check that brightness follows the duty cycle, drawing about 35 mA at 3.7 V on battery, about 105 mA on 5.0 V USB, and staying under 135 mA up to 5.5 V.
