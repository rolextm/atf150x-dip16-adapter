#!/bin/sh
# program.sh image.svf  - program an ATF150x on the adapter with urjtag + DirtyJTAG
# Takes about 3 minutes. Success = "Scanned device output matched expected TDO values".
set -e
SVF="${1:?usage: program.sh image.svf}"
CABLE="${CABLE:-DirtyJTAG}"
SCRIPT=$(mktemp)
printf 'cable %s\ndetect\nsvf %s progress stop ref_freq=1000000\nquit\n' "$CABLE" "$SVF" > "$SCRIPT"
jtag "$SCRIPT"
rm -f "$SCRIPT"
