#!/usr/bin/env python3
"""jed2svf.py X.jed [1502|1504]  ->  X.svf (patched for urjtag, see docs/programming.md)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from promgen import make_svf

jed = sys.argv[1]
dev = sys.argv[2] if len(sys.argv) > 2 else '1502'
make_svf(jed, os.path.splitext(jed)[0] + '.svf', dev)
