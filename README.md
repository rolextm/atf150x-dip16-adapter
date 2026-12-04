# ATF150x DIP-16 adapter – PROM & logic replacement

A small two-board stack that replaces a bipolar **DIP-16 PROM** (82S23, 82S123, 82S126, 82S129 …) or a
small 16-pin logic IC with an **ATF1502AS / ATF1504AS CPLD**. It plugs into the original socket, needs no
wires, and is programmed in-circuit-style over JTAG.

> **Not just PROMs:** in principle almost any DIP-16 (or smaller) logic IC – gates, muxes (e.g. 74S158),
> decoders, small state machines – can be replaced, as long as it fits the macrocell/product-term budget
> and the pinout of the adapter (see `docs/pinout.md`). Supply pins are fixed (VCC 16, GND 8); everything
> else is freely assignable. Outputs can be push-pull, tri-state or emulated open collector.

It was built to repair a **PDP-11/05 (KD11-B, M7260 microcode ROMs)**, whose open-collector PROMs are
dead or unobtainable. The key requirement: the replacement must behave like **real open collector** –
every output either sinks LOW or is high impedance, it never drives HIGH.

```
 PROM socket (DIP-16)  ->  bottom board (DIP-16 pins, straight tracks)
                           top board    (ATF150x TQFP-44, 2x 100 nF, 2x3 JTAG pads)
```

* PCB: 2 layers, 16.6 x 25.7 mm per board, EasyEDA project, JLCPCB Gerbers and KiCad 9 sources in `hardware/rev_j/`
* Chip: **ATF1502AS** (32 macrocells) or **ATF1504AS** (64 macrocells), 5 V parts, **TQFP-44 package only**
  (e.g. `ATF1502AS-10AU44`, `ATF1504AS-10AU44`; `-7`/`-15` speed grades and the industrial `AI44` suffix are the
  same footprint). Same footprint and pinout for both.
  The 3.3 V variants (**ATF1502ASV / ATF1504ASV**) are *not* suitable: the sockets supply 5 V and the
  fitter/JTAG device files in this repo target the 5 V `AS` parts.
* JTAG: 2x3 pads, 2.54 mm pitch (top row TDI, +5V, TDO / bottom row TMS, GND, TCK)

![Two adapters installed in a KD11-B (PDP-11/05)](docs/images/kd11b-installed.jpg)

*Two adapters in the microcode ROM sockets of a KD11-B.*

## What is in the repo

| Path | Contents |
|---|---|
| `hardware/rev_j/` | EasyEDA Pro project + JLCPCB Gerbers (as ordered), KiCad projects, `assign.json` (DIP pin -> TQFP pin) |
| `tools/promgen.py` | PROM image -> CUPL -> fit -> verify -> JED -> SVF in one command |
| `tools/jed2svf.py`, `tools/program.sh`, `tools/verify_dump.py` | SVF conversion, urjtag programming, read-back compare |
| `examples/` | Ready-to-burn demo images (see table), 74S158 logic replacement, self-test images |
| `docs/` | [Pinout](docs/pinout.md), [programming](docs/programming.md), [how it works / lessons](docs/how-it-works.md) |

## Assembly

The adapter is very tight height-wise: in a standard IC socket on a board in a UNIBUS backplane there is
very little room up to the next board (UNIBUS slot spacing). It fits, but with almost no clearance, so check
the fit before soldering.

I used **0.5 mm bronze wire** as the IC pins (any stiff wire of that size works):

1. Push 16 wire pieces into a **precision (turned-pin) socket** and cut them off very short above the socket.
2. Solder them to the **bottom board**.
3. Put the **top board** on top and solder it to the same 16 wire pieces.
4. Solder the ATF150x with **hot air**.
5. **Check every connection** (continuity, no shorts between neighbouring pins, VCC/GND) before use.

## JTAG connection

The 2x3 JTAG pads can be contacted with pogo pins held in a self-made clip, so nothing has to be soldered
to the adapter:

<img src="docs/images/jtag-pogo-clip.jpg" width="300" alt="Adapter in a 3D-printed clip with pogo pins on the JTAG pads">

## Demo images

All are DEC KD11-B (M7260) microcode ROMs. Every example folder has the `.bin` image, the CUPL source, the
JEDEC file, the SVF, the fitter log and the pin report.

| Image | PROM | Terms | ATF1502 | ATF1504 | Status |
|---|---|---|---|---|---|
| `23A03A1` | 32x8 open collector, ALU control (M7260 sheet 4) | 27 | fits | – | read back OK |
| `23A05A1` | 32x8 open collector (M7260 sheet 6) | 16 | fits | – | read back OK, **running in the machine** |
| `23A06A1` | 32x8 open collector, shift/rotate control (M7260 sheet 7) | 30 | fits | – | programmed (netlist verified), read-back pending |
| `23A11A1` | 32x8 open collector | 8 | fits | – | netlist verified only, never burned |
| `23A05A2` | 256x4 open collector (82S126) | 128 | does not fit | fits | netlist verified only |
| `23A10A2` | 256x4 open collector | 158 | does not fit | fits | read back OK (0 mismatches), **running in the machine** |
| `23A04A2` | 256x4 open collector | 160 | does not fit | fits | read back OK |
| `74S158` | quad 2:1 mux (logic replacement, DIP-16 pinout) | – | fits | pld only | tested in the minipro, **running in the machine** |
| `selftest` | OCLOW / OCHIGH bring-up patterns | – | fits | – | used to bring up the board |

"Netlist verified" means the fitted netlist was checked against the `.bin` for every address and both
/CE levels (0 mismatches). "Read back" means the burned adapter was read in a PROM programmer and
matched the image byte for byte. The examples were regenerated with `promgen.py`; they are functionally
identical to, but not byte-identical with, the images that were burned earlier.

## Quick start

Prerequisites (none of these are in the repo):

* `espresso` (Berkeley logic minimiser)
* WinCUPL + the Atmel fitters run under `wine` (set `WINCUPL=~/.wine/drive_c/Wincupl`)
* [whitequark/prjbureau](https://github.com/whitequark/prjbureau) for `util.fuseconv` (set `PRJBUREAU=/path/to/prjbureau`, needs `bitarray`)
* any JTAG programmer that can play SVF files. `tools/program.sh` uses `urjtag` and, for example, a [DirtyJTAG](https://github.com/jeanthom/DirtyJTAG) probe (Raspberry Pi Pico); set `CABLE=` for another one

```sh
# 32x8 open-collector PROM image -> fitted JED + SVF for the ATF1502
python3 tools/promgen.py examples/23A05A1/23A05A1.bin --type 82s123 --device 1502 --name 23A05A1 --outdir out

# 256x4 needs the bigger chip
python3 tools/promgen.py examples/23A10A2/23A10A2.bin --type 82s126 --device 1504 --name 23A10A2 --outdir out

# program (about 3 minutes) and read back
tools/program.sh out/23A05A1_1502.svf
minipro -p 82S123 -r dump.bin
python3 tools/verify_dump.py examples/23A05A1/23A05A1.bin dump.bin
```

`promgen.py` refuses to produce an SVF unless the design fits, the fitter kept every pin where
`assign.json` put it, and the fitted netlist reproduces the image exactly.

## Image format

One byte per word, little-endian bit order: **bit 0 of the byte = data pin 0** (D0 / Y1). A stored `0` makes
the output sink LOW (enabled), a stored `1` leaves it high impedance. For a 32x8 PROM the address is
`EDCBA` with `A` the least significant bit.

## Limits worth knowing

* **Open collector eats product terms.** Each output's enable is `SELECT & (all addresses where the bit is 0)`.
  An ATF1502 has 32 macrocells x 5 product terms, so about 130 terms total are realistic. 256x4 PROMs with
  ~130-160 terms need the **ATF1504**.
* **TQFP pins 37-40 are input-only** (GCLK1, OE1, GCLR, OE2/GCLK2). Rev I put a PROM output there and was
  therefore broken; Rev J avoids them.
* The CPLD runs at **5 V**. Check your probe's JTAG voltage: e.g. the DirtyJTAG's TDO input is 3.3 V, so check your level shifting.
* Reading the adapter in a PROM programmer works only because the programmer's pull-ups / sense levels turn
  a high-impedance output into a `1`.

## Output drive and speed

Approximate values from memory – **check the datasheets** before relying on them.

| Part | I_OL (low) | I_OH (high) | Propagation delay |
|---|---|---|---|
| 82S123 / 82S126 (open collector) | 16 mA | – | access time ~25-50 ns |
| 74S158 (totem pole) | 20 mA | -1 mA | ~4-6 ns typ., ~9-12 ns max |
| ATF1502AS / ATF1504AS (`-10`) | 8 mA | -4 mA | 10 ns max (`-7`: 7.5 ns) |

* The CPLD sinks less current than the originals. With normal TTL loads or a moderate pull-up this works
  (it runs in a PDP-11/05), but with strong pull-ups or many loads the LOW level may stay too high. Measure
  V_OL at the output; it should stay below about 0.4-0.5 V.
* Pins drive HIGH harder than the originals, so push-pull replacements (e.g. 74S158) are uncritical there.
* Timing is faster than a PROM and a bit slower than an S-TTL gate. Large 256x4 designs may add a few ns
  through fold-back/expander logic.
* The sum of all output currents per device is limited as well.

## License

[Beerware](LICENSE) – buy me a beer if we meet. DEC microcode images are excluded from this license.
