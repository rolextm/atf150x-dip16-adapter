# Programming

Hardware: the adapter with a 5 V supply (PROM socket or bench supply), any JTAG programmer (the author used a
DirtyJTAG probe on a Pico, with `urjtag` on the host) on the 2x3 pads. Any tool that plays SVF works. The SVF files from `promgen.py` / `jed2svf.py` are already patched; the
two patches matter if you convert JEDEC files yourself.

```sh
tools/program.sh out/NAME_1502.svf      # ~3 minutes
```

which runs

```
cable DirtyJTAG
detect
svf NAME.svf progress stop ref_freq=1000000
```

Success is `Scanned device output matched expected TDO values` at 100 %.

## Gotchas (all hit in practice)

* **`ref_freq=1000000` is required.** Without it urjtag stops at the first `RUNTEST` ("Set the cable
  frequency with 'FREQUENCY <Hz>'"), programs nothing and the message that follows is misleading.
* **Verify mask patch.** The 32-bit configuration word at the end of the SVF does not read back identically
  and makes urjtag abort with `mismatch at position 0 for TDO`. `promgen.py` sets its `MASK` to `00000000`.
* **TAP reset at the end.** The SVF ends with `STATE RESET; RUNTEST 100 ms; STATE RESET` so the chip is
  certain to leave programming mode and start user logic.
* `TDO seems to be stuck at 0` or `USB read failed`: check supply, wiring, probe level shifting, then retry.
* ATF1504 may need an entry in urjtag's part list (`/usr/share/urjtag/atmel/PARTS`):
  `0001010100000100 atf1504 atf1504` (IDCODE `0x0150403F`; ATF1502 is `0x0150203F`).
* Converting JEDEC to SVF: `PYTHONPATH=$PRJBUREAU python3 -m util.fuseconv -d ATF1502AS in.jed out.svf`
  (use `ATF1504AS` for the 1504) and then apply the two patches above – or just use `tools/jed2svf.py`.
  An SVF for the wrong device fails at the IDCODE check.

## Verify

Put the adapter in a PROM programmer, select the matching profile (e.g. `82S123`) and read it back:

```sh
minipro -p 82S123 -r dump.bin
python3 tools/verify_dump.py examples/23A05A1/23A05A1.bin dump.bin
```

Open-collector outputs read as `1` only because of the programmer's pull-ups. If the read is always
`0F`/`FF`, the chip was not programmed or is still in programming mode.

## Bring-up

`examples/selftest/` has two 256x4 images: `OCLOW` (output Dk low when address bit Ak is 0, A0..A3) and
`OCHIGH` (A4..A7). They check every address and data pin of a new board.
