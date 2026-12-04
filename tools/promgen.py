#!/usr/bin/env python3
"""promgen.py - PROM image -> CUPL source -> fitted JEDEC/SVF for the ATF150x PROM adapter.

    promgen.py image.bin --type 82s123 --device 1502 --name 23A03A1 [--output oc|tri] [--outdir DIR]

Steps: minimise (espresso) -> write .pld -> WinCUPL/fitter under wine -> check pin
assignment -> verify the fitted netlist against the image -> JED -> SVF (patched).

Open collector ("oc") is emulated the only way that is exact on this hardware:
    Dk = 'b'0;  Dk.OE = SELECT & <stored bit is 0>
so every output either sinks LOW or is high impedance, it never drives HIGH.
"""
import argparse, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSIGN = os.path.join(HERE, '..', 'hardware', 'rev_j', 'assign.json')

# DIP-16 pin numbers of the PROM socket. addr: LSB first. data: bit 0 first.
TYPES = {
    '82s123': dict(words=32, addr=[10, 11, 12, 13, 14], ce=[15], data=[1, 2, 3, 4, 5, 6, 7, 9],
                   doc='32x8 (82S23 = open collector, 82S123 = tri-state)'),
    '82s126': dict(words=256, addr=[5, 6, 7, 4, 3, 2, 1, 15], ce=[13, 14], data=[12, 11, 10, 9],
                   doc='256x4 (82S126 = open collector, 82S129 = tri-state)'),
}
DEVICES = {'1502': ('f1502isptqfp44', 'ATF1502AS', 0x0150203f),
           '1504': ('f1504isptqfp44', 'ATF1504AS', 0x0150403f)}


def minimise(data, t, bit):
    n = len(t['addr'])
    pla = [f'.i {n}', '.o 1', '.type fr']
    for a in range(t['words']):
        pla.append(''.join(str(a >> i & 1) for i in range(n)) + ' ' + ('1' if not data[a] >> bit & 1 else '0'))
    pla.append('.e')
    out = subprocess.run(['espresso'], input='\n'.join(pla), capture_output=True, text=True, check=True).stdout
    terms = []
    for l in out.splitlines():
        if l and l[0] in '01-' and ' ' in l:
            lits = [('' if c == '1' else '!') + f'A{i}' for i, c in enumerate(l.split()[0]) if c != '-']
            terms.append('(' + ' & '.join(lits) + ')' if lits else "'b'1")
    return terms


def signals(t):
    s = {p: f'A{i}' for i, p in enumerate(t['addr'])}
    if len(t['ce']) == 1:
        s[t['ce'][0]] = 'nCE'
    else:
        s.update({p: f'nCE{i + 1}' for i, p in enumerate(t['ce'])})
    s.update({p: f'D{i}' for i, p in enumerate(t['data'])})
    return s


def write_pld(path, name, t, dev, mode, data):
    amap = {int(k): v for k, v in json.load(open(ASSIGN)).items()}
    sig = signals(t)
    nce = ' & '.join('!' + n for n in sig.values() if n.startswith('nCE'))
    o = [f'Name     {name};', f'PartNo   {name};', 'Date     01/01/2026;', 'Revision 01;',
         'Designer X;', 'Company  X;', 'Assembly PROM_ADAPTER_REVJ;', 'Location NONE;',
         f'Device   {DEVICES[dev][0]};', '', f'/* {t["doc"]}; mode {mode}; pins per hardware/rev_j/assign.json */']
    for p, s in sorted(sig.items(), key=lambda x: x[1]):
        o.append(f'PIN {amap[p]:2d} = {s};   /* PROM pin {p} */')
    o += ['', f'SELECT = {nce};', '']
    total = 0
    for b in range(len(t['data'])):
        terms = minimise(data, t, b)
        total += len(terms)
        o.append(f'/* D{b}: {len(terms)} product terms (output LOW) */')
        if mode == 'oc':
            o.append(f"D{b} = 'b'0;")
            o.append(f'D{b}.OE = SELECT & (\n    ' + ' #\n    '.join(terms) + '\n);' if terms else f"D{b}.OE = 'b'0;")
        else:
            o.append(f'D{b} = !(\n    ' + ' #\n    '.join(terms) + '\n);' if terms else f"D{b} = 'b'1;")
            o.append(f'D{b}.OE = SELECT;')
        o.append('')
    open(path, 'w').write('\n'.join(o))
    return total, {amap[p]: s for p, s in sig.items()}


def run_cupl(pld, dev, outdir):
    wc = os.environ.get('WINCUPL', os.path.expanduser('~/.wine/drive_c/Wincupl'))
    env = dict(os.environ, WINEDEBUG='-all')
    r = subprocess.run(['wine', f'{wc}/Shared/cupl.exe', '-m1lxfjnabe', '-u', f'{wc}/Shared/Atmel.dl',
                        os.path.basename(pld)], cwd=outdir, env=env, capture_output=True, text=True)
    fit = pld[:-4] + '.fit'
    ok = os.path.exists(fit) and 'Design FITS' in open(fit, errors='replace').read()
    return ok, r.stdout[-400:]


def check_pins(base, want):
    got = {}
    for l in open(base + '.pin', errors='replace'):
        m = re.match(r'^(\S+)\s*:\s*(\d+)\s*$', l)
        if m:
            got[m[1]] = int(m[2])
    bad = [(s, p, got.get(s)) for p, s in want.items() if got.get(s) != p]
    return bad


def read_tt3(base):
    lines = open(base + '.tt3').read().splitlines()
    ilb = next(l for l in lines if l.startswith('.ilb')).split()[1:]
    ob = next(l for l in lines if l.startswith('.ob')).split()[1:]
    rows = [l.split() for l in lines if l and l[0] in '01-' and len(l.split()) == 2]
    return ilb, ob, rows


def verify(base, name, t, mode, data):
    ilb, ob, rows = read_tt3(base)
    ces = [n for n in ilb if n.startswith('nCE')]
    bad = 0
    for ce in (0, 1):
        for a in range(t['words']):
            env = {f'A{i}': a >> i & 1 for i in range(len(t['addr']))}
            env.update({n: ce for n in ces})
            val = {}
            for _ in range(4):  # internal nodes (feedback) settle within a few passes
                full = dict(env, **{n: v for n, v in val.items() if n not in env})
                on, off = {n: 0 for n in ob}, {n: 0 for n in ob}
                for inp, out in rows:
                    if all(c == '-' or int(c) == full.get(n, 0) for c, n in zip(inp, ilb)):
                        for n, c in zip(ob, out):
                            if c == '1':
                                on[n] = 1
                            elif c == '0':
                                off[n] = 1
                has_off = {n: any(r[1][i] == '0' for r in rows) for i, n in enumerate(ob)}
                has_on = {n: any(r[1][i] == '1' for r in rows) for i, n in enumerate(ob)}
                val = {n: (on[n] if has_on[n] or not has_off[n] else 1 - off[n]) for n in ob}
            for b in range(len(t['data'])):
                bit = data[a] >> b & 1
                if mode == 'oc':
                    exp_oe, exp_d = int(ce == 0 and bit == 0), 0
                    oe, d = val.get(f'D{b}.OE', 0), val.get(f'D{b}', 0)
                    if oe != exp_oe or d != exp_d:
                        bad += 1
                else:
                    oe, d = val.get(f'D{b}.OE', 0), val.get(f'D{b}', 0)
                    if oe != int(ce == 0) or (ce == 0 and d != bit):
                        bad += 1
    return bad


def make_svf(jed, svf, dev):
    pb = os.environ.get('PRJBUREAU', '/tmp/pb')
    env = dict(os.environ, PYTHONPATH=pb)
    subprocess.run([sys.executable, '-m', 'util.fuseconv', '-d', DEVICES[dev][1], jed, svf],
                   env=env, check=True)
    s = open(svf).read()
    idc = f'{DEVICES[dev][2]:08x}'

    def patch(m):
        return m.group(0) if m.group(1) == idc else m.group(0)[:-len('ffffffff);')] + '00000000);'
    # The 32-bit configuration word does not read back identically; ignore it in the verify.
    s = re.sub(r'SDR 32 TDI \(([0-9a-f]{8})\)\s+TDO \(\1\)\s+MASK \(ffffffff\);', patch, s)
    # ATF1504: bit 165 of the 166-bit verify word is not stable on readback; mask it as well.
    s = s.replace('MASK (3' + 'f' * 41 + ');', 'MASK (1' + 'f' * 41 + ');')
    s += '// TAP reset\nSTATE RESET;\nSTATE IDLE;\nRUNTEST 100E-3 SEC;\nSTATE RESET;\n'
    open(svf, 'w').write(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('image')
    ap.add_argument('--type', choices=TYPES, required=True)
    ap.add_argument('--device', choices=DEVICES, default='1502')
    ap.add_argument('--output', choices=('oc', 'tri'), default='oc')
    ap.add_argument('--name')
    ap.add_argument('--outdir', default='.')
    ap.add_argument('--no-fit', action='store_true', help='only write the .pld')
    a = ap.parse_args()

    t = TYPES[a.type]
    data = open(a.image, 'rb').read()
    if len(data) != t['words']:
        sys.exit(f'{a.image}: {len(data)} bytes, {a.type} needs {t["words"]}')
    name = a.name or os.path.splitext(os.path.basename(a.image))[0]
    os.makedirs(a.outdir, exist_ok=True)
    base = os.path.join(a.outdir, f'{name}_{a.device}')
    terms, want = write_pld(base + '.pld', f'{name}_{a.device}', t, a.device, a.output, data)
    print(f'{name}: {terms} product terms')
    if a.no_fit:
        return
    ok, log = run_cupl(base + '.pld', a.device, a.outdir)
    if not ok:
        sys.exit(f'{name}: DOES NOT FIT ATF{a.device}  (see {base}.fit)')
    bad = check_pins(base, want)
    if bad:
        sys.exit(f'{name}: fitter moved pins {bad}')
    nbad = verify(base, name, t, a.output, data)
    if nbad:
        sys.exit(f'{name}: netlist verification FAILED ({nbad} mismatches)')
    print(f'{name}: fits ATF{a.device}, pins as assigned, netlist verified '
          f'({2 * t["words"] * len(t["data"])} checks, 0 mismatches)')
    make_svf(base + '.jed', base + '.svf', a.device)
    print(f'{name}: wrote {base}.jed / {base}.svf')


if __name__ == '__main__':
    main()
