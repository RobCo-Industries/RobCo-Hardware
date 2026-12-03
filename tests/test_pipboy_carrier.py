"""Netlist checks of the Pip-Boy Carrier Board (MYIR MYC-Y6ULX-V2) that ERC cannot make.

Reads the netlist that `kicad-cli sch export netlist` writes from the committed
schematic and verifies every subsystem against pipboy-carrier/spec/SPEC.md:
power tree + SNVS true-off, gated VBAT ADC, SOM core/boot/reset/UART1/I2C1,
40-pin flat-ribbon RGB565 display + PWM boost backlight, MAX98357A I2S audio,
hot-swappable 4-bit USDHC1 holotape slot + TXS0108E isolation + soft-start switch,
and all seven wrist-cuff controls including BAT54C power-button isolation.

The netlist comes from ROBCO_NETLIST when set (tools/build.sh check sets it),
else from kicad-cli when one is found. Without either the tests are skipped.

Runs under pytest, or alone with Python 3.9+:
    python3 tests/test_pipboy_carrier.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, Set, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import netlist  # noqa: E402

BOARD = os.path.join(ROOT, "pipboy-carrier")
SCH = os.path.join(BOARD, "kicad", "pipboy-carrier.kicad_sch")


class Skip(Exception):
    pass


_CACHE: Dict[str, object] = {}


def _find_kicad_cli() -> str | None:
    env = os.environ.get("KICAD_CLI")
    if env and os.path.isfile(env):
        return env
    found = shutil.which("kicad-cli")
    if found:
        return found
    mac = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    return mac if os.path.isfile(mac) else None


def nl() -> netlist.Netlist:
    if "nl" in _CACHE:
        return _CACHE["nl"]  # type: ignore[return-value]
    path = os.environ.get("ROBCO_NETLIST")
    if path and os.path.isfile(path):
        obj = netlist.load(path)
        _CACHE["nl"] = obj
        return obj
    cli = _find_kicad_cli()
    if not cli or not os.path.isfile(SCH):
        raise Skip("no ROBCO_NETLIST and no kicad-cli available")
    tmp = tempfile.mkdtemp(prefix="pipboy-carrier-nl-")
    out = os.path.join(tmp, "netlist.net")
    subprocess.run([cli, "sch", "export", "netlist", "--output", out, SCH], check=True)
    obj = netlist.load(out)
    _CACHE["nl"] = obj
    return obj


def parts() -> Dict[str, netlist.Component]:
    return nl().components


def short(name: str) -> str:
    return name.rsplit("/", 1)[-1]


def net_of(ref: str, pin: str) -> str:
    return nl().pin_net()[(ref, pin)]


def nodes(net_short: str) -> Set[Tuple[str, str]]:
    matches = [n for n in nl().nets if short(n) == net_short]
    assert len(matches) == 1, f"expected 1 net named {net_short}, got {matches}"
    return set(nl().nets[matches[0]])



def test_si4735_i2s_fm_tuner_and_antenna_wiring():
    assert short(net_of("U8", "20")) == "+3V3" and short(net_of("U8", "21")) == "+3V3"
    assert short(net_of("U8", "13")) == "GND" and short(net_of("U8", "14")) == "GND"
    assert short(net_of("U8", "9")) == "GND" and short(net_of("U8", "16")) == "GND"
    assert short(net_of("U8", "17")) == "I2C1_SCL" and short(net_of("U8", "18")) == "I2C1_SDA"
    assert short(net_of("U8", "15")) == "FM_RST_N" and short(net_of("U1", "134")) == "FM_RST_N"
    assert short(net_of("U8", "4")) == "FM_INT_N" and short(net_of("U1", "135")) == "FM_INT_N"
    assert nl().components["R108"].value == "10k" and short(net_of("R108", "2")) == "GND"
    assert nl().components["R109"].value == "100k" and short(net_of("R109", "2")) == "GND"
    assert short(net_of("U8", "22")) == short(net_of("C64", "1")) and short(net_of("C64", "2")) == "GND"
    assert short(net_of("Y1", "3")) == short(net_of("U8", "19"))
    assert short(net_of("Y1", "4")) == "+3V3" and short(net_of("Y1", "2")) == "GND"
    for rref, u8_pin, som_pin, net_name in (
        ("R105", "1", "130", "I2S_DIN"),
        ("R106", "2", "132", "I2S_LRCLK"),
        ("R107", "3", "131", "I2S_BCLK"),
    ):
        assert nl().components[rref].value == "22R"
        assert short(net_of(rref, "1")) == short(net_of("U8", u8_pin))
        assert short(net_of(rref, "2")) == net_name and short(net_of("U1", som_pin)) == net_name
    assert short(net_of("J14", "1")) == "FM_ANT" and short(net_of("J14", "2")) == "GND"
    assert short(net_of("D6", "1")) == "FM_ANT" and short(net_of("D6", "2")) == "GND"
    assert short(net_of("L3", "1")) == "FM_ANT" and short(net_of("L3", "2")) == "GND"
    assert short(net_of("C62", "2")) == "FM_ANT" and short(net_of("C62", "1")) == short(net_of("U8", "8"))


def test_external_flashlight_pwm_mosfet_driver_and_header():
    assert short(net_of("U1", "137")) == "FLASH_PWM"
    assert short(net_of("R110", "1")) == "FLASH_PWM"
    assert short(net_of("R110", "2")) == short(net_of("Q8", "1"))
    assert short(net_of("R111", "1")) == short(net_of("Q8", "1")) and short(net_of("R111", "2")) == "GND"
    assert short(net_of("Q8", "2")) == "GND"
    assert parts()["R113"].value == "18R"
    assert short(net_of("R113", "1")) == "VSYS" and short(net_of("R113", "2")) == short(net_of("J15", "1"))
    assert short(net_of("Q8", "3")) == short(net_of("J15", "2"))

# ---------------------------------------------------------------------------
# 1. Power, LiPo charger, SNVS always-on VDD_BAT, gated +3V3, VBAT ADC

# ---------------------------------------------------------------------------


def test_usb_c_cc_pulldowns_and_otg1_esd():
    assert net_of("J1", "A5") == net_of("R1", "1") and net_of("R1", "2") == "GND"
    assert net_of("J1", "B5") == net_of("R2", "1") and net_of("R2", "2") == "GND"
    assert parts()["R1"].value == "5k1" and parts()["R2"].value == "5k1"
    # VBUS TVS protection
    assert net_of("D1", "1") == "VBUS_5V" and net_of("D1", "2") == "GND"
    # OTG1 D+/D- through USBLC6-2SC6 U9 to SOM U1 pads 30 (DN) and 31 (DP), VBUS pad 25
    assert ("U1", "31") in nodes("USB_DP") and ("U9", "6") in nodes("USB_DP")
    assert ("U1", "30") in nodes("USB_DN") and ("U9", "4") in nodes("USB_DN")
    assert net_of("U1", "25") == "VBUS_5V" and net_of("U9", "5") == "VBUS_5V"


def test_lipo_charger_and_ntc_battery_header():
    assert parts()["U2"].value == "BQ24075RGT"
    assert net_of("U2", "13") == "VBUS_5V"
    assert net_of("U2", "10") == "VSYS" and net_of("U2", "11") == "VSYS"
    assert net_of("U2", "2") == "VBAT" and net_of("U2", "3") == "VBAT"
    # 3-pin LiPo JST-PH: 1 VBAT, 2 NTC (TS), 3 GND
    assert net_of("J3", "1") == "VBAT"
    assert net_of("J3", "2") == net_of("U2", "1")
    assert net_of("J3", "3") == "GND"
    # Charger status lines to SOM pads 44 and 45
    assert ("U1", "44") in nodes("CHG_STAT_N") and ("U1", "45") in nodes("PG_STAT_N")


def test_snvs_always_on_domain_and_coin_cell_or_ing():
    assert parts()["U3"].value == "MCP1700T-3302E/TT"
    assert net_of("U3", "3") == "VSYS" and net_of("U3", "1") == "GND"
    # Dual-Schottky BAT54C D3 ORs U3 output and BT1 coin cell into VDD_BAT
    assert parts()["D3"].value == "BAT54C"
    assert net_of("D3", "1") == net_of("U3", "2")
    assert net_of("D3", "2") == net_of("BT1", "1")
    assert net_of("D3", "3") == "VDD_BAT"
    assert net_of("U1", "39") == "VDD_BAT"
    assert net_of("U3", "2") != net_of("BT1", "1"), "LDO output and coin cell must be diode-isolated"


def test_gated_3v3_buck_boost_controlled_by_pmic_on_req():
    assert parts()["U5"].value == "TPS63001"
    assert net_of("U5", "5") == "VSYS"
    assert net_of("U5", "1") == "+3V3" and net_of("U5", "10") == "+3V3"
    assert net_of("U1", "37") == "+3V3" and net_of("U1", "38") == "+3V3"
    # PMIC_ON_REQ (U1 pad 3) -> R10 -> U5 EN (pin 6)
    assert ("U1", "3") in nodes("PMIC_ON_REQ") and ("R10", "1") in nodes("PMIC_ON_REQ")
    assert net_of("R10", "2") == net_of("U5", "6")
    # R11 pulls BUCK_EN up to VDD_BAT (~3.1 V after D3) via 1 MOhm (~3.1 uA off draw; never pulls SNVS pad to 5 V VSYS)
    assert parts()["R11"].value == "1M"
    assert net_of("R11", "1") == "VDD_BAT" and net_of("R11", "2") == net_of("U5", "6")
    # Inductor L1 across pins 4 and 2
    assert net_of("L1", "1") == net_of("U5", "4")
    assert net_of("L1", "2") == net_of("U5", "2")


def test_vbat_adc_divider_is_high_side_gated():
    # VBAT -> Q6 (P-MOSFET) -> R12/R13 divider -> VBAT_ADC (U1 pad 40)
    assert net_of("Q6", "2") == "VBAT"
    assert net_of("Q6", "3") == net_of("R12", "1")
    assert ("U1", "40") in nodes("VBAT_ADC")
    assert ("R12", "2") in nodes("VBAT_ADC") and ("R13", "1") in nodes("VBAT_ADC")
    assert net_of("R13", "2") == "GND"
    assert ("U1", "41") in nodes("BAT_SENSE_EN")
    assert net_of("Q6", "1") == net_of("Q7", "3")



# ---------------------------------------------------------------------------
# 2. SOM core: boot switch (P2), reset, UART1, I2C1

# ---------------------------------------------------------------------------


def test_boot_switch_and_reset_button():
    # BOOT_MODE0 (pad 4) -> R20 (1k) -> SW1.1 -> SW1.4 (GND)
    assert ("U1", "4") in nodes("BOOT_MODE0") and ("R20", "1") in nodes("BOOT_MODE0")
    assert net_of("R20", "2") == net_of("SW1", "1") and net_of("SW1", "4") == "GND"
    # BOOT_MODE1 (pad 5) -> R21 (1k) -> SW1.2 -> SW1.3 (GND)
    assert ("U1", "5") in nodes("BOOT_MODE1") and ("R21", "1") in nodes("BOOT_MODE1")
    assert net_of("R21", "2") == net_of("SW1", "2") and net_of("SW1", "3") == "GND"
    assert parts()["R20"].value == "1k" and parts()["R21"].value == "1k"
    # Reset SW2 + C20 + TP11 on SOM_POR_B (pad 2)
    assert nodes("SOM_POR_B") == {("U1", "2"), ("SW2", "1"), ("C20", "1"), ("TP11", "1")}


def test_uart1_debug_and_i2c1_expansion():
    # UART1 console J4: 1 GND, 4 RXD via R73, 5 TXD via R72
    assert net_of("J4", "1") == "GND"
    assert net_of("J4", "4") == net_of("R73", "1") and ("U1", "52") in nodes("UART_RX")
    assert net_of("J4", "5") == net_of("R72", "1") and ("U1", "51") in nodes("UART_TX")
    # I2C1 expansion J13 with 2.2k pull-ups R70/R71 to +3V3 (SOM pads 42/43)
    assert ("U1", "42") in nodes("I2C1_SCL") and ("J13", "4") in nodes("I2C1_SCL") and ("R70", "2") in nodes("I2C1_SCL")
    assert ("U1", "43") in nodes("I2C1_SDA") and ("J13", "3") in nodes("I2C1_SDA") and ("R71", "2") in nodes("I2C1_SDA")
    assert net_of("R70", "1") == "+3V3" and net_of("R71", "1") == "+3V3"



# ---------------------------------------------------------------------------
# 3. Flat-ribbon 40-pin RGB565 display & PWM boost backlight

# ---------------------------------------------------------------------------


def test_fpc_display_16bit_rgb565_damping_and_lsb_grounding():
    for rn in ("RN1", "RN2", "RN3", "RN4", "RN5"):
        assert parts()[rn].value == "33R"
    # Unused RGB888 LSBs on 40-pin FPC tied to GND (R0..R2=7..9, G0..G1=15..16, B0..B2=23..25)
    for gnd_pin in ("5", "7", "8", "9", "15", "16", "23", "24", "25", "31"):
        assert net_of("J2", gnd_pin) == "GND", f"J2 pin {gnd_pin} should be GND"
    assert net_of("J2", "6") == "+3V3"
    expected_fpc = {
        "10": "FPC_R3", "11": "FPC_R4", "12": "FPC_R5", "13": "FPC_R6", "14": "FPC_R7",
        "17": "FPC_G2", "18": "FPC_G3", "19": "FPC_G4", "20": "FPC_G5", "21": "FPC_G6", "22": "FPC_G7",
        "26": "FPC_B3", "27": "FPC_B4", "28": "FPC_B5", "29": "FPC_B6", "30": "FPC_B7",
        "32": "FPC_PCLK", "33": "LCD_RESET", "34": "FPC_HSYNC", "35": "FPC_VSYNC", "36": "FPC_DE",
    }
    for pin, net_name in expected_fpc.items():
        assert short(net_of("J2", pin)) == net_name, f"J2 pin {pin} expected {net_name}"
    assert ("U1", "114") in nodes("LCD_RESET") and ("R26", "1") in nodes("LCD_RESET")


def test_backlight_boost_driver_is_gated_by_3v3_and_pwm():
    assert parts()["U6"].value == "TPS61165DBV"
    assert net_of("U6", "1") == "+3V3", "backlight runs from gated +3V3 so SNVS off draws 0 mA"
    assert ("U1", "48") in nodes("LCD_BL_PWM") and ("U6", "2") in nodes("LCD_BL_PWM")
    assert ("R28", "1") in nodes("LCD_BL_PWM") and net_of("R28", "2") == "GND"
    assert short(net_of("J2", "3")) == "BL_LED_A" and short(net_of("J2", "4")) == "BL_LED_A"
    assert short(net_of("J2", "1")) == "BL_LED_K" and short(net_of("J2", "2")) == "BL_LED_K"
    assert short(net_of("U6", "6")) == "BL_LED_K" and short(net_of("R27", "1")) == "BL_LED_K"
    assert net_of("R27", "2") == "GND"



# ---------------------------------------------------------------------------
# 4. I2S Class-D Audio (MAX98357A on SAI1, P3/P5)

# ---------------------------------------------------------------------------


def test_max98357a_i2s_sai1_vsys_and_hardware_shutdown():
    assert parts()["U7"].value == "MAX98357A"
    assert net_of("U7", "7") == "VSYS", "amp powered directly from VSYS (no 5 V boost)"
    assert net_of("U7", "3") == "GND" and net_of("U7", "17") == "GND"
    # SAI1 on CSI_DATA4/5/7 (pads 132, 131, 129) via 22R damping R30..R32
    assert ("U1", "131") in nodes("I2S_BCLK") and net_of("R30", "2") == net_of("U7", "16")
    assert ("U1", "132") in nodes("I2S_LRCLK") and net_of("R31", "2") == net_of("U7", "14")
    assert ("U1", "129") in nodes("I2S_DOUT") and net_of("R32", "2") == net_of("U7", "1")
    # Hardware mute AUDIO_SD (pad 83) with pull-down R34
    assert ("U1", "83") in nodes("AUDIO_SD") and ("R33", "1") in nodes("AUDIO_SD")
    assert net_of("R33", "2") == net_of("U7", "4")
    assert net_of("R34", "1") == net_of("U7", "4") and net_of("R34", "2") == "GND"
    # GAIN_SLOT (pin 2): R35 DNP leaves pin floating for +9 dB default (0R=+12 dB, 100k=+15 dB)
    assert parts()["R35"].dnp
    assert net_of("R35", "1") == net_of("U7", "2") and net_of("R35", "2") == "GND"
    # Bridge speaker output via FB1/FB2 to J6, neither side shorted to GND
    assert net_of("J6", "1") == net_of("FB1", "2") and net_of("J6", "2") == net_of("FB2", "2")
    assert net_of("J6", "1") != "GND" and net_of("J6", "2") != "GND"
    assert net_of("J6", "1") != net_of("J6", "2")



# ---------------------------------------------------------------------------
# 5. Holotape slot (4-bit native USDHC1, TXS0108E isolator, soft-start switch)

# ---------------------------------------------------------------------------


def test_holotape_usdhc1_txs0108e_isolation_and_ffc_pinout():
    assert parts()["U4"].value == "TXS0108EPW"
    assert net_of("U4", "2") == "+3V3" and net_of("U4", "19") == "SD_3V3"
    assert ("U1", "80") in nodes("HOLO_BUS") and ("U4", "10") in nodes("HOLO_BUS")
    assert ("R63", "1") in nodes("HOLO_BUS") and net_of("R63", "2") == "GND"
    for som_pad, som_net, u4_a, u4_b in (
        ("127", "SD1_CLK", "1", "20"),
        ("126", "SD1_CMD", "3", "18"),
        ("125", "SD1_DATA0", "4", "17"),
        ("124", "SD1_DATA1", "5", "16"),
        ("123", "SD1_DATA2", "6", "15"),
        ("122", "SD1_DATA3", "7", "14"),
    ):
        assert ("U1", som_pad) in nodes(som_net)
        assert ("U4", u4_a) in nodes(som_net)
        assert net_of("U4", u4_a) != net_of("U4", u4_b)
    # 22R series damping on SD_CLK at main-board driver side before FFC pin 4
    assert parts()["R54"].value == "22R"
    assert net_of("R54", "1") == net_of("U4", "20")
    assert net_of("R54", "2") == net_of("J7", "4")
    # Exact 18-pin FFC pinout matching pipboy-holotape J1 (GND flanking SD_CLK)
    want_ffc = {
        "1": "SD_3V3", "2": "SD_3V3", "3": "GND", "4": "SD_CLK", "5": "GND",
        "6": "SD_CMD", "7": "SD_DAT0", "8": "SD_DAT1", "9": "GND",
        "10": "SD_DAT2", "11": "SD_DAT3", "12": "HOLO_CD", "13": "HOLO_WP", "14": "GND",
        "15": "VSYS", "16": "HOLO_MOT_IN1", "17": "HOLO_MOT_IN2", "18": "HOLO_LED",
    }
    for pin, expected in want_ffc.items():
        assert short(net_of("J7", pin)) == expected, f"J7 pin {pin} expected {expected}"
    # No unswitched +3V3/VBUS/VBAT on FFC J7; VSYS appears strictly on pin 15 for DRV8837 motor power
    for (ref, pin), net in nl().pin_net().items():
        if ref == "J7":
            assert short(net) not in ("VBUS_5V", "VBAT", "+3V3"), f"J7 pin {pin} on {net}"
            if short(net) == "VSYS":
                assert pin == "15", f"VSYS only allowed on J7 pin 15, found on {pin}"


def test_holotape_power_switch_and_q5_threshold():
    assert net_of("Q4", "2") == "+3V3" and net_of("Q4", "3") == "SD_3V3"
    assert ("U1", "79") in nodes("HOLO_PWR") and ("R65", "1") in nodes("HOLO_PWR")
    assert ("U1", "81") in nodes("HOLO_CD") and ("U1", "82") in nodes("HOLO_WP")
    assert net_of("R68", "1") == "SD_3V3" and net_of("R68", "2") == "GND"
    k = {"22k": 22e3, "10k": 10e3}
    r65, r69 = k[parts()["R65"].value], k[parts()["R69"].value]
    lo, hi = 0.55 * (1 + r65 / r69), 0.75 * (1 + r65 / r69)
    assert 3.0 - hi >= 0.55 and lo - 0.4 >= 1.3



# ---------------------------------------------------------------------------
# 6. All seven wrist-cuff controls + BAT54C power-button SNVS isolation

# ---------------------------------------------------------------------------


def test_all_seven_controls_wired_to_native_som_gpios():
    encoders = [
        ("LIST_A", "53", "R40", "R80", "C40", ("J5", "1")),
        ("LIST_B", "54", "R41", "R81", "C41", ("J5", "3")),
        ("LIST_PUSH", "55", "R48", "R82", "C48", ("J5", "4")),
        ("SUB_A", "56", "R42", "R83", "C42", ("J8", "1")),
        ("SUB_B", "57", "R43", "R84", "C43", ("J8", "3")),
        ("TUNE_A", "58", "R44", "R85", "C44", ("J9", "1")),
        ("TUNE_B", "60", "R45", "R86", "C45", ("J9", "3")),
        ("VOL_A", "61", "R46", "R87", "C46", ("J10", "1")),
        ("VOL_B", "62", "R47", "R88", "C47", ("J10", "3")),
    ]
    for net, pad, rser, rpu, cap, (hdr, hpin) in encoders:
        assert ("U1", pad) in nodes(net)
        assert (rser, "2") in nodes(net)
        assert (cap, "1") in nodes(net) and net_of(cap, "2") == "GND"
        assert net_of(rser, "1") == net_of(hdr, hpin) == net_of(rpu, "2")
        assert net_of(rpu, "1") == "+3V3"

    switches = [
        ("MODE_0", "63", "R90", "R95", ("J11", "2")),
        ("MODE_1", "64", "R91", "R96", ("J11", "3")),
        ("MODE_2", "65", "R92", "R97", ("J11", "4")),
        ("MODE_3", "66", "R93", "R98", ("J11", "5")),
        ("MODE_4", "67", "R94", "R99", ("J11", "6")),
        ("BTN_LIGHT", "78", "R100", "R101", ("J12", "2")),
    ]
    for net, pad, rser, rpu, (hdr, hpin) in switches:
        assert ("U1", pad) in nodes(net)
        assert (rser, "2") in nodes(net)
        assert net_of(rser, "1") == net_of(hdr, hpin) == net_of(rpu, "2")
        assert net_of(rpu, "1") == "+3V3"


def test_power_button_bat54c_isolates_snvs_onoff_from_gated_3v3():
    assert parts()["D5"].value == "BAT54C"
    assert net_of("J12", "3") == net_of("D5", "3")
    assert ("U1", "1") in nodes("PWR_ONOFF") and ("D5", "1") in nodes("PWR_ONOFF")
    assert ("U1", "49") in nodes("BTN_PWR_SENS") and ("D5", "2") in nodes("BTN_PWR_SENS")
    assert ("R49", "2") in nodes("BTN_PWR_SENS") and net_of("R49", "1") == "+3V3"
    assert net_of("D5", "1") != net_of("D5", "2"), "ONOFF and BTN_PWR_SENS must not short together"


def test_no_two_som_signal_pads_share_a_net():
    power_nets = {"GND", "+3V3", "VDD_BAT", "VBUS_5V"}
    seen: Dict[str, str] = {}
    for (ref, pin), net in nl().pin_net().items():
        if ref != "U1":
            continue
        name = short(net)
        if name in power_nets or name.startswith("unconnected-"):
            continue
        assert name not in seen, f"SOM pads {seen[name]} and {pin} share net {name}"
        seen[name] = pin



# ---------------------------------------------------------------------------


def _run_alone() -> int:
    failed = 0
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Skip as exc:
            print(f"skip  {name}: {exc}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {name}: {exc}")
    print(f"test_pipboy_carrier: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


try:
    import pytest

    @pytest.fixture(autouse=True)
    def _skip_without_netlist():
        try:
            nl()
        except Skip as exc:
            pytest.skip(str(exc))
except ImportError:
    pass


if __name__ == "__main__":
    sys.exit(_run_alone())
