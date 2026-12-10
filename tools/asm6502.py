# Minimal two-pass 6502 assembler.
# Syntax: label:  |  mnemonic operand  |  .org $xxxx  |  .db a,b,"str"  |  .dw x  |  NAME = expr  | ; comment
import re
from dis6502 import OPS

MN = {}
for code, (m, mode) in OPS.items():
    MN.setdefault(m, {})[mode] = code

class AsmError(Exception): pass

def _num(tok, syms, pc, strict):
    tok = tok.strip()
    if tok == '*': return pc
    if tok.startswith('$'): return int(tok[1:], 16)
    if tok.startswith('%'): return int(tok[1:], 2)
    if tok.startswith("'") and tok.endswith("'") and len(tok) == 3: return ord(tok[1])
    if re.fullmatch(r'\d+', tok): return int(tok)
    if tok in syms: return syms[tok]
    if strict: raise AsmError('undefined symbol ' + tok)
    return 0

def ev(expr, syms, pc, strict):
    expr = expr.strip()
    if expr.startswith('<'): return ev(expr[1:], syms, pc, strict) & 0xFF
    if expr.startswith('>'): return (ev(expr[1:], syms, pc, strict) >> 8) & 0xFF
    # tokens with + - * (binary) left to right; parentheses not supported except handled by caller
    toks = re.findall(r"\$[0-9A-Fa-f]+|%[01]+|'.'|\w+|\*|[-+&|]|\S", expr)
    val = None; op = '+'
    i = 0
    while i < len(toks):
        t = toks[i]
        if t in '+-&|' and val is not None:
            op = t; i += 1; continue
        if t == '-' and val is None:
            v = -_num(toks[i+1], syms, pc, strict); i += 2
        else:
            v = _num(t, syms, pc, strict); i += 1
        if val is None: val = v
        elif op == '+': val += v
        elif op == '-': val -= v
        elif op == '&': val &= v
        elif op == '|': val |= v
    return val if val is not None else 0

class BranchFar(Exception): pass
long_br = set()
def assemble(src, syms=None, org=0):
    long_br.clear()
    while True:
        try: return _assemble(src, syms, org)
        except BranchFar as e: long_br.add(e.args[0])

def _assemble(src, syms=None, org=0):
    syms = dict(syms or {})
    lines = []
    for ln in src.split('\n'):
        ln = re.sub(r';.*', '', ln).rstrip()
        if ln.strip(): lines.append(ln)
    out = None
    zp_decisions.clear()
    for pas in (1, 2):
        pc = org; out = bytearray(); start = org
        for li, ln in enumerate(lines):
            s = ln.strip()
            m = re.match(r'^([A-Za-z_@.][\w.@]*):\s*(.*)$', s)
            if m:
                lab = m.group(1)
                if pas == 1:
                    if lab in syms and syms[lab] != pc and not lab.startswith('@'): pass
                syms[lab] = pc
                s = m.group(2).strip()
                if not s: continue
            m = re.match(r'^(\w+)\s*=\s*(.+)$', s)
            if m:
                syms[m.group(1)] = ev(m.group(2), syms, pc, pas == 2); continue
            if s.startswith('.org'):
                npc = ev(s[4:], syms, pc, True)
                if out: raise AsmError('.org after code not supported')
                pc = start = org = npc; continue
            if s.startswith('.db') or s.startswith('.byte'):
                body = s.split(None, 1)[1]
                for part in re.findall(r'"[^"]*"|[^,]+', body):
                    part = part.strip()
                    if part.startswith('"'): out += part[1:-1].encode('latin1'); pc += len(part) - 2
                    else: out.append(ev(part, syms, pc, pas == 2) & 0xFF); pc += 1
                continue
            if s.startswith('.dw') or s.startswith('.word'):
                for part in s.split(None, 1)[1].split(','):
                    v = ev(part, syms, pc, pas == 2); out += bytes([v & 0xFF, (v >> 8) & 0xFF]); pc += 2
                continue
            if s.startswith('.fill'):
                a = s.split(None, 1)[1].split(',')
                n = ev(a[0], syms, pc, True); v = ev(a[1], syms, pc, True) if len(a) > 1 else 0
                out += bytes([v & 0xFF]) * n; pc += n; continue
            parts = s.split(None, 1)
            mn = parts[0].upper(); arg = parts[1].strip() if len(parts) > 1 else ''
            if mn not in MN: raise AsmError('bad mnemonic: ' + ln)
            modes = MN[mn]
            def emit(mode, val=None):
                nonlocal pc
                code = modes[mode]
                out.append(code)
                if mode in ('imm', 'zp', 'zpx', 'zpy', 'izx', 'izy'):
                    if pas == 2 and not (0 <= val <= 0xFF): raise AsmError('byte range: ' + ln)
                    out.append(val & 0xFF)
                elif mode == 'rel':
                    off = val - (pc + 2)
                    if pas == 2 and not (-128 <= off <= 127): raise AsmError('branch range: ' + ln)
                    out.append(off & 0xFF)
                elif mode in ('abs', 'abx', 'aby', 'ind'):
                    out.extend([val & 0xFF, (val >> 8) & 0xFF])
                pc = start + len(out)
            if arg == '' or arg.upper() == 'A':
                emit('acc' if 'acc' in modes and arg else ('imp' if 'imp' in modes else 'acc')); continue
            if arg.startswith('#'):
                emit('imm', ev(arg[1:], syms, pc, pas == 2) & 0xFF if pas == 2 else 0); continue
            if 'rel' in modes:
                if li in long_br:
                    out.append(modes['rel'] ^ 0x20); out.append(3)
                    v = ev(arg, syms, pc, pas == 2) if pas == 2 else 0
                    out.extend([0x4C, v & 0xFF, (v >> 8) & 0xFF]); pc = start + len(out); continue
                tgt = ev(arg, syms, pc, pas == 2) if pas == 2 else pc + 2
                if pas == 2 and not (-128 <= tgt - (pc + 2) <= 127): raise BranchFar(li)
                emit('rel', tgt); continue
            m = re.match(r'^\((.+),\s*[Xx]\)$', arg)
            if m: emit('izx', ev(m.group(1), syms, pc, pas == 2)); continue
            m = re.match(r'^\((.+)\),\s*[Yy]$', arg)
            if m: emit('izy', ev(m.group(1), syms, pc, pas == 2)); continue
            m = re.match(r'^\((.+)\)$', arg)
            if m: emit('ind', ev(m.group(1), syms, pc, pas == 2)); continue
            idx = None
            m = re.match(r'^(.+),\s*([XxYy])$', arg)
            if m: arg, idx = m.group(1), m.group(2).upper()
            force_abs = arg.startswith('!')
            if force_abs: arg = arg[1:]
            v = ev(arg, syms, pc, pas == 2)
            known = True
            try: ev(arg, syms, pc, True)
            except AsmError: known = False
            small = known and 0 <= v <= 0xFF and not force_abs
            if pas == 1: zp_decisions[li] = small
            else: small = zp_decisions[li]
            if idx is None:
                mode = 'zp' if small and 'zp' in modes else 'abs'
            elif idx == 'X':
                mode = 'zpx' if small and 'zpx' in modes else 'abx'
            else:
                mode = 'zpy' if small and 'zpy' in modes else 'aby'
            emit(mode, v)
    return bytes(out), syms

zp_decisions = {}
