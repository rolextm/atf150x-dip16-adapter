# How it works, and what went wrong on the way

## Open-collector emulation

A CPLD output cannot be a true open collector, but it can be a **tri-state output that is only ever enabled
while it drives LOW**:

```
D0 = 'b'0;                       // data input of the macrocell is constant 0
D0.OE = SELECT & (<every address where the stored bit is 0>);
```

`1` in the PROM = output disabled = high impedance, `0` = output enabled = LOW. When /CE is inactive every
output is high impedance. For tri-state PROMs (82S123, 82S129) use `--output tri` instead.

`promgen.py` minimises the zero set of each output with espresso. The fitter folds the OR into helper
macrocells, which is why an ATF1502/1504 can do what a GAL cannot.

## Why not a GAL?

The first attempt used ATF22V10C GALs in the 16-pin socket, rotated 180 degrees. This works for simple
images, but:

* In a 16V8/20V8/22V10 the **output enable is a single product term**. An open-collector output whose zero
  set has several terms needs a helper macrocell. `23A05A1` needs 7 outputs + 3 helpers = 10 macrocells and
  just fits a 22V10; `23A03A1` needs far more than 10 macrocells (best split found: 18 pins) and does not fit at all.
* The GAL (DIP-20/24) does not fit a DIP-16 socket: pins have to be bent and wired, and every output pin
  that lands on a VCC or GND hole must be bent out.
* **Never join two outputs with a wire because their data happen to be equal.** For `23A05A1` the first GAL
  design drove Y1 and Y2 from one pin; they are equal in this ROM, but on the board they are two different
  signals (`CONF ALU S0` and `CONF ALU S2`). It worked on the bench, and was wrong. Check the *function* of
  the signal on the board, not only the truth table.

## Rev I and Rev J

* Rev I numbered the TQFP-44 clockwise: mirrored chip.
* Rev I had a PROM output on pin 37, an input-only pin.
* Rev J has pad *k* of the footprint on chip pin *k*, outputs only on I/O pins, and a pin assignment optimised
  for short tracks (`assign.py`). `gen_j.py` and `route_j.py` in `hardware/rev_j/generator/` are the
  scripts that produced the Rev J boards from Rev I; they are kept for reference and need the Rev I source
  and freerouting. The KiCad files are authoritative.

## Fit limits

ATF1502: 32 macrocells, 5 product terms each, 2 logic blocks. ATF1504: 64 macrocells. Of the demo images
the 32x8 ROMs fit a 1502, the 256x4 ones (128 to 160 terms plus helper nodes) need a 1504. Check the
`Total Macro cells used` and `Total Pts` lines in the `.fit` log.
