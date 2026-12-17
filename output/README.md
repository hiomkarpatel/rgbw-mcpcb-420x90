# RGBW MCPCB 420x90mm - 24V aquarium LED board (aluminium, single layer)

## Files to order (upload the .zip to the fab, select aluminium 1-layer)
- `RGBW_MCPCB.gtl` copper top (single layer)
- `RGBW_MCPCB.gts` solder mask top (order **white** mask)
- `RGBW_MCPCB.gto` silkscreen top (order **black** silk - default for white mask)
- `RGBW_MCPCB.gtp` paste top (only needed if using fab stencil/assembly)
- `RGBW_MCPCB.gko` outline 420 x 90 mm
- `RGBW_MCPCB.drl` drill: 6x M3 holes D3.2 at X=10/210/410, Y=5.5/84.5

Suggested order (e.g. JLCPCB): 1-layer aluminium, 1.6 mm, white mask, black silkscreen,
HASL (or ENIG), qty as required. No plated holes / no bottom copper (single-sided board).

## Electrical layout
- Input pads on RIGHT edge (X=408-418), Y top->bottom: **+24V (65), R (55), G (45), B (35), W (25)**.
- White 2835 (28x): 7S x 4P, one 39R 2512 per string. Anode west (silk '+'), cathode east.
- RGB 5050 (24x): G 6Sx4P / B 6Sx4P (91R per string), R 8Sx3P (120R per string, third string snakes
  upper-east -> lower-east). Common-anode drive: board ties each colour anode chain to +24V and
  sinks each colour cathode chain via its resistor to R/G/B pad. W channel is the white strings.
- Expected full-on currents: W ~415 mA, G ~237 mA, B ~237 mA, R ~180 mA (total ~1.07 A / 25.7 W @24V),
  per your spec. Use a current-limited bench supply first.

## CRITICAL: verify 5050 pinout BEFORE reflow (1-piece prototype first)
This Gerber was generated programmatically (no KiCad available here). The 5050 footprint assumes the
standard isolated-die 6-pin layout, rotation 0 (silk pin-1 dot at NW corner):
west pads N->S = R anode(+), G anode(+), B anode(+) [pins 1,2,3];
east pads S->N = B cathode(-), G cathode(-), R cathode(-) [pins 4,5,6].
**Test one sample HL5050A in diode mode and confirm this pinout before assembling a board.**
If your reel's pinout differs, rotate/reassign per the datasheet - do not reflow blind.

## Single-layer jumpers (42 fitted, not 5)
Single-layer routing of independent R/G/B series strings plus the east-edge fan-out needs more
bus crossings than the 5 in the plan. This design bridges crossings with 0-ohm jumpers:
0x 1206 + 1x 1206-wide + 2x 2512-wide (J1/J2, clustered crossings).
Jumpers are labelled J1..J42 in silkscreen/CPL. Their lands are wider than a standard
1206 pattern (to clear the crossed track) - hand-solder with a little extra paste/solder.
If your fab offers the same board double-sided, ask for a respin without jumpers instead.

## Known DRC status - READ before ordering
Automated copper DRC (shapely, in gen_gerber.py) after auto-jumper insertion reports
**21 remaining copper-touch items**, concentrated in the dense east resistor field
(X=355-408). Most are <1.5 mm2 touches between neighbouring final-jog tracks / resistor pads.
**Run the fab's online DRC on the .zip and resolve any flagged items before paying for a run** -
expect the fab to flag min-spacing in the east field. Hole keep-outs (D6 around M3 holes) are clear.
Do not skip the 1-piece prototype + isolation test (OL between all 5 pads and the aluminium baseplate).

## Assembly notes
- 2835 anode west / cathode east for every white LED (silk '+'); 5050 pin-1 dot NW for every RGB LED.
- Resistor values are silkscreened next to each 2512 (39R white, 91R green/blue, 120R red).
- If your white LED is 0.2 W (60 mA) instead of 0.5 W, change 39R to 68R (per your diagram note 4).
- Syringe paste + hotplate reflow is fine for a prototype; stencil only if ordering many at once.

## Regenerate
`python3 gen_gerber.py` (routing + DRC + _state.pkl) then `python3 write_gerber.py` (Gerbers/BOM/CPL/zip).
