"""Sheet 5: Full-duplex SAI1 I2S Audio & Digital FM/AM/SW Radio Receiver:
  - U7 MAX98357A mono class-D speaker amp powered from VSYS with AUDIO_SD mute + J6 speaker
  - U8 Si4735-D60-GU broadcast FM/AM/SW/RDS tuner over I2C1 (0x11) feeding digital I2S
    into SAI1_RX_DATA (I2S_DIN), clocked by 32.768 kHz CMOS osc Y1, with u.FL antenna J14

Spec section 4.4 (Pip-Boy additions P3, P5 and the over-the-air FM radio).
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import (
    C0603, C0805, D_SOD523, FB0603, H_FIELDS, JST_PH2, OSC_SG210, R0603,
    SSOP24, TQFN16, UFL, cap, decoupling, note, res, sideways,
)


def _speaker_amp(s: Schematic) -> None:
    s.frame("I2S mono class-D speaker amplifier (MAX98357A on SAI1 TX)", (g(10), g(14)), (g(154), g(186)))
    u7 = s.symbol("RobCo:MAX98357A", "U7", "MAX98357A", (g(78), g(82)),
                  footprint=TQFN16, ref_at=(g(-10), g(-16)), value_at=(g(2), g(-16)),
                  description="Mono I2S class-D DAC + 3.2 W amplifier, 2.5-5.5 V, TQFN-16.")

    # Power from VSYS (pins 7 & 8 stacked) + decoupling
    s.power(u7, "7", "VSYS", stub=g(4))
    decoupling(s, "C30", "10u", (g(54), g(36)), "VSYS", fp=C0805, desc="MAX98357A bulk supply decoupling")
    decoupling(s, "C31", "100n", (g(68), g(36)), "VSYS", fp=C0603, desc="MAX98357A HF supply decoupling")

    # Ground (pins 3, 11, 15 stacked at same coordinate) + thermal pad 17
    s.wire(u7.pin("3"), (u7.pin("3")[0], u7.pin("3")[1] + g(4)),
           (u7.pin("17")[0], u7.pin("17")[1] + g(4)), u7.pin("17"))
    s.power_symbol("GND", (u7.pin("3")[0], u7.pin("3")[1] + g(4)))

    # I2S lines with 22 Ohm series damping resistors
    i2s_lines = [
        ("16", "R30", "I2S_BCLK", "AMP_BCLK"),
        ("14", "R31", "I2S_LRCLK", "AMP_LRCLK"),
        ("1", "R32", "I2S_DOUT", "AMP_DIN"),
    ]
    for pin, rref, net_in, net_pin in i2s_lines:
        py = u7.pin(pin)[1]
        r = res(s, rref, "22R", (g(46), py), horizontal=True,
                desc=f"22 Ohm series damping on {net_in} into MAX98357A")
        s.global_label(r, "1", net_in, shape="input", stub=g(6))
        s.wire(r.pin("2"), u7.pin(pin))
        s.label_at(net_pin, (g(56), py))

    # SD_MODE (pin 4): AUDIO_SD with 100 kOhm pull-down to GND (muted during reset & standby)
    sd_y = u7.pin("4")[1]
    r33 = res(s, "R33", "100k", (g(46), sd_y), horizontal=True,
              desc="Series bias into MAX98357A SD_MODE (selects Left+Right/2 mono mix at 3.3 V)")
    s.global_label(r33, "1", "AUDIO_SD", shape="input", stub=g(6))
    s.wire(r33.pin("2"), u7.pin("4"))
    r34 = res(s, "R34", "100k", (g(56), sd_y + g(10)), desc="Pull-down keeping MAX98357A muted on reset")
    s.wire((g(56), sd_y), r34.pin("1"))
    s.junction((g(56), sd_y))
    s.power(r34, "2", "GND", stub=g(1))

    # GAIN_SLOT (pin 2): floating (R35 DNP) -> +9 dB default gain; fit 0R for +12 dB or 100k for +15 dB
    r35 = res(s, "R35", "100k", (g(58), u7.pin("2")[1] + g(20)), dnp=True,
              desc="Optional MAX98357A gain strap to GND (DNP = +9 dB default; 0R = +12 dB, 100k = +15 dB)")
    s.wire(u7.pin("2"), (g(58), u7.pin("2")[1]), r35.pin("1"))
    s.power(r35, "2", "GND", stub=g(1))

    # Unused NC pins on TQFN-16 (pin 8 is stacked VDD with pin 7)
    for pin in ("5", "6", "12", "13"):
        s.no_connect(u7, pin)

    # Class-D bridge output EMI filter (ferrite beads + 220 pF shunt caps) -> 2-pin JST-PH J6
    p_y = g(72)
    n_y = g(92)
    fb1 = s.symbol("Device:FerriteBead", "FB1", "600R@100MHz", (g(108), p_y), rot=90, footprint=FB0603,
                   description="Class-D EMI ferrite bead on speaker OUTP, 0603, >=1 A.", **H_FIELDS)
    s.wire(u7.pin("9"), (g(98), u7.pin("9")[1]), (g(98), p_y), fb1.pin("1"))

    fb2 = s.symbol("Device:FerriteBead", "FB2", "600R@100MHz", (g(108), n_y), rot=90, footprint=FB0603,
                   description="Class-D EMI ferrite bead on speaker OUTN, 0603, >=1 A.", **H_FIELDS)
    s.wire(u7.pin("10"), (g(98), u7.pin("10")[1]), (g(98), n_y), fb2.pin("1"))

    j6 = s.symbol("Connector_Generic:Conn_01x02", "J6", "Speaker 8R", (g(140), g(82)),
                  footprint=JST_PH2, ref_at=(g(2), g(-6)), value_at=(g(2), g(6)),
                  description="2-pin JST-PH forearm speaker header, 8 Ohm 1 W. Bridge output, never ground.")
    s.wire(fb1.pin("2"), (g(128), p_y), (g(128), j6.pin("1")[1]), j6.pin("1"))
    s.wire(fb2.pin("2"), (g(128), n_y), (g(128), j6.pin("2")[1]), j6.pin("2"))

    c33 = cap(s, "C33", "220p", (g(118), p_y + g(14)), desc="Class-D EMI shunt cap on SPK+")
    s.wire((g(118), p_y), c33.pin("1"))
    s.junction((g(118), p_y))
    s.power(c33, "2", "GND", stub=g(1))
    c34 = cap(s, "C34", "220p", (g(124), n_y + g(14)), desc="Class-D EMI shunt cap on SPK-")
    s.wire((g(124), n_y), c34.pin("1"))
    s.junction((g(124), n_y))
    s.power(c34, "2", "GND", stub=g(1))

    note(s, "Powered from VSYS (2.5 V to 5.5 V), with no boost stage, to save battery.\n"
            "AUDIO_SD low mutes amp (<1 uA) for standby (P3). Never ground either speaker lead.",
         (g(14), g(176)))


def _fm_tuner(s: Schematic) -> None:
    s.frame("Digital I2S FM/AM/SW/RDS Radio Receiver (Si4735-D60-GU on I2C1 + SAI1 RX)",
            (g(160), g(14)), (g(310), g(186)))

    u8 = s.symbol("RF_AM_FM:Si4735-D60-GU", "U8", "Si4735-D60-GU", (g(232), g(84)),
                  footprint=SSOP24, ref_at=(g(-14), g(-24)), value_at=(g(4), g(-24)),
                  description="AM/FM/SW/LW + RDS broadcast receiver with digital I2S output on "
                              "DOUT/DFS/DCLK, I2C addr 0x11 (SEN=GND), SSOP-24.")

    # Power (+3V3 gated -> 0 uA in SNVS off), DBYP internal LDO cap, and GND/RFGND
    s.power(u8, "20", "+3V3", stub=g(3))
    s.power(u8, "21", "+3V3", stub=g(3))
    s.power(u8, "13", "GND", stub=g(3))
    s.power(u8, "14", "GND", stub=g(3))
    sideways(s, u8, "9", "GND", stub=g(4))

    decoupling(s, "C60", "100n", (g(212), g(36)), "+3V3", fp=C0603, desc="Si4735 VD digital decoupling")
    decoupling(s, "C61", "100n", (g(226), g(36)), "+3V3", fp=C0603, desc="Si4735 VA analog decoupling")

    # Pin 22 DBYP -> 100 nF bypass cap C64 to GND
    s.label(u8, "22", "FM_DBYP", stub=g(4))
    c64 = cap(s, "C64", "100n", (g(272), g(50)), desc="Si4735 DBYP internal regulator bypass capacitor")
    s.label(c64, "1", "FM_DBYP", stub=g(2))
    s.power(c64, "2", "GND", stub=g(1))

    # Control interface: I2C1 (addr 0x11 with SEN=GND), FM_RST_N (pull-down), FM_INT_N (100k pull-down)
    s.global_label(u8, "17", "I2C1_SCL", shape="input", stub=g(8))
    s.global_label(u8, "18", "I2C1_SDA", shape="bidirectional", stub=g(8))
    sideways(s, u8, "16", "GND", stub=g(4))

    s.global_label(u8, "15", "FM_RST_N", shape="input", stub=g(8))
    r108 = res(s, "R108", "10k", (g(174), g(42)), desc="Holds Si4735 in <10 uA reset until FM_RST_N=1")
    s.global_label(r108, "1", "FM_RST_N", shape="input", stub=g(2))
    s.power(r108, "2", "GND", stub=g(1))

    # GPO2/INT (pin 4): 100 kOhm pull-down guarantees GPO2=0 on ~RST rising edge (2-wire I2C boot)
    s.global_label(u8, "4", "FM_INT_N", shape="output", stub=g(8))
    r109 = res(s, "R109", "100k", (g(192), g(42)),
               desc="Pull-down ensuring GPO2=0 on ~RST rising edge for 2-wire I2C mode")
    s.global_label(r109, "1", "FM_INT_N", shape="passive", stub=g(2))
    s.power(r109, "2", "GND", stub=g(1))

    # Digital I2S interface (pins 1 DOUT, 2 DFS, 3 GPO3/DCLK) with 22 Ohm damping to SAI1
    s.label(u8, "1", "FM_DOUT", stub=g(5))
    s.label(u8, "2", "FM_DFS", stub=g(5))
    s.label(u8, "3", "FM_DCLK", stub=g(5))

    for idx, (rref, local_net, global_net, shape) in enumerate((
        ("R105", "FM_DOUT", "I2S_DIN", "output"),
        ("R106", "FM_DFS", "I2S_LRCLK", "input"),
        ("R107", "FM_DCLK", "I2S_BCLK", "input"),
    )):
        ry = g(126 + 12 * idx)
        r = res(s, rref, "22R", (g(206), ry), horizontal=True,
                desc=f"22 Ohm series damping between Si4735 {local_net} and SOM {global_net}")
        s.label(r, "1", local_net, stub=g(4))
        s.global_label(r, "2", global_net, shape=shape, stub=g(6))

    # External 32.768 kHz CMOS clock oscillator Y1 -> RCLK (pin 19), leaving GPO3 free for I2S DCLK
    s.label(u8, "19", "FM_RCLK", stub=g(5))
    y1 = s.symbol("Oscillator:SG-210STF", "Y1", "32.768kHz", (g(184), g(142)),
                  footprint=OSC_SG210, ref_at=(g(-4), g(-10)), value_at=(g(4), g(-10)),
                  description="32.768 kHz 3.3 V CMOS reference oscillator for Si4735 RCLK, 2.5x2.0 mm.")
    s.power(y1, "4", "+3V3", stub=g(2))
    s.power(y1, "2", "GND", stub=g(2))
    sideways(s, y1, "1", "+3V3", stub=g(3))
    s.label(y1, "3", "FM_RCLK", stub=g(4))
    decoupling(s, "C63", "100n", (g(168), g(142)), "+3V3", fp=C0603, desc="Y1 32.768 kHz oscillator decoupling")

    # RF Front-End: u.FL coaxial jack J14 -> ESD D6 + 270 nH shunt choke L3 + 1 nF AC coupler C62 -> FMI (pin 8)
    s.label(u8, "8", "FM_FMI", stub=g(5))
    j14 = s.symbol("Connector:Conn_Coaxial", "J14", "FM Ant u.FL", (g(294), g(134)),
                   footprint=UFL, ref_at=(g(-2), g(-8)), value_at=(g(-2), g(-6)),
                   description="u.FL RF coaxial jack for Pip-Boy whip or hidden cuff wire FM antenna.")
    s.power(j14, "2", "GND", stub=g(2))
    ant_y = j14.pin("1")[1]

    c62 = cap(s, "C62", "1n", (g(260), ant_y), desc="FM antenna DC-blocking RF coupling cap into FMI")
    s.label(c62, "1", "FM_FMI", stub=g(2))
    s.label(c62, "2", "FM_ANT", stub=g(2))

    s.wire(j14.pin("1"), (g(274), ant_y))
    s.label_at("FM_ANT", (g(274), ant_y))

    l3 = s.symbol("Device:L", "L3", "270n", (g(282), ant_y + g(10)), footprint=FB0603,
                  ref_at=(g(2), g(-1)), value_at=(g(2), g(1)),
                  description="270 nH RF shunt choke for FM antenna matching & DC discharge, 0603.")
    s.wire((g(282), ant_y), l3.pin("1"))
    s.junction((g(282), ant_y))
    s.power(l3, "2", "GND", stub=g(1))

    d6 = s.symbol("Device:D_TVS", "D6", "PESD5V0U1UL", (g(274), ant_y + g(10)), rot=270, footprint=D_SOD523,
                  ref_at=(g(-5), g(0)), value_at=(g(-10), g(2)),
                  description="Low-capacitance (<1 pF) RF ESD diode on the FM antenna port, SOD-523.")
    s.wire((g(274), ant_y), d6.pin("1"))
    s.junction((g(274), ant_y))
    s.power(d6, "2", "GND", stub=g(1))

    # Unused pins: GPO1 (internal pull-up=1 for I2C boot), AMI, analog ROUT/LOUT, and NC pins
    for pin in ("5", "6", "7", "10", "11", "12", "23", "24"):
        s.no_connect(u8, pin)

    note(s, "I2C address 0x11 (SEN=GND). GPO1 float (int pull-up) + GPO2 100k PD select 2-wire I2C at reset.\n"
            "Digital I2S audio enters SAI1_RX_DATA (I2S_DIN) so software mixes live FM with UI SFX to U7.",
         (g(164), g(176)))


def draw(s: Schematic) -> None:
    _speaker_amp(s)
    _fm_tuner(s)
