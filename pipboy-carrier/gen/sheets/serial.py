"""Sheet 8: UART1 3.3 V debug console (J4), I2C1 expansion header (J13),
mounting holes (H1-H4) and supply/signal test points (TP1-TP10).

Spec section 4.7.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import HDR, M25_HOLE, note, res, sideways, testpoint


def draw(s: Schematic) -> None:
    # UART1 debug console J4 (FTDI 3.3 V 1x06 pinout matching pipboy-hat)
    s.frame("UART1 3.3 V debug console (J4)", (g(10), g(14)), (g(110), g(72)))
    j4 = s.symbol("Connector_Generic:Conn_01x06", "J4", "Serial 3.3V", (g(26), g(38)), mirror="y",
                  footprint=HDR.format("1x06"), ref_at=(g(-4), g(-12)), value_at=(g(-4), g(-10)),
                  description="3.3 V UART1 console header (FTDI pinout): 1 GND, 4 RXD, 5 TXD. 3.3 V ONLY.")
    sideways(s, j4, "1", "GND", stub=g(4))
    for pin in ("2", "3", "6"):
        s.no_connect(j4, pin)
    r73 = res(s, "R73", "470R", (g(50), j4.pin("4")[1]), horizontal=True,
              desc="470 Ohm current-limiting resistor on UART1 RXD (matches MYIR base board)")
    s.wire(j4.pin("4"), r73.pin("1"))
    s.global_label(r73, "2", "UART_RX", shape="output", stub=g(6))
    r72 = res(s, "R72", "470R", (g(50), j4.pin("5")[1] + g(7)), horizontal=True,
              desc="470 Ohm current-limiting resistor on UART1 TXD (matches MYIR base board)")
    s.wire(j4.pin("5"), (g(36), j4.pin("5")[1]), (g(36), r72.pin("1")[1]), r72.pin("1"))
    s.global_label(r72, "2", "UART_TX", shape="input", stub=g(6))
    note(s, "3.3 V TTL ONLY, 115200 8N1. Pin 3 (VCC) left unconnected.", (g(14), g(66)))

    # I2C1 expansion header J13
    s.frame("I2C1 expansion header (J13)", (g(118), g(14)), (g(214), g(72)))
    j13 = s.symbol("Connector_Generic:Conn_01x04", "J13", "I2C1 Exp", (g(136), g(42)), mirror="y",
                   footprint=HDR.format("1x04"), ref_at=(g(-4), g(-10)), value_at=(g(-4), g(-8)),
                   description="Optional I2C1 expansion header: 1 +3V3, 2 GND, 3 SDA, 4 SCL.")
    sideways(s, j13, "1", "+3V3", stub=g(4))
    sideways(s, j13, "2", "GND", stub=g(4))
    s.global_label(j13, "3", "I2C1_SDA", shape="bidirectional", stub=g(16))
    s.global_label(j13, "4", "I2C1_SCL", shape="bidirectional", stub=g(40))
    r71 = res(s, "R71", "2k2", (g(150), g(30)), desc="I2C1 SDA 2.2 kOhm pull-up to +3V3")
    s.wire((g(150), j13.pin("3")[1]), r71.pin("2"))
    s.junction((g(150), j13.pin("3")[1]))
    s.power(r71, "1", "+3V3", stub=g(1))
    r70 = res(s, "R70", "2k2", (g(174), g(30)), desc="I2C1 SCL 2.2 kOhm pull-up to +3V3")
    s.wire((g(174), j13.pin("4")[1]), r70.pin("2"))
    s.junction((g(174), j13.pin("4")[1]))
    s.power(r70, "1", "+3V3", stub=g(1))
    note(s, "For future Pip-Boy sensors or I2C debugging.", (g(122), g(66)))

    # Test points TP1..TP10
    s.frame("Power rail and signal test points (TP1-TP10)", (g(10), g(80)), (g(214), g(124)))
    rails = [
        ("TP1", "VBUS_5V"), ("TP2", "VSYS"), ("TP3", "VBAT"), ("TP4", "+3V3"),
        ("TP5", "VDD_BAT"), ("TP6", "GND"), ("TP10", "SD_3V3"),
    ]
    for i, (ref, rail) in enumerate(rails):
        x = g(24 + i * 20)
        tp = testpoint(s, ref, rail, (x, g(100)))
        s.power(tp, "1", rail, stub=g(5))
    sigs = [("TP7", "PMIC_ON_REQ"), ("TP8", "I2C1_SDA"), ("TP9", "I2C1_SCL")]
    for i, (ref, net) in enumerate(sigs):
        x = g(164 + i * 18)
        tp = testpoint(s, ref, net, (x, g(100)))
        s.global_label(tp, "1", net, shape="passive", stub=g(2))

    # Mounting holes H1..H4
    s.frame("Mechanical mounting holes (M2.5, grounded)", (g(10), g(128)), (g(120), g(154)))
    for i in range(1, 5):
        h = s.symbol("Mechanical:MountingHole_Pad", f"H{i}", "M2.5", (g(24 + (i - 1) * 24), g(146)),
                     footprint=M25_HOLE, ref_at=(g(-4), g(-5)), value_at=(g(2), g(-5)),
                     description="M2.5 grounded mounting hole for Pip-Boy forearm cuff.")
        s.power(h, "1", "GND", stub=g(2))
