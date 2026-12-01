#!/usr/bin/env python3
"""verify_dump.py image.bin dump.bin  - compare a minipro read-back with the image.
Read back with:  MINIPRO_PROM_READ_DELAY_US=1000 minipro -p 82S123 -r dump.bin"""
import sys

img, dump = (open(p, 'rb').read() for p in sys.argv[1:3])
bad = [(a, img[a], dump[a]) for a in range(min(len(img), len(dump))) if img[a] != dump[a]]
if len(img) != len(dump):
    print(f'length differs: image {len(img)}, dump {len(dump)}')
for a, e, g in bad:
    print(f'addr {a:03o}: expected {e:03o} got {g:03o} (differs in bits {e ^ g:08b})')
print('OK, identical' if not bad and len(img) == len(dump) else f'{len(bad)} mismatching bytes')
sys.exit(bool(bad) or len(img) != len(dump))
