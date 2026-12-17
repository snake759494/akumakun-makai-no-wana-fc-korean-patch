# FCG(mapper16) -> MMC5 conversion helpers
import struct
from asm6502 import assemble

ORIG = 'Y:/orig.nes'
NBANK = 16            # 16KB PRG banks in output
INITBANK = 14         # bank holding init code + RAM image
FIXED = 15            # physical bank for original bank 7

def load_orig():
    d = open(ORIG, 'rb').read()
    prg = d[16:16 + 0x20000]
    chr_ = d[16 + 0x20000:16 + 0x40000]
    return prg, chr_

def phys(v):
    return FIXED if v == 7 else v

class Rom:
    def __init__(self):
        prg, chr_ = load_orig()
        self.prg = bytearray(b'\xff' * (NBANK * 0x4000))
        for b in range(7):
            self.prg[b * 0x4000:(b + 1) * 0x4000] = prg[b * 0x4000:(b + 1) * 0x4000]
        self.prg[FIXED * 0x4000:(FIXED + 1) * 0x4000] = prg[7 * 0x4000:8 * 0x4000]
        for b in range(7, 15):
            self.prg[b * 0x4000] = b
        self.chr = bytearray(chr_) + bytearray(0x20000)
        self.orig_prg = prg

    def off(self, bank, addr):
        """file offset (in prg) for logical (game) bank and CPU address"""
        if bank == 7 or addr >= 0xC000:
            return FIXED * 0x4000 + (addr - 0xC000)
        return phys(bank) * 0x4000 + (addr - 0x8000)

    def rd(self, bank, addr, n=1):
        o = self.off(bank, addr); return bytes(self.prg[o:o + n])

    def wr(self, bank, addr, data, expect=None):
        o = self.off(bank, addr)
        if expect is not None:
            cur = bytes(self.prg[o:o + len(expect)])
            if cur != bytes(expect):
                raise Exception('patch mismatch %d:%04X have %s want %s' % (bank, addr, cur.hex(), bytes(expect).hex()))
        self.prg[o:o + len(data)] = data

    def save(self, path):
        hdr = bytearray(b'NES\x1a')
        hdr += bytes([NBANK, 0x20, 0x50, 0x08, 0x00, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00, 0x00])
        open(path, 'wb').write(bytes(hdr) + bytes(self.prg) + bytes(self.chr))

# ---- patch lists (bank, addr) ----
MIR_STA = [(0, 0x801D), (3, 0x82CC), (4, 0xA68F), (5, 0x830E), (7, 0xC3CB), (7, 0xC3F9), (7, 0xC7E3),
           (7, 0xC868), (7, 0xC90E), (7, 0xD15D), (7, 0xD2AA), (7, 0xD2CD), (7, 0xD54E), (7, 0xD573), (7, 0xD587),
           (7, 0xD5A5), (7, 0xD5D3)]
MIR_STY = [(2, 0x828B)]
PRG_STA = [(7, 0xC71D), (7, 0xD121), (7, 0xD158), (7, 0xD305), (7, 0xD421), (7, 0xD43A), (7, 0xD498)]
CHR_SITES = [(7, 0xC3D3), (7, 0xD545), (7, 0xD56A), (7, 0xD57E), (7, 0xD5BC), (7, 0xD5CA),
             (2, 0x8323), (2, 0x8327), (2, 0x832B), (2, 0x832F), (2, 0x8333), (2, 0x8337), (2, 0x833B), (2, 0x833F),
             (3, 0x818D), (5, 0x80C6), (5, 0x80CA), (5, 0x8112), (5, 0x8117), (5, 0x8277), (5, 0x827B), (5, 0x827F)]
IRQ_SITES = {(7, 0xC25F): 'IrqLo', (7, 0xC264): 'IrqHi', (7, 0xC269): 'IrqEn', (7, 0xC319): 'IrqEn', (7, 0xC33D): 'IrqEn',
             (7, 0xD51A): 'IrqLo', (7, 0xD520): 'IrqHi', (7, 0xD525): 'IrqEn',
             (7, 0xD557): 'IrqLo', (7, 0xD55D): 'IrqHi', (7, 0xD562): 'IrqEn',
             (7, 0xD594): 'IrqLo', (7, 0xD59A): 'IrqHi', (7, 0xD59F): 'IrqEn'}

M2DLY = 11
M2CNT = 0x32E4
CORE_ASM = r'''
; ---------------- MMC5 glue (lives in PRG-RAM) ----------------
SetMirY:  PHP
          PHA
          TXA
          PHA
          TYA
          JMP smir2
SetMir:   PHP
          PHA
smir1:    TXA
          PHA
          TSX
          LDA $0102,X
smir2:    AND #$03
          TAX
          LDA mirtab,X
          STA $5105
          PLA
          TAX
          PLA
          PLP
          RTS
mirtab:   .db $44,$50,$00,$55,$44,$50,$00,$55

SetPrg:   PHP
          PHA
          TXA
          PHA
          TSX
          LDA $0102,X
          AND #$0F
          TAX
          LDA prgtab,X
          STA $5115
          PLA
          TAX
          PLA
          PLP
          RTS
prgtab:   .db $80,$82,$84,$86,$88,$8A,$8C,$9E,$90,$92,$94,$96,$98,$9A,$9C,$9E

IrqLo:    STA cntlo
          RTS
IrqHi:    STA cnthi
          RTS
; enable/disable game IRQ; compute target scanline from FCG cycle counter
IrqEn:    PHP
          PHA
          AND #$01
          BEQ ien_off
          LDA cntlo
          CMP ccl
          BNE ien_c
          LDA cnthi
          CMP cch
          BNE ien_c
          LDA ccv
          JMP ien_v
ien_c:    LDA cntlo
          STA ccl
          LDA cnthi
          STA cch
          ; lines = (c*9)>>10 : c*9 = c*8+c (17 bit)
          LDA cntlo
          STA t0
          LDA cnthi
          STA t1
          LDA #0
          STA t2
          ASL t0
          ROL t1
          ROL t2
          ASL t0
          ROL t1
          ROL t2
          ASL t0
          ROL t1
          ROL t2
          LDA t0
          CLC
          ADC cntlo
          LDA t1
          ADC cnthi
          STA t1
          LDA t2
          ADC #0
          ; (t2:t1)>>2  -> lines
          LSR A
          ROR t1
          LSR A
          ROR t1
          ; now t1 = lines (<256 assumed)
          LDA t1
          STA ccv
ien_v:    CLC
          ADC curbase         ; base = curline+32 (+adj)
          SEC
          SBC #32
          BCC ien_clamp
          BEQ ien_clamp
          CMP #240
          BCS ien_off
          BCC ien_set
ien_clamp: LDA #1
ien_set:  STA gtarget
          JMP ien_done
ien_off:  LDA #$FF
          STA gtarget
ien_done: JSR Resched
          PLA
          PLP
          RTS

; choose next event > curline among gtarget, winst, winen
Resched:  STX rsx
          LDX #$FF
          LDA gtarget
          CMP curline
          BEQ rs1
          BCC rs1
          TAX
rs1:      LDA winst
          CMP curline
          BEQ rs2
          BCC rs2
          STX t3
          CMP t3
          BCS rs2
          TAX
rs2:      LDA winen
          CMP curline
          BEQ rs3
          BCC rs3
          STX t3
          CMP t3
          BCS rs3
          TAX
rs3:      CPX #$FF
          BEQ rs_none
          STX curev
          STX $5203
          LDA #$80
          STA $5204
          LDX rsx
          RTS
rs_none:  LDA #$00
          STA $5204
          STX curev
          LDX rsx
          RTS

IrqVec:   PHA
          LDA $5204
          LDA curev
          STA curline
          LDA gcnt
          BEQ ia0
          LDA #32+IRQADJ
          BNE ia1
ia0:      LDA #32+IRQADJ-2
ia1:      CLC
          ADC curline
          STA curbase
          LDA curline
          CMP winst
          BNE iv1
          LDA #$01
          STA $5104
          LDA curline
iv1:      CMP winen
          BNE iv2
          LDA #$02
          STA $5104
          LDA curline
iv2:      CMP gtarget
          BNE iv3
          STX irqx
          LDX gcnt
          CPX #4
          BCS iv2b
          STA splitl,X
          INC gcnt
iv2b:     LDX irqx
          LDA #$FF
          STA gtarget
          JSR Resched
          PLA
          JMP $C312
iv3:      JSR Resched
          PLA
          RTI

NmiVec:   PHA
          LDA t0
          PHA
          LDA t1
          PHA
          LDA t2
          PHA
          LDA t3
          PHA
          ; the game's cross-bank call ($C721) keeps its state in $18-$1D and is not reentrant:
          ; an NMI in the middle of it (music uses it too) made the main code jump to garbage
          LDA $18
          PHA
          LDA $19
          PHA
          LDA $1A
          PHA
          LDA $1B
          PHA
          LDA $1C
          PHA
          LDA $1D
          PHA
          LDA $5204
          LDA #$02
          STA $5104
          LDA gcnt
          STA nsplit
          LDA #$00
          STA curline
          STA gcnt
          STA $5204
          LDA #$FF
          STA gtarget
          LDA #32-21+NMIADJ
          STA curbase
          JSR NmiHook
          LDA #>nmi_ret
          PHA
          LDA #<nmi_ret
          PHA
          PHP
          JMP $C254
nmi_ret:  JSR NmiPost
          PLA
          STA $1D
          PLA
          STA $1C
          PLA
          STA $1B
          PLA
          STA $1A
          PLA
          STA $19
          PLA
          STA $18
          PLA
          STA t3
          PLA
          STA t2
          PLA
          STA t1
          PLA
          STA t0
          PLA
          RTI

M3:       LDY #$03
m3l:      LDA $0176,Y
          STA $5124,Y
          DEY
          BPL m3l
          JMP $C32D
M4:       LDY #$07
m4l:      LDA $0172,Y
          STA $5120,Y
          DEY
          BPL m4l
          JMP $C32D
M5:       LDA #$00
          STA $2006
          STA $2006
          JMP $C32D
'''

VARS = r'''
tmpx    = $7E00
cntlo   = $7E01
cnthi   = $7E02
t0      = $7E03
t1      = $7E04
t2      = $7E05
t3      = $7E06
gtarget = $7E07
winst   = $7E08
winen   = $7E09
curline = $7E0A
curev   = $7E0B
ccl     = $7E75
cch     = $7E76
ccv     = $7E77
rsx     = $7E78
curbase = $7E0C
tmpa    = $7E0D
dbg5204 = $7E0E
gcnt    = $7E0F
nsplit  = $7E10
irqx    = $7E74
splitl  = $7E70
'''

INIT_ASM = r'''
.org $8001
Init:     LDA #$03
          STA $5101
          LDA #$02
          STA $5102
          LDA #$01
          STA $5103
          LDA #$02
          STA $5104
          LDA #$44
          STA $5105
          LDA #$00
          STA $5113
          STA $5130
          STA $5200
          STA $5204
          ; copy RAM image $8100.. -> $6000
          LDA #$00
          STA $00
          STA $02
          LDA #$81
          STA $01
          LDA #$60
          STA $03
          LDX #RAMPAGES
          LDY #$00
icp:      LDA ($00),Y
          STA ($02),Y
          INY
          BNE icp
          INC $01
          INC $03
          DEX
          BNE icp
          ; clear vars page
          LDA #$00
          TAY
icl:      STA $7E00,Y
          STA $7F00,Y
          INY
          BNE icl
          LDA #$FF
          STA gtarget
          STA winst
          STA winen
          STA $7E7C
          STA $7E7D
          JMP InitEnd      ; 뱅크를 바꾸는 순간 다음 명령이 다른 뱅크에서 읽히므로 WRAM에서 마무리
'''

def build_core(rom, extra_asm='', extra_syms=None, nmi_hook='NmiHook: RTS', nmiadj=0, irqadj=0):
    syms = {'NMIADJ': nmiadj, 'IRQADJ': irqadj}
    if extra_syms: syms.update(extra_syms)
    src = '.org $6000\n' + VARS + CORE_ASM + '\n' + nmi_hook + '\n' + extra_asm
    # NMIADJ may be negative; handle via expression constants
    ram, s = assemble(src, syms)
    print("RAM image end %04X" % (0x6000 + len(ram)))
    if len(ram) > 0x1800:
        raise Exception('RAM code too big %d' % len(ram))
    pages = (len(ram) + 255) // 256
    init, s2 = assemble(VARS + INIT_ASM, {'RAMPAGES': pages, 'InitEnd': s['InitEnd']})
    base = INITBANK * 0x4000
    rom.prg[base + 1:base + 1 + len(init)] = init
    rom.prg[base + 0x100:base + 0x100 + len(ram)] = ram
    return s

def apply_patches(rom, s):
    J = lambda a: bytes([0x20, a & 0xFF, a >> 8])
    for b, a in MIR_STA:
        rom.wr(b, a, J(s['SetMir']), expect=[0x8D, 0x09, 0x7F])
    rom.wr(7, 0xC1D6, J(s['SetMir']), expect=[0x8D, 0xF9, 0x7F])
    for b, a in MIR_STY:
        rom.wr(b, a, J(s['SetMirY']), expect=[0x8C, 0x09, 0x7F])
    for b, a in PRG_STA:
        rom.wr(b, a, J(s['SetPrg']), expect=[0x8D, 0x08, 0x7F])
    for b, a in CHR_SITES:
        cur = rom.rd(b, a, 3)
        assert cur[2] == 0x7F and cur[1] <= 7, (b, hex(a), cur.hex())
        rom.wr(b, a, bytes([cur[0], 0x20 + cur[1], 0x51]))
        pv = rom.rd(b, a - 2, 2)
        if pv[0] == 0xA9 and pv[1] >= 0x80:
            rom.wr(b, a - 1, bytes([pv[1] & 0x7F]))
    for (b, a), fn in IRQ_SITES.items():
        cur = rom.rd(b, a, 3)
        assert cur[0] == 0x8D and cur[2] == 0x7F and cur[1] in (0x0A, 0x0B, 0x0C), (hex(a), cur.hex())
        rom.wr(b, a, J(s[fn]))
    # IRQ mode table entries 3,4,5
    for i, fn in ((3, 'M3'), (4, 'M4'), (5, 'M5')):
        rom.wr(7, 0xD4E9 + 2 * i, bytes([s[fn] & 0xFF, s[fn] >> 8]))
    # reset stub at FFB6
    stub, _ = assemble('''
.org $FFB6
        SEI
        CLD
        LDA #$01
        STA $5100
        LDA #$9E
        STA $5117
        LDA #$%02X
        STA $5115
        JSR $8001
        JMP $C1CF
''' % (0x80 | INITBANK * 2))
    assert len(stub) <= 0xFFE0 - 0xFFB6
    rom.wr(7, 0xFFB6, stub)
    # mode-2 IRQ (room with status bar): 2nd split delayed half a line so the $2006 write
    # does not straddle dot 256 (1-line jitter), counter +2 lines to match original position
    m2, _ = assemble('''
.org $FFCD
        LDA $2F
        BNE m2d
        JMP $D591
m2d:    LDY #M2DLY
m2l:    DEY
        BNE m2l
        JMP $D5C5
'''.replace('M2DLY', '%d' % M2DLY))
    assert 0xFFCD + len(m2) <= 0xFFE0 and len(stub) <= 0xFFCD - 0xFFB6
    rom.wr(7, 0xFFCD, m2)
    rom.wr(7, 0xD4E9 + 4, bytes([0xCD, 0xFF]))
    rom.wr(7, 0xFFE8, bytes([M2CNT & 0xFF, M2CNT >> 8]))
    rom.wr(7, 0xFFFA, bytes([s['NmiVec'] & 0xFF, s['NmiVec'] >> 8, 0xB6, 0xFF, s['IrqVec'] & 0xFF, s['IrqVec'] >> 8]))
