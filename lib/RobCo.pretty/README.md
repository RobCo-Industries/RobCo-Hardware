# RobCo footprints

Own footprints go here, one `.kicad_mod` file each. Each project's `fp-lib-table` reaches this folder as the library `RobCo` through `${KIPRJMOD}/../../lib/RobCo.pretty`, so the CI image finds it with the checkout.

| Footprint | Part | Dimensions, all to verify |
|---|---|---|
| `Fuse_PTC_Radial_W10.0mm_T3.5mm_P5.10mm` | Terminal controller F1, radial PTC fuse, 1.1 A hold, 60 V, such as Littelfuse RXEF110. Pip-Boy HAT F1, 0.9 A hold, such as Bourns MF-R090: body width about 7.4 mm, to verify, inside this outline | Body 10.0 x 3.5 mm, leads 5.1 mm apart, drill 1.0 mm |
| `Fuse_PTC_Radial_W7.4mm_T3.0mm_P5.10mm` | Terminal controller F2, radial PTC fuse, 200 mA hold, 60 V, such as Bourns MF-R020 | Body 7.4 x 3.0 mm, leads 5.1 mm apart, drill 0.8 mm |
| `RotaryEncoder_Bourns_PEC11R-Switch_Vertical` | No board uses it now: the Pip-Boy HAT puts its encoders in the case, on headers. Kept for a Bourns PEC11R-4215F-S0024 class encoder with push soldered to a board | Pads of the stock Alps EC11E switch footprint: A, C, B on 2.5 mm, S1 and S2 5.0 mm apart, 14.5 mm across, two lugs 11.2 mm apart. Body 12.4 x 13.4 mm |
| `PAM8302A_Module_In1x05_P2.54mm_Out1x02_P3.50mm` | WARNING: drawn from memory. Redraw it from the real module before any board is ordered. M1 of both boards, PAM8302A breakout module | Input row: 5 pins on 2.54 mm. Output pair: 2 pads on 3.5 mm for the module's speaker terminal, on the opposite edge, 15.24 mm from the input row. Module outline 17.78 x 20.32 mm. Drill 1.0 mm inputs, 1.3 mm outputs |
| `MYC-Y6ULX-V2_37x39mm_P1.0mm` | Pip-Boy carrier U1, MYIR MYC-Y6ULX-V2 System-on-Module (i.MX 6ULL) | Body 37.0 x 39.0 mm, 140 castellated SMD pads on 1.0 mm pitch, 2.0 mm corner inset: left 1 to 36, bottom 37 to 70, right 71 to 106, top 107 to 140. Pad size 1.60 x 0.65 mm, proposed. Check it against MYIR's footprint and reflow guide before ordering |
| `SW_Detector_Alps_SPVT110101` | Pip-Boy cartridge SW1, Alps Alpine SPVT110101 horizontal 2-way lever SMD detector switch, SPST-NO | Body 4.7 x 3.5 x 1.5 mm, 2-way wiping lever reaches 1.8 mm past front edge. Two 0.90 x 1.10 mm signal pads on the rear edge and two side mechanical anchor tabs, proposed. Check against the Alps SPVT11 datasheet before ordering |

`PAM8302A_Module_In1x05_P2.54mm_Out1x02_P3.50mm` pads match the symbol `PAM8302A_Module` pin for pin: 1 VIN, 2 GND, 3 SD, 4 A+, 5 A- on the input row, 6 OUT+, 7 OUT- on the output edge. The pin order on each edge is assumed, to verify.

Every dimension comes from memory of a data sheet or a module photo. Check each one against the part you buy. None has a 3D model.
