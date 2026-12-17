# 420 × 90 mm RGBW MCPCB — 24 V Aquarium LED Board

![Board preview](output/preview.png)

Single-layer aluminium LED board (420 × 90 mm, 1.6 mm, white mask) for a 24 V aquarium
RGBW light, driven by a standard 5-wire WiFi/BT RGBW controller
(+24 V, R, G, B, W — common-anode, PWM sink outputs).

Download the ready-to-order fab package: **[`output/RGBW_MCPCB_420x90_Gerber.zip`](output/RGBW_MCPCB_420x90_Gerber.zip)**
(`.gtl` copper, `.gts` mask, `.gto` silk, `.gtp` paste, `.gko` outline, `.drl` drill).

## Specifications

| Item | Value |
|---|---|
| Board | 420 × 90 × 1.6 mm aluminium MCPCB, 1-layer, white solder mask, black silk |
| Input | 24 V DC, 5 pads on right edge (X = 408–418): **+24V (Y=65), R (55), G (45), B (35), W (25)** |
| White LEDs | 28× 2835 6500K 0.5 W (top + bottom rows), wired **7S × 4P**, 4× 39 Ω 2512 (1 W) — ~415 mA full-on |
| RGB LEDs | 24× 5050 6-pin (middle 2 rows): **G 6S×4P** and **B 6S×4P** (4× 91 Ω each), **R 8S×3P** (3× 120 Ω) — G/B ~237 mA, R ~180 mA |
| Total peak | ~1.07 A / 25.7 W @ 24 V |
| Mounting | 6× M3 holes Ø3.2 mm at X = 10/210/410, Y = 5.5/84.5 (Ø6 keep-outs clear) |
| Bus jumpers | 42× 0 Ω (40× 1206 + 2× 2512 wide) bridging single-layer crossings, silk-labelled J1–J42 |

## Repository layout

```
gen_gerber.py       Routing + DRC checker (generates _state.pkl) - run first
write_gerber.py     Gerber/Excellon/BOM/CPL/README/zip writer - run second
output/
  RGBW_MCPCB_420x90_Gerber.zip   Fab upload package (6 files)
  RGBW_MCPCB.gtl/.gts/.gto/.gtp/.gko/.drl
  BOM.csv  CPL.csv  preview.png  README.md (fab-package notes)
```

Regenerate everything:

```bash
pip install shapely gerbonara
python3 gen_gerber.py     # routing, auto-jumpers, DRC report, _state.pkl
python3 write_gerber.py   # Gerbers + BOM/CPL/README + zip in output/
```

## Ordering (e.g. JLCPCB)

1-Layer aluminium, 1.6 mm, **white mask**, **black silkscreen**, HASL (or ENIG).
No plated holes and no bottom copper — it is a single-sided board.

## ⚠️ Read before ordering / assembling

1. **Verify the 5050 pinout first.** These Gerbers were generated programmatically (no KiCad
   on the generating machine) assuming the standard isolated-die 6-pin layout, rotation 0
   (silk pin-1 dot NW): west pads N→S = R+/G+/B+, east pads S→N = B−/G−/R−.
   Diode-test one sample HL5050A-3C-150MA and confirm before reflow — see `output/README.md`.
2. **Run the fab's online DRC on the zip.** The built-in checker (`gen_gerber.py`) reports
   21 remaining copper-touch items in the dense east resistor field (X = 355–408).
   Resolve anything the fab flags before paying for a run.
3. **Build 1 piece first.** Verify open circuit (OL) between all 5 pads and the aluminium
   baseplate, then test on a current-limited supply channel-by-channel
   (expected W ~415 mA, G ~237 mA, B ~237 mA, R ~180 mA full-on).
4. If your white LED is 0.2 W (60 mA) instead of 0.5 W, change the white resistors 39 Ω → 68 Ω.

## Assembly notes

- White 2835: anode west / cathode east on every part (silk `+` mark).
- RGB 5050: pin-1 dot NW on every part; rotation 0 everywhere (see CPL).
- Resistor values are silkscreened next to each 2512 (39R / 91R / 120R).
- Jumpers J1–J42: hand-fit; their lands are slightly wider than standard 1206 =
  extra paste/solder helps. J1/J2 are 2512-size for clustered crossings.
- Syringe paste + hotplate reflow works for prototypes.

## BOM summary

| Component | Package | Spec | Qty |
|---|---|---|---|
| White LED | 2835 SMD | Bridgelux 2835 6500K 0.5 W | 28 |
| RGB LED | 5050 6-pin | Solidlite HL5050A-3C-150MA (isolated) | 24 |
| White resistor | 2512 1 W | 39 Ω 1% (Yageo RC2512JK-0739RL) | 4 |
| Green / Blue resistors | 2512 1 W | 91 Ω 1% (100 Ω fallback OK) | 8 |
| Red resistor | 2512 1 W | 120 Ω 1% (Yageo RC2512FK-07120RL) | 3 |
| Bus jumpers | 1206 / 2512 0 Ω | Yageo AC1206FR-070RL or equiv. | 42 |

Full details in [`output/BOM.csv`](output/BOM.csv) and placements in [`output/CPL.csv`](output/CPL.csv).
