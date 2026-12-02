"""Sheet 3: MYIR MYC-Y6ULX-V2 SOM Unit 3 (eLCDIF parallel display) and
Unit 4 (USDHC1 holotape SD, full-duplex SAI1 I2S audio + FM tuner, flashlight PWM).

Spec sections 4.3, 4.4, 4.5 and 4.6.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import SOM_FP, note, sideways
from sheets.som_core import SOM_DESC


def draw(s: Schematic) -> None:
    # Unit 3: eLCDIF (pads 87..118)
    s.frame("U1C: SOM eLCDIF 16-bit RGB565 Display Bank (pads 87-118)", (g(10), g(14)), (g(156), g(186)))
    u1c = s.symbol("RobCo:MYC-Y6ULX-V2", "U1", "MYC-Y6ULX-V2", (g(82), g(88)), unit=3,
                   footprint=SOM_FP, ref_at=(g(-14), g(-26)), value_at=(g(2), g(-26)),
                   description=SOM_DESC)

    lcd_data = [
        ("87", "LCD_DATA0"), ("88", "LCD_DATA1"), ("89", "LCD_DATA2"), ("90", "LCD_DATA3"),
        ("91", "LCD_DATA4"), ("92", "LCD_DATA5"), ("93", "LCD_DATA6"), ("94", "LCD_DATA7"),
        ("96", "LCD_DATA8"), ("97", "LCD_DATA9"), ("98", "LCD_DATA10"), ("99", "LCD_DATA11"),
        ("100", "LCD_DATA12"), ("101", "LCD_DATA13"), ("102", "LCD_DATA14"), ("103", "LCD_DATA15"),
    ]
    for pin, net in lcd_data:
        s.global_label(u1c, pin, net, shape="output", stub=g(8))

    for pin, net in (("114", "LCD_RESET"), ("115", "LCD_VSYNC"), ("116", "LCD_HSYNC"),
                     ("117", "LCD_DE"), ("118", "LCD_PCLK")):
        s.global_label(u1c, pin, net, shape="output", stub=g(8))

    for pin in ("105", "106", "107", "108", "109", "110", "111", "112"):
        s.no_connect(u1c, pin)
    for pin in ("95", "104", "113"):
        sideways(s, u1c, pin, "GND", stub=g(4))

    note(s, "16-bit RGB565 on LCD_DATA0..15 (B0..4, G0..5, R0..4).\n"
            "LCD_DATA16..23 left unconnected (free of eMMC/USDHC2 overlap).", (g(14), g(178)))

    # Unit 4: USDHC1 + SAI1 (full-duplex TX/RX) + FM tuner control + Flashlight PWM (pads 119..140)
    s.frame("U1D: SOM USDHC1 Holotape, SAI1 I2S Audio/FM & Flashlight PWM (pads 119-140)",
            (g(164), g(14)), (g(310), g(186)))
    u1d = s.symbol("RobCo:MYC-Y6ULX-V2", "U1", "MYC-Y6ULX-V2", (g(236), g(88)), unit=4,
                   footprint=SOM_FP, ref_at=(g(-14), g(-20)), value_at=(g(2), g(-20)),
                   description=SOM_DESC)

    for pin, net, shape in (
        ("122", "SD1_DATA3", "bidirectional"),
        ("123", "SD1_DATA2", "bidirectional"),
        ("124", "SD1_DATA1", "bidirectional"),
        ("125", "SD1_DATA0", "bidirectional"),
        ("126", "SD1_CMD", "bidirectional"),
        ("127", "SD1_CLK", "output"),
    ):
        s.global_label(u1d, pin, net, shape=shape, stub=g(8))

    for pin in ("119", "120"):
        s.no_connect(u1d, pin)
    for pin in ("121", "128"):
        sideways(s, u1d, pin, "GND", stub=g(4))

    # Full-duplex SAI1 on CSI_DATA7/6/5/4 (ALT6): TX -> MAX98357A, RX <- Si4735 FM tuner
    s.global_label(u1d, "129", "I2S_DOUT", shape="output", stub=g(8))
    s.global_label(u1d, "130", "I2S_DIN", shape="input", stub=g(8))
    s.global_label(u1d, "131", "I2S_BCLK", shape="output", stub=g(8))
    s.global_label(u1d, "132", "I2S_LRCLK", shape="output", stub=g(8))
    # Holotape reel motor (DRV8837 IN1/IN2) + optical-head LED + Si4735 FM + Flashlight PWM
    s.global_label(u1d, "133", "HOLO_MOT_IN1", shape="output", stub=g(8))
    s.global_label(u1d, "134", "FM_RST_N", shape="output", stub=g(8))
    s.global_label(u1d, "135", "FM_INT_N", shape="input", stub=g(8))
    s.global_label(u1d, "136", "HOLO_MOT_IN2", shape="output", stub=g(8))
    s.global_label(u1d, "137", "FLASH_PWM", shape="output", stub=g(8))
    s.global_label(u1d, "138", "HOLO_LED", shape="output", stub=g(8))
    for pin in ("139", "140"):
        s.no_connect(u1d, pin)

    note(s, "USDHC1 (122-127): holotape FFC. SAI1 (129-132): MAX98357A TX + Si4735 RX.\n"
            "HOLO_MOT_IN1/2 (133/136), HOLO_LED (138), FM_RST/INT (134/135), FLASH_PWM (137).", (g(168), g(178)))
