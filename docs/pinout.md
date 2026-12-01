# Pinout (Rev J)

## DIP-16 socket -> TQFP-44 (`hardware/rev_j/assign.json`)

| DIP | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TQFP | 42 | 44 | 2 | 5 | 8 | 10 | 12 | GND | 21 | 23 | 25 | 27 | 30 | 31 | 33 | +5 V |

Fixed pins of the ATF150x (TQFP-44): TDI 1, TMS 7, TCK 26, TDO 32; VCC 9/17/29/41; GND 4/16/24/36.
**Pins 37-40 (GCLK1, OE1, GCLR, OE2/GCLK2) are input-only** – never assign an output there.

## JTAG pads (2x3, 2.54 mm)

```
 TDI   +5V   TDO
 TMS   GND   TCK
```

## PROM types supported by `promgen.py`

DIP-16 pin numbers. Address bits LSB first, data bit 0 first.

| `--type` | Org. | Address (A0 ...) | /CE | Data (D0 ...) |
|---|---|---|---|---|
| `82s123` | 32x8 (82S23 OC / 82S123 tri-state) | 10, 11, 12, 13, 14 | 15 | 1, 2, 3, 4, 5, 6, 7, 9 |
| `82s126` | 256x4 (82S126 OC / 82S129 tri-state) | 5, 6, 7, 4, 3, 2, 1, 15 | 13, 14 | 12, 11, 10, 9 |

GND is DIP 8, VCC is DIP 16 for both. Add a type to `TYPES` in `promgen.py` for other 16-pin PROMs.
