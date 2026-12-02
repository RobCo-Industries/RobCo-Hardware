"""Footprints and small drawing helpers shared by the Pip-Boy Carrier sheets.

Every stock footprint named here exists in the KiCad 10.0.8 stock libraries.
The MYC-Y6ULX-V2 SOM uses our own footprint in lib/RobCo.pretty.
"""

from __future__ import annotations

from typing import Optional

from common import g
from sch import Placed, Schematic

R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
RPACK4 = "Resistor_SMD:R_Array_Convex_4x0603"
L_PWR = "Inductor_SMD:L_1210_3225Metric"
FB0603 = "Inductor_SMD:L_0603_1608Metric"
FUSE_SMD = "Fuse:Fuse_1206_3216Metric"
SOD123 = "Diode_SMD:D_SOD-123"
D_SOD523 = "Diode_SMD:D_SOD-523"
SMA = "Diode_SMD:D_SMA"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"
VQFN16 = "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm"
TQFN16 = "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm"
VSON10 = "Package_SON:Texas_DRC0010J_ThermalVias"
TSSOP20 = "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
SSOP24 = "Package_SO:SSOP-24_3.9x8.7mm_P0.635mm"
OSC_SG210 = "Oscillator:Oscillator_SMD_SeikoEpson_SG210-4Pin_2.5x2.0mm"
UFL = "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical"
USBC_16P = "Connector_USB:USB_C_Receptacle_G-Switch_GT-USB-7051x"
FPC40 = "Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"
FFC14 = "Connector_FFC-FPC:Hirose_FH12-14S-0.5SH_1x14-1MP_P0.50mm_Horizontal"
FFC18 = "Connector_FFC-FPC:Hirose_FH12-18S-0.5SH_1x18-1MP_P0.50mm_Horizontal"
SD_SOCKET = "Connector_Card:SD_Hirose_DM1AA_SF_PEJ82"
JST_PH2 = "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical"
JST_PH3 = "Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical"
HDR = "Connector_PinHeader_2.54mm:PinHeader_{}_P2.54mm_Vertical"
SW_DIP2 = "Button_Switch_SMD:SW_DIP_SPSTx02_Slide_Copal_CHS-02B_W7.62mm_P1.27mm"
SW_TACT = "Button_Switch_SMD:SW_SPST_TL3342"
CR1220 = "Battery:Battery_Panasonic_CR1220-VCN_Vertical_CircularHoles"
TP_PAD = "TestPoint:TestPoint_Pad_D1.5mm"
M25_HOLE = "MountingHole:MountingHole_2.7mm_M2.5_Pad_Via"
SOM_FP = "RobCo:MYC-Y6ULX-V2_37x39mm_P1.0mm"

POWER_LIBS = {
    "VBUS_5V": "RobCo",
    "VSYS": "RobCo",
    "VBAT": "RobCo",
    "VDD_BAT": "RobCo",
    "SD_3V3": "RobCo",
}

RIGHT = dict(ref_at=(g(2), g(-1)), value_at=(g(2), g(1)))
H_FIELDS = dict(ref_at=(g(3), g(-2)), value_at=(g(3), g(3)))


def res(s: Schematic, ref: str, value: str, at, horizontal: bool = False, fp: str = R0603,
        dnp: bool = False, desc: str = "", **kw) -> Placed:
    fields = dict(H_FIELDS if horizontal else RIGHT)
    fields.update(kw)
    return s.symbol("Device:R", ref, value, at, rot=90 if horizontal else 0, footprint=fp, dnp=dnp,
                    description=desc, **fields)


def cap(s: Schematic, ref: str, value: str, at, fp: str = C0603, dnp: bool = False,
        desc: str = "", **kw) -> Placed:
    fields = dict(RIGHT)
    fields.update(kw)
    return s.symbol("Device:C", ref, value, at, footprint=fp, dnp=dnp, description=desc, **fields)


def decoupling(s: Schematic, ref: str, value: str, at, rail: str, fp: str = C0603,
               dnp: bool = False, desc: str = "", **kw) -> Placed:
    c = cap(s, ref, value, at, fp=fp, dnp=dnp, desc=desc, **kw)
    s.power(c, "1", rail, stub=g(1))
    s.power(c, "2", "GND", stub=g(1))
    return c


def testpoint(s: Schematic, ref: str, net: str, at, fp: str = TP_PAD, rot: int = 0,
              desc: str = "") -> Placed:
    fields = dict(ref_at=(g(2), g(-3)), value_at=(g(2), g(-1))) if rot == 0 else \
        dict(ref_at=(g(6), g(1)), value_at=(g(8), g(3)))
    return s.symbol("Connector:TestPoint", ref, net, at, rot=rot, footprint=fp,
                    description=desc or f"Test point on {net}", **fields)


def sideways(s: Schematic, part: Placed, pin: str, net: str, stub: float = g(3)) -> None:
    end, d = s._stub(part, pin, stub)
    left = d == "left"
    s.power_symbol(net, end, rot=90 if left else 270,
                   value_at=(-g(4 + len(net)), 0) if left else (g(3), -0.6 if net == "GND" else 0))


def note(s: Schematic, body: str, at, size: Optional[float] = None) -> None:
    s.text(body, at, size=size or 1.27)
