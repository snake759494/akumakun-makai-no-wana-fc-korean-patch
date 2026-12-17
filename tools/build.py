import sys, json, re, collections
sys.path.insert(0, 'Y:/')
from mmc5conv import *
from engine import ENGINE_VARS, ENGINE_ASM, BANK6_ASM, COLD_ASM
from asm6502 import assemble
from PIL import Image, ImageDraw, ImageFont

FD = 'D:/fc/악마군_마게의함정/'
FONT_BIG = ('Y:/galmuri/Galmuri11.ttf', 12)   # native 11px, baseline = orig kana baseline (cell row 14)
FONT_HALF = [('Y:/galmuri/Galmuri11.ttf', 12, 3), ('Y:/galmuri/Galmuri9.ttf', 10, 5)]  # native, baseline-aligned
SMALL_FONT = ('Y:/galmuri/Galmuri7.ttf', 8)
ORIG_TILE = dict(zip('0123456789', [0xC0,0xC1,0xC2,0xC3,0xC4,0xC5,0xD4,0xF3,0xF4,0xF5]))
COMBO0 = 34        # first combo 4KB bank
FONTB = 40 if __import__('os').environ.get('F40') else 49         # first font 4KB bank
TXB0 = 8           # first text PRG bank
OUT = sys.argv[1] if len(sys.argv) > 1 else 'Y:/t2.nes'

P = json.load(open('Y:/pages_jp.json', encoding='utf8'))
NJ = json.load(open('Y:/names_jp.json', encoding='utf8'))

def load_ko(fn):
    d = {}
    for ln in open(fn, encoding='utf8'):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.startswith('#'): continue
        k, v = ln.split('\t', 1)
        d[k.strip()] = v
    return d

KO = load_ko('Y:/ko.txt')
NK = load_ko('Y:/names_ko.txt')

# ---------- tokenize korean markup ----------
# '/' newline, '|' page break, '{n}' var, '{@n}' column, '<..>' small font
JOSA_FORMS = [('가','이','이'),('를','을','을'),('는','은','은'),('와','과','과'),('로','으로','로'),('야','아','아'),('','이','이')]
JOSA_KEYS = {'이':0,'가':0,'을':1,'를':1,'은':2,'는':2,'과':3,'와':3,'로':4,'으로':4,'아':5,'야':5,'이다':6}
def tokens(s):
    out = []; i = 0; small = False
    while i < len(s):
        c = s[i]
        if c == '{':
            j = s.index('}', i); t = s[i + 1:j]
            if t.startswith('@'): out.append(('col', int(t[1:])))
            elif t in JOSA_KEYS: out.append(('josa', JOSA_KEYS[t]))
            else: out.append(('var', int(t)))
            i = j + 1; continue
        if c == '/': out.append(('nl',)); i += 1; continue
        if c == '|': out.append(('pb',)); i += 1; continue
        if c == '<': small = True; i += 1; continue
        if c == '>': small = False; i += 1; continue
        if c == ' ': out.append(('g', ' ')); i += 1; continue
        out.append(('g', ('s' + c) if small else c)); i += 1
    return out

def is_full(ch):
    if ch.startswith('s') and len(ch) == 2: return False
    o = ord(ch)
    return 0xAC00 <= o <= 0xD7A3 or 0x3131 <= o <= 0x318E or ch in '…♪★♥○×'

pages_tok = {}
for i, p in enumerate(P):
    if p['len'] < 3: continue
    s = KO.get(str(i))
    if s is None: s = '번역 %d' % i
    pages_tok[i] = tokens(s)
names_tok = {}
for k, v in NK.items():
    names_tok[k] = tokens(v)
    names_tok['s' + k] = tokens('<' + v + '>')
names_tok['sx'] = tokens('<마리>')
TITLE1, TITLE2 = '어느 쪽을', '고르겠느냐?'
KSTRS = ['동료가 없어요', '문자가 모자라요']
KFIX = [(0x8685, '아무도 없어요!'), (0x868E, '이 이상은'), (0x8698, '부를 수 없어요!'), (0x869E, '문자가 모자라요!'),
        (0x86D4, '부를까요?'), (0x86DB, ' 네   아니오'), (0x8700, '귀환시킬까요?'), (0xA735, '다음 페이지')]
for _i, (_a, _t) in enumerate(KFIX): names_tok['kf%d' % _i] = tokens('<' + _t + '>')
for _i, _t in enumerate(KSTRS): names_tok['k%d' % _i] = tokens('<' + _t + '>')
# 소환 주문 (원본은 5번 뱅크 $92E5/$92F4/$9303의 타일 묶음): (문구, 윗줄 행, 열)
SPELLS = [('에로임엣사임', 13, 4), ('에로임엣사임', 13, 17), ('나는 구하고 호소하노라!', 15, 4)]
for _i, _v in enumerate(SPELLS): names_tok['sp%d' % _i] = tokens(_v[0])
names_tok['tt'] = tokens('<' + TITLE1 + TITLE2 + '>')
SPEC8_TOK = tokens('10 20 30 30 20 20')

cnt = collections.Counter()
for tl in list(pages_tok.values()) + list(names_tok.values()) + [SPEC8_TOK, tokens('0123456789▼'+''.join(''.join(f) for f in JOSA_FORMS))]:
    for t in tl:
        if t[0] == 'g': cnt[t[1]] += 1
FIXH = [' '] + list('0123456789') + ['▼']
halfs = FIXH + sorted([c for c in cnt if not is_full(c) and c not in FIXH], key=lambda c: -cnt[c])
fulls = sorted([c for c in cnt if is_full(c)], key=lambda c: -cnt[c])
gid = {}
g = 0
def nextg():
    global g
    while g % 64 == 0 and g != 0: g += 1
    r = g; g += 1; return r
for c in halfs: gid[c] = nextg()
HALFN = g
assert HALFN <= 255, HALFN
for c in fulls: gid[c] = nextg()
NGLYPH = g
print('glyphs: half', len(halfs), 'full', len(fulls), 'total ids', NGLYPH, 'banks', (NGLYPH + 63) // 64)
assert FONTB + (NGLYPH + 63) // 64 <= 64

def enc(tl, end=True):
    b = bytearray()
    for t in tl:
        if t[0] == 'nl': b.append(1)
        elif t[0] == 'pb': b.append(2)
        elif t[0] == 'col': b += bytes([3, t[1]])
        elif t[0] == 'var': b.append(4 + t[1])
        elif t[0] == 'josa': b += bytes([0x0D, t[1]])
        else:
            x = gid[t[1]]
            if x < 224: b.append(0x10 + x)
            else:
                x -= 224; b += bytes([0xF0 + (x >> 8), x & 0xFF])
    if end: b.append(0)
    return b

# ---------- font CHR ----------
def render(ch, full):
    if ch.startswith('s') and len(ch) == 2:
        im = Image.new('L', (8, 16), 0); dr = ImageDraw.Draw(im)
        c = ch[1]
        if c in ORIG_TILE:
            t = ORIG_TILE[c]; bank = 0x08 + (t >> 6) - 2; o = 0x20000 + bank * 1024 + (t & 63) * 16
            raw = open('Y:/orig.nes', 'rb').read()[16:]
            for y in range(8):
                for x in range(8):
                    if (raw[o + y] >> (7 - x)) & 1: im.putpixel((x, 8 + y), 255)
        else:
            f = ImageFont.truetype(*SMALL_FONT)
            dr.text((0, 8), c, font=f, fill=255)
        return im
    if full:
        f = ImageFont.truetype(*FONT_BIG)
        im = Image.new('L', (16, 16), 0); dr = ImageDraw.Draw(im)
        w = f.getbbox(ch)[2]
        dr.text(((16 - w) // 2, 3), ch, font=f, fill=255)
    else:
        im = Image.new('L', (8, 16), 0); dr = ImageDraw.Draw(im)
        if ch == '▼':
            for y in range(4):
                for x in range(y, 7 - y): im.putpixel((x, 9 + y), 255)
            return im
        for fp, sz, dy in FONT_HALF:
            f = ImageFont.truetype(fp, sz); bb = f.getbbox(ch)
            if bb[2] - bb[0] <= 8: break
        dr.text(((8 - (bb[2] - bb[0])) // 2 - bb[0], dy), ch, font=f, fill=255)
    return im

def tile_bytes(im, x0, y0):
    b = bytearray(16)
    for y in range(8):
        v = 0
        for x in range(8):
            if im.getpixel((x0 + x, y0 + y)) > 110: v |= 0x80 >> x
        b[y] = v
    return b

def build_chr(rom):
    preview = Image.new('L', (16 * 32, 16 * ((NGLYPH + 31) // 32)), 0)
    for ch, x in gid.items():
        if ch == ' ': continue
        full = x >= HALFN
        im = render(ch, full)
        base = (FONTB + (x >> 6)) * 4096 + (x & 63) * 64
        rom.chr[base:base + 16] = tile_bytes(im, 0, 0)
        rom.chr[base + 32:base + 48] = tile_bytes(im, 0, 8)
        if full:
            rom.chr[base + 16:base + 32] = tile_bytes(im, 8, 0)
            rom.chr[base + 48:base + 64] = tile_bytes(im, 8, 8)
        preview.paste(im.point(lambda v: 255 if v > 110 else 0), ((x % 32) * 16, (x // 32) * 16))
    preview.save('Y:/glyphs.png')

COMBOS = [(0x0B, p, 0x08, 0x09) for p in range(0x1B, 0x20)] + [(0x0A, 0x0B, 0x08, 0x09), (0x0B, 0x1B, 0x1C, 0x09), (0x0B, 0x1D, 0x1E, 0x09)]
EXTRA_COMBOS = 'Y:/nocombos.txt' if __import__('os').environ.get('F40') else 'Y:/combos.txt'
try:
    for ln in open(EXTRA_COMBOS):
        t = tuple(int(x, 16) for x in ln.split())
        if len(t) == 4 and t not in COMBOS: COMBOS.append(t)
except FileNotFoundError: pass
assert len(COMBOS) <= FONTB - COMBO0


# ---- dictionary UI labels: copy of kana bank $08 -> 1KB bank $FF with Korean label tiles ----
DIC_BANK = 0xFD   # $FF must stay = orig $7F (game writes bank $FF, wraps on 128KB)
DIC_TILES = {'다': 0x86, '음': 0x87, '이': 0x88, '전': 0x89, '끝': 0x8B, '내': 0x8C, '기': 0x8E, '목': 0x8F, '차': 0x91, '로': 0x92}
def build_dic(rom):
    assert FONTB * 4 + ((NGLYPH + 63) // 64) * 4 <= DIC_BANK, 'font overlaps dic bank'
    rom.chr[0xFF * 1024:0x100 * 1024] = rom.chr[0x7F * 1024:0x80 * 1024]
    rom.chr[DIC_BANK * 1024:(DIC_BANK + 1) * 1024] = rom.chr[8 * 1024:9 * 1024]
    f = ImageFont.truetype(*SMALL_FONT)
    def put(t, im):
        o = DIC_BANK * 1024 + (t - 0x80) * 16
        for y in range(8):
            v = 0
            for x in range(8): v = (v << 1) | (1 if im.getpixel((x, y)) > 110 else 0)
            rom.chr[o + y] = v; rom.chr[o + 8 + y] = 0
    for ch, t in DIC_TILES.items():
        im = Image.new('L', (8, 8), 0); ImageDraw.Draw(im).text((0, 0), ch, font=f, fill=255); put(t, im)
    put(0x84, Image.new('L', (8, 8), 0))
    # 전투 카드 아래 표시: クル -> 호출, カエル -> 귀환 (한글판에서 안 쓰는 작은 가타카나 타일 $E0-$E3 자리)
    for i, ch in enumerate('호출귀환'):
        im = Image.new('L', (8, 8), 0); ImageDraw.Draw(im).text((0, 0), ch, font=f, fill=255)
        o = 9 * 1024 + (0x20 + i) * 16
        for y in range(8):
            rom.chr[o + y] = sum(0x80 >> x for x in range(8) if im.getpixel((x, y)) > 110)
            rom.chr[o + 8 + y] = 0
    rom.wr(6, 0xB56E, bytes([0, 0xE0, 0xE1, 0, 0, 0xE2, 0xE3, 0]), expect=[0, 0xCD, 0xD0, 0, 0, 0xCB, 0xC9, 0xD0])
    T = DIC_TILES
    pk = {0x58E5 + 4: [0] * 9 + [T['다'], T['음']],
          0x593B + 4: [T['이'], T['전'], 0] + [0] * 8,
          0x594A + 4: [0] * 8 + [T['끝'], T['내'], T['기']],
          0x5965 + 4: [0, T['목'], T['차'], T['로'], 0, 0],
          0x598C + 4: [0, T['끝'], T['내'], T['기'], 0]}
    for off, data in pk.items():
        rom.prg[off:off + len(data)] = bytes(data)

def build_combos(rom):
    # ---------- title subtitle sprites (bank $F8, tiles $C0-$C7 in sprite slot 3) ----------
    TIT_BANK = 0xFC
    assert FONTB * 4 + ((NGLYPH + 63) // 64) * 4 <= TIT_BANK
    _tf = ImageFont.truetype('Y:/galmuri/Galmuri7.ttf', 8)
    for i, ch in enumerate('악마군마계의함정'):
        im = Image.new('L', (8, 8), 0); ImageDraw.Draw(im).text((0, 0), ch, font=_tf, fill=255)
        o = TIT_BANK * 1024 + i * 16
        for y in range(8):
            p0 = p1 = 0
            for x in range(8):
                on = im.getpixel((x, y)) > 110
                sh = not on and x > 0 and y > 0 and im.getpixel((x - 1, y - 1)) > 110
                if on: p0 |= 0x80 >> x                      # color 1 = white
                elif sh: p0 |= 0x80 >> x; p1 |= 0x80 >> x   # color 3 = black shadow
            rom.chr[o + y] = p0; rom.chr[o + 8 + y] = p1
    rom.chr[0x20000:0x22000] = rom.chr[0:0x2000]  # mirror 1KB banks $80-$87 -> $00-$07 (orig 128KB wrap)
    for i, t in enumerate(COMBOS):
        dst = (COMBO0 + i) * 4096
        for j, b in enumerate(t):
            rom.chr[dst + j * 1024:dst + (j + 1) * 1024] = rom.chr[b * 1024:(b + 1) * 1024]

# ---------- text banks ----------
def build_text(rom):
    ids = sorted(pages_tok)
    nmax = len(P)
    base8 = 0x8010
    idxsize = 3 * nmax
    na = base8 + idxsize
    nb = na + 2 * 104
    sna = nb + 2 * 128
    snb = sna + 2 * 104
    sp8 = snb + 2 * 128
    blob = bytearray()
    ptr = sp8
    spec = enc(SPEC8_TOK); blob += spec; ptr += len(spec)
    nameptr = {}
    for k, tl in names_tok.items():
        e = enc(tl); nameptr[k] = ptr; blob += e; ptr += len(e)
    empty = ptr; blob += b'\x00'; ptr += 1
    bank = TXB0
    banks = {TXB0: bytearray()}
    idx = {}
    cur = ptr
    for i in ids:
        cap = max(2, P[i]['jp'].count('/') + 1)
        e = bytes([cap]) + enc(pages_tok[i])
        if cur + len(e) > 0xC000:
            bank += 1; banks[bank] = bytearray(); cur = 0x8001
            assert bank <= 13
        idx[i] = (bank, cur)
        if bank == TXB0: blob += e
        else: banks[bank] += e
        cur += len(e)
    # write bank 8
    o8 = rom.off(TXB0, 0x8000)
    rom.prg[o8] = TXB0
    for i in range(nmax):
        b, a = idx.get(i, (TXB0, empty))
        rom.prg[o8 + 0x10 + 3 * i:o8 + 0x13 + 3 * i] = bytes([b, a & 0xFF, a >> 8])
    for i in range(104):
        a = nameptr.get('A%d' % i, empty)
        rom.prg[o8 + na - 0x8000 + 2 * i:o8 + na - 0x8000 + 2 * i + 2] = bytes([a & 0xFF, a >> 8])
    for i in range(128):
        a = nameptr.get('B%d' % i, empty)
        rom.prg[o8 + nb - 0x8000 + 2 * i:o8 + nb - 0x8000 + 2 * i + 2] = bytes([a & 0xFF, a >> 8])
    for i in range(104):
        a = nameptr.get('sA%d' % i, empty)
        rom.prg[o8 + sna - 0x8000 + 2 * i:o8 + sna - 0x8000 + 2 * i + 2] = bytes([a & 0xFF, a >> 8])
    for i in range(128):
        a = nameptr.get('sB%d' % i, empty)
        rom.prg[o8 + snb - 0x8000 + 2 * i:o8 + snb - 0x8000 + 2 * i + 2] = bytes([a & 0xFF, a >> 8])
    rom.prg[o8 + sp8 - 0x8000:o8 + sp8 - 0x8000 + len(blob)] = blob
    for b, data in banks.items():
        if b == TXB0: continue
        o = rom.off(b, 0x8000)
        rom.prg[o] = b
        rom.prg[o + 1:o + 1 + len(data)] = data
    print('text: banks used', TXB0, '-', bank, 'bank8 end %04X' % (sp8 + len(blob)))
    # redirect markers
    for i in ids:
        p = P[i]
        rom.wr(p['bank'], int(p['addr'], 16), bytes([0x75, i & 0xFF, i >> 8]))
    return dict(IDXBASE=base8, NAMEA=na, NAMEB=nb, SNAMEA=sna, SNAMEB=snb, SPEC8=sp8)

rom = Rom()
syms = build_text(rom)
build_chr(rom)
build_combos(rom)
build_dic(rom)
def jong(ch):
    if ch.startswith('s') and len(ch) == 2: ch = ch[1]
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3:
        j = (o - 0xAC00) % 28
        return 0 if j == 0 else (2 if j == 8 else 1)
    if ch in '0123456789': return [1,2,0,1,0,0,1,2,2,0][int(ch)]
    if ch.upper() in 'LR': return 2
    if ch.upper() in 'MN': return 1
    if ch.isalpha() and ch.isascii(): return 0
    return 3
jt = [3] * NGLYPH
for ch, x in gid.items(): jt[x] = jong(ch)
jt += [3] * (-len(jt) % 4)
jb = [jt[i] | jt[i+1] << 2 | jt[i+2] << 4 | jt[i+3] << 6 for i in range(0, len(jt), 4)]
jong_asm = 'JONG: .db ' + ','.join(str(v) for v in jb) + chr(10)
jos = []
for f in JOSA_FORMS:
    for form in f:
        gl = [gid[c] for c in form] + [None, None]
        for g2 in gl[:2]:
            jos += [0, 0xFF] if g2 is None else [g2 & 0xFF, g2 >> 8]
jong_asm += 'JOSAT: .db ' + ','.join(str(v) for v in jos) + chr(10)
def _tt(txt):
    t = []; e = []
    for c in txt:
        if c == ' ': t.append(0); e.append(None)
        else:
            g = gid['s' + c]; t.append((g & 63) * 4 + 2); e.append(FONTB + (g >> 6))
    return t, e
t1, e1 = _tt(TITLE1); t2, e2 = _tt(TITLE2)
t1 += [0] * (7 - len(t1)); e1 += [None] * (7 - len(e1))
t2 += [0] * (7 - len(t2)); e2 += [None] * (7 - len(e2))
blob = [1, 0, 0x64, 0x20, 0, 7, 0, 0x84, 0x20] + t1 + [5, 0, 0x8E, 0x20, 0x70, 0x71, 0x72, 0x73, 0x71, 3, 0, 0xA6, 0x20, 0, 0, 0,
        0x12, 0, 0xC4, 0x20] + t2 + [0, 0, 0, 0x74, 0x75, 0x76, 0x71, 0x77, 0x76, 0x78, 0x79, 0, 0xFF]
ex = [v if v is not None else 0 for v in e1] + [v if v is not None else 0 for v in e2]
title_asm = ''
cold_data = 'tblob: .db ' + ','.join('$%02X' % v for v in blob) + chr(10) + 'tex: .db ' + ','.join('$%02X' % v for v in ex) + chr(10)
kt_ = []; ke_ = []
for _t in KSTRS:
    a_, e_ = _tt(_t); a_ += [0] * (10 - len(a_)); e_ += [None] * (10 - len(e_)); kt_ += a_; ke_ += [v or 0 for v in e_]
kfl = []; kfd = []
for _a, _t in KFIX:
    a_, e_ = _tt(_t); kfl += [_a & 0xFF, _a >> 8, len(kfd)]; kfd += [len(a_)] + a_ + [v or 0 for v in e_]
title_asm += 'kfl: .db ' + ','.join('$%02X' % v for v in kfl) + ',$00,$00' + chr(10) + 'kfd: .db ' + ','.join('$%02X' % v for v in kfd) + chr(10)
title_asm += 'kstr: .db ' + ','.join('$%02X' % v for v in kt_) + chr(10) + 'kstrx: .db ' + ','.join('$%02X' % v for v in ke_) + chr(10)
combos_asm = title_asm + jong_asm + 'combos: .db ' + ','.join('$%02X,$%02X,$%02X,$%02X,%d' % (t + (COMBO0 + i,)) for i, t in enumerate(COMBOS)) + ',$FF\n'
syms.update(SG1T=(gid['s마'] & 63) * 4 + 2, SG2T=(gid['s리'] & 63) * 4 + 2, SG1B=FONTB + (gid['s마'] >> 6), SG2B=FONTB + (gid['s리'] >> 6), FONTB=FONTB, DICB=DIC_BANK, HALFN=HALFN, DIG0=gid['0'], ARROWT=(gid['▼'] & 63) * 4, TXB0=TXB0)
assert gid['▼'] < 64 and all(gid[str(d)] == gid['0'] + d for d in range(10)), 'digits must be consecutive'
s = build_core(rom, extra_asm=ENGINE_VARS + ENGINE_ASM + combos_asm, extra_syms=syms,
               nmi_hook='', nmiadj=-5, irqadj=4)
apply_patches(rom, s)
rom.wr(7, 0xD7DD, bytes([0x4C, s['TextMain'] & 0xFF, s['TextMain'] >> 8]), expect=[0xA5, 0x37, 0x10])
rom.wr(7, 0xC802, bytes([0x4C, s['QHook'] & 0xFF, s['QHook'] >> 8, 0xEA, 0xEA, 0xEA]), expect=[0xA9, 0x00, 0x8D, 0x00, 0x06, 0x60])
import os
if not os.environ.get('NOPS'): rom.wr(7, 0xC295, bytes([0x20, s['PostScan'] & 0xFF, s['PostScan'] >> 8]), expect=[0x20, 0xC8, 0xC3])
J = lambda a: bytes([0x20, s[a] & 0xFF, s[a] >> 8])
# 화면을 끌 때 확장 속성 모드 해제 (모드 1이 남으면 $2007 CHR 읽기가 엉뚱한 뱅크를 읽음)
rom.wr(7, 0xC337, J('ScrOff'), expect=[0x8D, 0x01, 0x20])
rom.wr(7, 0xC3EF, J('ScrOff'), expect=[0x8D, 0x01, 0x20])
_ext = {k: v for k, v in s.items() if isinstance(v, int)}
b6, s6 = assemble('.org $BFAA\n' + BANK6_ASM, _ext)
assert 0xBFAA + len(b6) <= 0xC000
rom.wr(6, 0xBFAA, b6, expect=[0xFF] * len(b6))
s['MagIdle'] = s6['MagIdle']
_sp = []
for _t, _r, _c in SPELLS:
    tp = []; bt = []; ex_ = []
    for ch in _t:
        if ch == ' ': tp.append(0); bt.append(0); ex_.append(0); continue
        g_ = gid[ch]; n_ = (g_ & 63) * 4
        for k_ in range(2 if g_ >= HALFN else 1): tp.append(n_ + k_); bt.append(n_ + 2 + k_); ex_.append(FONTB + (g_ >> 6))
    assert _c + len(tp) <= 29 and len(tp) <= 25, (_t, len(tp))
    _sp.append((len(tp), _r * 32 + _c, tp, bt, ex_))
for _i, (n_, a_, tp, bt, ex_) in enumerate(_sp): cold_data += 'spd%d: .db ' % _i + ','.join('%d' % v for v in [n_, a_ & 255, a_ >> 8] + tp + bt + ex_) + chr(10)
cold_data += 'spl: .db <spd0,<spd1,<spd2' + chr(10) + 'sph: .db >spd0,>spd1,>spd2' + chr(10)
cold, _ = assemble('.org $9A00\n' + COLD_ASM + cold_data, _ext)
rom.prg[14 * 0x4000 + 0x1A00:14 * 0x4000 + 0x1A00 + len(cold)] = cold
s['MagOpen'] = s6['MagOpen']
rom.wr(6, 0xA5E3, J('MagOpen'), expect=[0x20, 0xD5, 0xA6])
rom.wr(6, 0xA990, J('NameC'), expect=[0x20, 0x1A, 0xBF])
rom.wr(6, 0xA5AA, J('MagIdle') + bytes([0xEA]), expect=[0xA9, 0x5B, 0xC5, 0x3D])
for _a in (0x8C86, 0x8D2D): rom.wr(5, _a, J('SpellTxt'), expect=[0x20, 0x04, 0xC0])
rom.wr(6, 0x8097, bytes([0x4C, s['NameA'] & 0xFF, s['NameA'] >> 8]), expect=[0x20, 0x3A, 0xC0])
rom.wr(6, 0x80A8, bytes([0x4C, s['NameB'] & 0xFF, s['NameB'] >> 8]), expect=[0x20, 0x3D, 0xC0])
rom.wr(6, 0x9013, J('EnemyCnt') + bytes([0x4C, 0x36, 0x90]), expect=[0x20, 0x01, 0xC0, 0xA9, 0x02, 0x20])
rom.wr(7, 0xCFC8, bytes([0x20, s['TitleTxt'] & 0xFF, s['TitleTxt'] >> 8, 0x4C, 0xD6, 0xCF]))
rom.wr(7, 0xC7CC, bytes([0x4C, s['QUp'] & 0xFF, s['QUp'] >> 8]), expect=[0xAD, 0x02, 0x20])
if not os.environ.get('NOQPAL'):
    rom.wr(7, 0xC25D, bytes([0xEA] * 15))
    rom.wr(7, 0xC27F, bytes([0xEA] * 3), expect=[0x8D, 0x14, 0x40])
    rom.wr(7, 0xC2E0, J('BusyPre') + bytes([0xEA]), expect=[0xA9, 0x00, 0x85, 0x2F])
if not os.environ.get('NOQPAL'): rom.wr(7, 0xC28A, bytes([0x20, s['QPal'] & 0xFF, s['QPal'] >> 8, 0xEA, 0xEA, 0xEA]))
SK = os.environ.get('SKIP', '')
for _a, _op in ((0xA205,0x20),(0xA5DD,0x20),(0xA6C5,0x20),(0xA70B,0x20),(0xA731,0x20),(0xACB7,0x20),(0xACC4,0x20),(0xAEC6,0x20),(0xAED3,0x20),(0xB27F,0x20),(0xB291,0x20),(0xBC73,0x20),(0xA6D2,0x4C),(0xB4B1,0x4C)):
    if 'L' not in SK: rom.wr(6, _a, bytes([_op, s['KList'] & 0xFF, s['KList'] >> 8]), expect=[_op, 0x92, 0xBE])
if 'R' not in SK: rom.wr(5, 0xBDF1, J('KRow3') + bytes([0xEA, 0xEA]), expect=[0xA9, 0x00, 0x8D, 0x64, 0x06])
if 'R' not in SK: rom.wr(5, 0xBAD2, J('KRow5') + bytes([0xEA, 0xEA]), expect=[0xA9, 0x00, 0x8D, 0x64, 0x06])
if 'C' not in SK: rom.wr(5, 0xB9E8, J('KClr3') + bytes([0xEA, 0xEA, 0xEA]), expect=[0x86, 0x00, 0x85, 0x02, 0x84, 0x03])
if 'C' not in SK: rom.wr(6, 0xBE42, J('KClr5') + bytes([0xEA]), expect=[0xA9, 0x40, 0x85, 0xAD])
if 'S' not in SK: rom.wr(6, 0xA235, J('KStrA') + bytes([0x4C, 0x40, 0xA2]), expect=[0xA0, 0x09, 0xB9, 0x96, 0xA2, 0x99])
rom.wr(2, 0x8310, J('DicPre') + bytes([0xEA]*4), expect=[0xA5, 0x4F, 0x29, 0xFB, 0x8D, 0x00, 0x20])
if 'S' not in SK: rom.wr(6, 0xA8AE, J('KStrB') + bytes([0x4C, 0xB9, 0xA8]), expect=[0xA0, 0x09, 0xB9, 0x51, 0xA9, 0x99])
rom.save(OUT)
import json as _j; _j.dump({k:v for k,v in s.items() if isinstance(v,int)}, open('Y:/syms.json','w'))
print('ok', OUT, 'RAM end %04X' % max(v for k, v in s.items() if isinstance(v, int) and 0x6000 <= v < 0x7000))
