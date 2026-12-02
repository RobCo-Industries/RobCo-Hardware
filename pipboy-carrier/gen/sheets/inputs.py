"""Sheet 7: All seven Pip-Boy physical controls on native MYC-Y6ULX-V2 GPIOs
(no I2C port expander needed), SNVS power-button isolation via D5 BAT54C,
and PWM external wrist flashlight LED driver (Q8 AO3400A + J15).

Spec section 4.6.
"""

from __future__ import annotations

from common import g
from sch import Placed, Schematic

from sheets.parts import (
    C0603, HDR, JST_PH2, R0603, R1206, SOT23, cap, note, res, sideways,
)


def _filter_line(s: Schematic, conn: Placed, pin: str, net: str, r_ser: str, r_pu: str,
                 c_flt: str | None, y_row: int, x_stagger: int = 0, x_pu: int = 52) -> None:
    """Route one contact: connector pin -> pull-up to +3V3 -> 1 kOhm series R -> optional 10 nF cap -> SOM GPIO."""
    px, py = conn.pin(pin)
    yr = g(y_row)
    x_node = g(x_pu)
    r1 = res(s, r_ser, "1k", (g(x_pu + 14), yr), horizontal=True, desc=f"1 kOhm series ESD/debounce resistor on {net}")
    if abs(py - yr) < 0.01:
        s.wire((px, py), r1.pin("1"))
    else:
        xm = px + g(4 + x_stagger)
        s.wire((px, py), (xm, py), (xm, yr), r1.pin("1"))

    # Pull-up on switch side (before 1 kOhm series resistor -> zero divider error when closed)
    r2 = res(s, r_pu, "10k", (x_node, yr - g(6)), desc=f"10 kOhm pull-up on {net} to gated +3V3")
    s.wire((x_node, yr), r2.pin("2"))
    s.junction((x_node, yr))
    s.power(r2, "1", "+3V3", stub=g(1))

    # Filtered GPIO side after 1 kOhm series resistor
    x_out = g(x_pu + 32)
    s.wire(r1.pin("2"), (x_out, yr))
    s.global_label_at(net, (x_out, yr), direction="right", shape="output")

    if c_flt:
        xc = g(x_pu + 24)
        c = cap(s, c_flt, "10n", (xc, yr + g(6)), desc=f"10 nF hardware RC debounce cap on {net}")
        s.wire((xc, yr), c.pin("1"))
        s.junction((xc, yr))
        s.power(c, "2", "GND", stub=g(1))


def _encoders(s: Schematic) -> None:
    s.frame("Four rotary encoders and list push button (J5, J8, J9, J10), RC filtered",
            (g(10), g(14)), (g(154), g(194)))

    j5 = s.symbol("Connector_Generic:Conn_01x05", "J5", "List knob", (g(24), g(44)), mirror="y",
                  footprint=HDR.format("1x05"), ref_at=(g(-4), g(-10)), value_at=(g(-4), g(-8)),
                  description="List rotary encoder + push button: 1 A, 2 COM (GND), 3 B, 4 PUSH, 5 COM (GND).")
    sideways(s, j5, "2", "GND", stub=g(3))
    sideways(s, j5, "5", "GND", stub=g(3))
    _filter_line(s, j5, "1", "LIST_A", "R40", "R80", "C40", y_row=28, x_stagger=6, x_pu=52)
    _filter_line(s, j5, "3", "LIST_B", "R41", "R81", "C41", y_row=44, x_stagger=0, x_pu=52)
    _filter_line(s, j5, "4", "LIST_PUSH", "R48", "R82", "C48", y_row=62, x_stagger=6, x_pu=52)

    j8 = s.symbol("Connector_Generic:Conn_01x03", "J8", "Submenu wheel", (g(24), g(90)), mirror="y",
                  footprint=HDR.format("1x03"), ref_at=(g(-4), g(-8)), value_at=(g(-4), g(-6)),
                  description="Submenu wheel encoder header, 1x3: 1 A, 2 COM (GND), 3 B.")
    sideways(s, j8, "2", "GND", stub=g(3))
    _filter_line(s, j8, "1", "SUB_A", "R42", "R83", "C42", y_row=82, x_stagger=4, x_pu=52)
    _filter_line(s, j8, "3", "SUB_B", "R43", "R84", "C43", y_row=100, x_stagger=4, x_pu=52)

    j9 = s.symbol("Connector_Generic:Conn_01x03", "J9", "Radio tuner", (g(24), g(130)), mirror="y",
                  footprint=HDR.format("1x03"), ref_at=(g(-4), g(-8)), value_at=(g(-4), g(-6)),
                  description="Radio tuner encoder header, 1x3: 1 A, 2 COM (GND), 3 B.")
    sideways(s, j9, "2", "GND", stub=g(3))
    _filter_line(s, j9, "1", "TUNE_A", "R44", "R85", "C44", y_row=122, x_stagger=4, x_pu=52)
    _filter_line(s, j9, "3", "TUNE_B", "R45", "R86", "C45", y_row=140, x_stagger=4, x_pu=52)

    j10 = s.symbol("Connector_Generic:Conn_01x03", "J10", "Volume wheel", (g(24), g(172)), mirror="y",
                   footprint=HDR.format("1x03"), ref_at=(g(-4), g(-8)), value_at=(g(-4), g(-6)),
                   description="Volume wheel encoder header, 1x3: 1 A, 2 COM (GND), 3 B.")
    sideways(s, j10, "2", "GND", stub=g(3))
    _filter_line(s, j10, "1", "VOL_A", "R46", "R87", "C46", y_row=164, x_stagger=4, x_pu=52)
    _filter_line(s, j10, "3", "VOL_B", "R47", "R88", "C47", y_row=182, x_stagger=4, x_pu=52)


def _mode_buttons_and_flashlight(s: Schematic) -> None:
    s.frame("5-position mode selector (J11) on SOM GPIOs", (g(162), g(14)), (g(310), g(104)))
    j11 = s.symbol("Connector_Generic:Conn_01x06", "J11", "Mode selector", (g(180), g(58)), mirror="y",
                   footprint=HDR.format("1x06"), ref_at=(g(-4), g(-12)), value_at=(g(-4), g(-10)),
                   description="5-position rotary mode selector: 1 COM (GND), 2 STAT, 3 INV, 4 DATA, 5 MAP, 6 RADIO.")
    sideways(s, j11, "1", "GND", stub=g(3))
    mode_specs = [
        ("2", "MODE_0", "R90", "R95", 26, 6),
        ("3", "MODE_1", "R91", "R96", 40, 10),
        ("4", "MODE_2", "R92", "R97", 60, 0),
        ("5", "MODE_3", "R93", "R98", 74, 10),
        ("6", "MODE_4", "R94", "R99", 90, 6),
    ]
    for pin, net, rser, rpu, y_row, x_stag in mode_specs:
        _filter_line(s, j11, pin, net, rser, rpu, None, y_row=y_row, x_stagger=x_stag, x_pu=210)

    # J12: Flashlight and Power buttons + BAT54C isolation for ONOFF + BTN_PWR_SENS
    s.frame("Flashlight and Power buttons (J12) with SNVS ONOFF isolation", (g(162), g(110)), (g(310), g(150)))
    j12 = s.symbol("Connector_Generic:Conn_01x03", "J12", "Light + Power", (g(180), g(130)), mirror="y",
                   footprint=HDR.format("1x03"), ref_at=(g(-4), g(-8)), value_at=(g(-4), g(-6)),
                   description="Buttons header: 1 COM (GND), 2 Flashlight, 3 Power (ONOFF wake + GPIO sense).")
    sideways(s, j12, "1", "GND", stub=g(3))
    _filter_line(s, j12, "2", "BTN_LIGHT", "R100", "R101", None, y_row=122, x_stagger=6, x_pu=210)

    d5 = s.symbol("Diode:BAT54C", "D5", "BAT54C", (g(246), g(138)),
                  footprint=SOT23, ref_at=(g(-3), g(-6)), value_at=(g(-3), g(-4)),
                  description="Dual common-cathode Schottky isolating SNVS ONOFF from gated +3V3 BTN_PWR_SENS.")
    s.wire(j12.pin("3"), (g(246), j12.pin("3")[1]), d5.pin("3"))
    s.label_at("BTN_PWR_SW", (g(206), j12.pin("3")[1]))

    s.global_label(d5, "1", "PWR_ONOFF", shape="output", stub=g(8))
    s.global_label(d5, "2", "BTN_PWR_SENS", shape="output", stub=g(16))
    r49 = res(s, "R49", "10k", (g(262), g(128)), desc="Pull-up on BTN_PWR_SENS to gated +3V3")
    s.wire((g(262), d5.pin("2")[1]), r49.pin("2"))
    s.junction((g(262), d5.pin("2")[1]))
    s.power(r49, "1", "+3V3", stub=g(1))

    # External Physical Wrist Flashlight LED Driver (PWM7_OUT -> AO3400A -> J15)
    s.frame("External Wrist Flashlight LED Driver (FLASH_PWM -> Q8 -> J15)", (g(162), g(156)), (g(310), g(194)))
    q8 = s.symbol("Transistor_FET:AO3400A", "Q8", "AO3400A", (g(228), g(178)),
                  footprint=SOT23, ref_at=(g(4), g(-2)), value_at=(g(4), g(0)),
                  description="Logic-level N-MOSFET low-side PWM switch for external wrist flashlight LED, SOT-23.")
    s.power(q8, "2", "GND", stub=g(2))

    # Gate drive: FLASH_PWM -> R110 (100 Ohm) -> Q8 gate, with R111 (100 kOhm) pull-down to GND
    r110 = res(s, "R110", "100R", (g(202), q8.pin("1")[1]), horizontal=True,
               desc="Gate current-limit resistor on FLASH_PWM into Q8")
    s.global_label(r110, "1", "FLASH_PWM", shape="input", stub=g(8))
    s.wire(r110.pin("2"), q8.pin("1"))

    r111 = res(s, "R111", "100k", (g(214), q8.pin("1")[1] + g(8)),
               desc="Gate pull-down keeping flashlight LED off during reset and SNVS standby")
    s.wire((g(214), q8.pin("1")[1]), r111.pin("1"))
    s.junction((g(214), q8.pin("1")[1]))
    s.power(r111, "2", "GND", stub=g(1))

    # High-side ballast R113 (18 Ohm 1206 0.5 W) from VSYS -> J15 pin 1 (LED+); J15 pin 2 (LED-) -> Q8 drain
    j15 = s.symbol("Connector_Generic:Conn_01x02", "J15", "Flashlight LED", (g(284), g(172)),
                   footprint=JST_PH2, ref_at=(g(4), g(-4)), value_at=(g(4), g(4)),
                   description="2-pin JST-PH external wrist flashlight LED header: 1 LED+ (VSYS via R113), 2 LED- (Q8 PWM).")
    r113 = res(s, "R113", "18R", (g(256), j15.pin("1")[1]), horizontal=True, fp=R1206,
               desc="18 Ohm 1206 (0.5 W) series ballast for external white flashlight LED (<=135 mA up to 5.5 V VSYS)")
    s.power(r113, "1", "VSYS", stub=g(2))
    s.wire(r113.pin("2"), j15.pin("1"))
    s.label_at("FLASH_LED_P", (g(268), j15.pin("1")[1]))

    s.wire(q8.pin("3"), j15.pin("2"))
    s.label_at("FLASH_LED_N", (g(254), j15.pin("2")[1]))

    note(s, "Powered from VSYS (~35 mA @ 3.7 V, ~105 mA @ 5 V USB, <=135 mA @ 5.5 V). PWM-dimmable, <1 uA off.",
         (g(166), g(191)))


def draw(s: Schematic) -> None:
    _encoders(s)
    _mode_buttons_and_flashlight(s)
