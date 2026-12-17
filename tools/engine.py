# Korean text engine (runs from PRG-RAM)
ENGINE_VARS = r'''
tline   = $7E11
twait   = $7E12
tclr    = $7E13
tbank   = $7E14
savbk   = $7E15
winrow  = $7E16
exdirty = $7E17
curcombo= $7E18
popf    = $7E19
sv2     = $7E1A
sv3     = $7E1B
lx      = $7E1C
lbrk    = $7E1D
wrapf   = $7E1E
wst     = $7E1F
e0      = $7E20
e1      = $7E21
e2      = $7E22
e3      = $7E23
e4      = $7E24
e5      = $7E25
e6      = $7E26
e7      = $7E27
exdep   = $7E28
pbr     = $7E29
dgt     = $7E30
dbgt    = $7E38
ck      = $7EB0
psl     = $7EA9
winr0   = $7E7C
winr1   = $7E7D
qlen0   = $7E7E
fx      = $7E7F
rowcombo= $7E80
p0      = $7EA0
p1      = $7EA1
p2      = $7EA2
p3      = $7EA3
p4      = $7EA4
p5      = $7EA5
w0      = $7EA6
w1      = $7EA7
ps0     = $7EA8
tcap    = $7EAA
ljong   = $7EAB
j0      = $7EAC
j1      = $7EAD
exl     = $7E40
EXSH    = $7800
PBUF    = $7C40
'''

ENGINE_ASM = r'''
NmiHook:  TXA
          PHA
          LDA $2B
          BNE ntx
          LDA curbase
          CLC
          ADC #2
          STA curbase
          LDA $43
          ORA $05A2
          BNE ntx
          LDA $05D9
          CMP #31
          BNE ntx
          LDX #31
ntl:      LDA TitOam,X
          STA $07E0,X
          DEX
          BPL ntl
          STA titf
          BNE ntz
ntx:      LDA titf
          BEQ ntz
          LDA #0
          STA titf
          LDX #31
          LDA #$F0
nty:      STA $07E0,X
          DEX
          DEX
          DEX
          DEX
          BPL nty
ntz:      LDA $2B
          CMP #16
          BEQ nhd1
          CMP #13
          BNE nhd0
          LDA lmode
          CMP #16
          BNE nhd
nhd0:     LDA #0
          STA dicf
          BEQ nhd
nhd1:     LDA dicf
          BEQ nhd
          LDA #DICB
          STA $016F
nhd:      LDX wfx
          BEQ nhs
          LDA $A7
          ORA $AA
          ORA $AD
          BNE nhs
          LDA $0183           ; 3 = list window still open (lower rows on the 2nd nametable)
          CMP #3
          BEQ nhs
          LDA #0
          STA wfx
          CPX winr0
          BCC nhs
          CPX winr1
          BCS nhs
          STX winr1
          TXA
          ASL A
          ASL A
          ASL A
          ADC #10
          STA winen
nhs:      LDA mgfl            ; map menu: reprint it after the spell list has closed
          BEQ nht
          LDA $2B
          CMP #15
          BNE nht
          LDA $A7
          ORA $AA
          BNE nht
          LDA $0183
          CMP #3
          BEQ nht
          LDX $37
          INX
          BNE nht
          STX mgfl
          LDA $3D
          CMP #$4A
          BNE nht
          STX $3B
          STX $3C
          STX $37
nht:      LDA lmode
          BEQ nhm
          CMP $2B
          BNE nh0
nhm:      LDA $2B
          STA lmode
          LDA $50
          AND #$18
          BNE nh1
nh0:      LDA $2B
          STA lmode
          LDA #$FF
          STA winst
          STA winen
          STA winr0
          STA winr1
nh1:      PLA
          TAX
          RTS

TitOam:   .db $57,$C0,$00,$B2,$57,$C1,$00,$BA,$57,$C2,$00,$C2,$57,$C3,$00,$CE,$57,$C4,$00,$D6,$57,$C5,$00,$DE,$57,$C6,$00,$EA,$57,$C7,$00,$F2

NmiPost:  LDA titf
          BEQ npo
          LDA #$FC
          STA $5123
npo:      RTS

QHook:    LDA $0600
          STA qlen0
          LDA #0
          STA $0600
          RTS

MapBank:  TAX
          LDA prgtab,X
          STA $5115
          RTS

TextMain: LDA $02
          STA sv2
          LDA $03
          STA sv3
          LDA #0
          STA popf
          JSR TextCore
          LDA sv2
          STA $02
          LDA sv3
          STA $03
          LDA popf
          BEQ tm_r
          PLA
          PLA
tm_r:     RTS

TextCore: LDA $37
          CMP #$FF
          BNE tc_1
          RTS
tc_1:     CMP #$80
          BCC tc_2
          JMP TClear
tc_2:     CMP #$10
          BEQ tc_busy
          STA tline
          JSR PageInit
          LDA #$10
          STA $37
tc_busy:  INC popf
          LDA twait
          BEQ tc_r
          LDA $4A
          AND #$03
          BEQ tc_x
          LDA #0
          STA twait
          STA $3B
          STA $3C
          LDA #2
          STA tclr
tc_x:     RTS
tc_r:     LDA tclr
          BEQ tc_line
          JSR ClrLine
          DEC tclr
          BNE tc_x
          LDA #0
          STA $3B
          STA $3C
          STA tline
          RTS
tc_line:  JMP RenderLine

ClrLine:  JSR FillCombo
          JMP FlushLine
FillCombo: LDA #0
          LDX #31
fc1:      STA exl,X
          DEX
          BPL fc1
          RTS

TClear:   LDA #0
          LDY #$31
tcl1:     STA $0127,Y
          DEY
          BPL tcl1
          JSR ClrLine
          INC popf
          LDA $37
          CLC
          ADC #1
          CMP #$82
          BCC tcl3
          LDA $3D
          BEQ tcl2
          LDA $2B
          CMP #$08
          BCC tcl2
          LDY #$9B
          JSR $C18D
tcl2:     LDA #0
          STA $3B
          STA $3C
tcl3:     STA $37
          RTS

; ---- flush line buffers to PPU queue and ExRAM ----
; game packets already queued this frame must not reset the attributes of text queued after them
PsPre:    LDA $0600
          BEQ psp_x
          STA qlen0
          LDA #0
          STA psf
          JMP psq3
psp_x:    RTS
psf     = $7F48
FlushLine: JSR PsPre
          LDY $38             ; blank cells: mark 1 = keep an existing font attribute (no 1-frame garbage)
          DEY
fm0:      LDA exl,Y
          ORA $0127,Y
          ORA $0140,Y
          BNE fm1
          LDA #1
          STA exl,Y
fm1:      DEY
          BPL fm0
          JSR $C808
          STX fx
          JSR $D9E7
          LDX fx
          LDA $0601,X
          ORA #$80
          STA $0601,X
          TXA
          CLC
          ADC $0600,X
          ADC #4
          TAX
          LDA $0601,X
          ORA #$80
          STA $0601,X
          LDA $01
          AND #$03
          STA $01
          LDX #0
fl0:      JSR ExLine
          LDA $00
          CLC
          ADC #32
          STA $00
          BCC fl1
          INC $01
fl1:      INX
          CPX #2
          BCC fl0
          RTS
; write exl[0..$38-1] to ExRAM/EXSH at ea=($01:$00); 0 -> row combo
ExLine:   STX e5
          LDA $01
          ASL A
          ASL A
          ASL A
          STA e6
          LDA $00
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA e6
          TAX
          LDA rowcombo,X
          STA e6
          LDA $00
          STA $0E
          LDA $01
          CLC
          ADC #$5C
          STA $0F
          LDA $01
          PHA
          CLC
          ADC #>EXSH
          STA $01
          LDY #0
el1:      LDA exl,Y
          BEQ el3
          CMP #1
          BNE el2
          LDA ($00),Y
          CMP #FONTB
          BCS el2
el3:      LDA e6
el2:      STA ($0E),Y
          STA ($00),Y
          INY
          CPY $38
          BCC el1
          PLA
          STA $01
          LDX e5
          RTS

; ---- window rows ----
; WinAdd: A=r0, X=r1
WinAdd:   STA w0
          STX w1
          LDA winr0
          CMP #$FF
          BEQ wa0
          LDA w1
          CLC
          ADC #1
          CMP winr0
          BCC wa_rst
          LDA winr1
          CLC
          ADC #1
          CMP w0
          BCS wa0
wa_rst:   LDA #$FF
          STA winr0
          STA winr1
wa0:      LDA w0
          STA p4
wa1:      LDA p4
          LDX winr0
          CPX #$FF
          BEQ wa_init
          CMP winr0
          BCC wa_init
          CMP winr1
          BEQ wa_nx
          BCS wa_init
          JMP wa_nx
wa_init:  JSR RowInit
wa_nx:    INC p4
          LDA p4
          CMP w1
          BCC wa1
          BEQ wa1
          LDA winr0
          CMP #$FF
          BEQ wa_n
          CMP w0
          BCC wa2
wa_n:     LDA w0
          STA winr0
wa2:      LDA winr1
          CMP #$FF
          BEQ wa_m
          CMP w1
          BCS wa3
wa_m:     LDA w1
          STA winr1
wa3:      LDA winr0
          ASL A
          ASL A
          ASL A
          SEC
          SBC #3
          BCS wa4
          LDA #1
wa4:      STA winst
          LDA winr1
          CLC
          ADC #1
          ASL A
          ASL A
          ASL A
          CLC
          ADC #2
          STA winen
          LDA winr0
          CMP lwr0
          BNE wa_g
          LDA winr1
          CMP lwr1
          BNE wa_g
          LDA rcdirty
          BEQ wa_q
wa_g:     LDA winr0
          STA lwr0
          LDA winr1
          STA lwr1
          JMP RowCombos
wa_q:     RTS
; WinFill: like WinAdd but keeps the current range, filling the gap (lists draw their bottom row first)
WinFill:  STA w0
          STX w1
          LDA winr0
          CMP #$FF
          BEQ wf_a
          LDA winr1
          CMP w0
          BCS wf_b
          CLC
          ADC #1
          STA w0
          LDA wfx             ; remember the range to go back to when the list closes
          BNE wf_a
          LDA winr1
          STA wfx
          BNE wf_a
wf_b:     LDA w1
          CMP winr0
          BCS wf_a
          LDX winr0
          DEX
          STX w1
wf_a:     LDA w0
          LDX w1
          JMP WinAdd
; Spell list opened from the battle menu ($3D=$5B). The right-hand pane saves/restores tiles but not
; our attributes, so erase the menu text under it first and reprint the menu after the windows close.
mgfl    = $7F49
wfx     = $7F4B
; RowInit: row p4 -> exsh=0, ExRAM=0, rowcombo=0
RowInit:  JSR RowPtr
          LDY #31
          LDA #0
ri1:      STA ($00),Y
          DEY
          BPL ri1
          LDX p4
          STA rowcombo,X
          LDA #1
          STA rcdirty
          RTS
; RowPtr: row in p4 -> $00/$01 = EXSH+row*32, $0E/$0F = $5C00+row*32
RowPtr:   LDA p4
          LSR A
          LSR A
          LSR A
          STA p5
          LDA p4
          ASL A
          ASL A
          ASL A
          ASL A
          ASL A
          STA $00
          STA $0E
          LDA p5
          CLC
          ADC #>EXSH
          STA $01
          LDA p5
          CLC
          ADC #$5C
          STA $0F
          RTS

; ---- per-row combo tracking ----
RowCombos: LDA winr0
          CMP #$FF
          BNE rc0
          RTS
rc0:
rc_go:    LDA #0
          STA rcdirty
          LDX #0
rc1:      STX p0
          LDA regoff,X
          TAY
          LDA ck,X
          BEQ rc_srch
          TXA
          ASL A
          ASL A
          TAX
          LDA $0169,Y
          CMP rbc,X
          BNE rc_srch
          LDA $016A,Y
          CMP rbc+1,X
          BNE rc_srch
          LDA $016B,Y
          CMP rbc+2,X
          BNE rc_srch
          LDA $016C,Y
          CMP rbc+3,X
          BNE rc_srch
          LDX p0
          JMP rc_have
rc_srch:  LDA p0
          ASL A
          ASL A
          TAX
          LDA $0169,Y
          STA rbc,X
          LDA $016A,Y
          STA rbc+1,X
          LDA $016B,Y
          STA rbc+2,X
          LDA $016C,Y
          STA rbc+3,X
          LDX #0
rc_lp:    LDA combos,X
          CMP #$FF
          BEQ rc_def
          CMP $0169,Y
          BNE rc_nx
          LDA combos+1,X
          CMP $016A,Y
          BNE rc_nx
          LDA combos+2,X
          CMP $016B,Y
          BNE rc_nx
          LDA combos+3,X
          CMP $016C,Y
          BNE rc_nx
          LDA combos+4,X
          JMP rc_set
rc_nx:    TXA
          CLC
          ADC #5
          TAX
          JMP rc_lp
rc_def:   LDA combos+4
rc_set:   LDX p0
          STA ck,X
rc_have:  INX
          CPX nsplit
          BCC rc1
          BEQ rc1
          ; rows
          LDA winr0
          STA p4
rc_r:     LDA p4
          ASL A
          ASL A
          ASL A
          CLC
          ADC #0
          STA p1
          LDX #0
          LDY #0
rc_s:     CPX nsplit
          BCS rc_s2
          LDA splitl,X
          CMP p1
          BCS rc_s1
          INY
rc_s1:    INX
          JMP rc_s
rc_s2:    LDA ck,Y
          LDX p4
          CMP rowcombo,X
          BEQ rc_rn
          STA rowcombo,X
          STA p2
          JSR RowPtr
          LDY #31
rc_w:     LDA ($00),Y
          CMP #FONTB
          BCS rc_w1
          LDA p2
          STA ($00),Y
          STA ($0E),Y
rc_w1:    DEY
          BPL rc_w
rc_rn:    INC p4
          LDA p4
          CMP winr1
          BCC rc_r
          BEQ rc_r
          ; row below window: ExRAM only (covers IRQ-latency lines)
          CMP #30
          BCS rc_x
          ASL A
          ASL A
          ASL A
          STA p1
          LDX #0
          LDY #0
rc_e0:    CPX nsplit
          BCS rc_e2
          LDA splitl,X
          CMP p1
          BCS rc_e1
          INY
rc_e1:    INX
          JMP rc_e0
rc_e2:    LDA ck,Y
          STA p2
          LDA $00
          PHA
          LDA $01
          PHA
          LDA $0E
          PHA
          LDA $0F
          PHA
          JSR RowPtr
          LDY #31
          LDA p2
rc_e3:    STA ($0E),Y
          DEY
          BPL rc_e3
          PLA
          STA $0F
          PLA
          STA $0E
          PLA
          STA $01
          PLA
          STA $00
rc_x:     RTS
regoff:   .db 4,13,22,31,31

; ---- after NMI uploads: keep ExRAM consistent with foreign NT writes ----
PostScan: JSR $C3C8
          LDX pnl
          BEQ psq2
          LDX #0
psq1:     LDA PNQ,X
          STA $0600,X
          INX
          CPX pnl
          BCC psq1
          LDA #0
          STA $0600,X
          STA pnl
psq2:     LDA #1
          STA psf
psq3:     LDA $00
          PHA
          LDA $01
          PHA
          LDA $0E
          PHA
          LDA $0F
          PHA
          LDA psf
          BEQ psq4
          JSR RowCombos
psq4:     LDA winr0
          CMP #$FF
          BNE ps_go
          JMP ps_x
ps_go:    LDX #0
          LDA qlen0
ps_pk:    BNE ps_pk1
          JMP ps_x
ps_pk1:
          STA p3
          STA psl
          STX ps0
          LDA $0601,X
          BMI ps_nx
          ORA #$80
          STA $0601,X
          AND #$04
          STA p2
          LDA $0603,X
          AND #$F0
          CMP #$20
          BNE ps_nx
          LDA $0603,X
          AND #$03
          STA p1
          LDA $0602,X
          STA p0
ps_c:     LDA p1
          CMP #$03
          BNE ps_c0
          LDA p0
          CMP #$C0
          BCS ps_nx
ps_c0:    LDA p1
          ASL A
          ASL A
          ASL A
          STA p5
          LDA p0
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA p5
          CMP winr0
          BCC ps_n
          CMP winr1
          BEQ ps_in
          BCS ps_n
ps_in:    TAX
          LDA rowcombo,X
          STA p5
          LDA p0
          STA $00
          STA $0E
          LDA p1
          CLC
          ADC #>EXSH
          STA $01
          LDA p1
          CLC
          ADC #$5C
          STA $0F
          LDY #0
          LDA ($00),Y
          CMP #FONTB
          BCC ps_n
          LDA ps0             ; blank tiles keep the font attribute (tile 0 is empty in every font bank),
          CLC                 ; otherwise the old text flashes as garbage for one frame
          ADC psl
          SEC
          SBC p3
          TAX
          LDA $0604,X
          BEQ ps_n
          LDA p5
          STA ($00),Y
          STA ($0E),Y
ps_n:     LDA p2
          BEQ ps_i1
          LDA p0
          CLC
          ADC #32
          JMP ps_i2
ps_i1:    LDA p0
          CLC
          ADC #1
ps_i2:    STA p0
          LDA p1
          ADC #0
          STA p1
          DEC p3
          BNE ps_c
ps_nx:    LDX ps0
          TXA
          CLC
          ADC psl
          ADC #4
          TAX
          CPX #$5C
          BCC ps_pk2
          JMP ps_x
ps_pk2:   LDA $0600,X
          JMP ps_pk
ps_x:     LDA #0
          STA qlen0
          PLA
          STA $0F
          PLA
          STA $0E
          PLA
          STA $01
          PLA
          STA $00
          RTS

; ---- page setup ----
PageInit: LDA #0
          STA twait
          STA tclr
          STA wrapf
          LDA $8000
          STA savbk
          LDA $3D
          BPL pi1
          INC $3F
pi1:      ASL A
          TAY
          LDA ($3E),Y
          STA $02
          INY
          LDA ($3E),Y
          STA $03
          LDA $3D
          BPL pi2
          DEC $3F
pi2:      LDA #<PBUF
          STA $0E
          LDA #>PBUF
          STA $0F
          LDA #0
          STA exdep
          LDY #0
          LDA ($02),Y
          CMP #$75
          BNE pi_emp
          INY
          LDA ($02),Y
          STA e0
          INY
          LDA ($02),Y
          STA e1
          LDA #TXB0
          STA tbank
          JSR MapBank
          LDA e0
          STA $02
          LDA e1
          STA $03
          ASL $02
          ROL $03
          LDA $02
          CLC
          ADC e0
          STA $02
          LDA $03
          ADC e1
          STA $03
          LDA $02
          CLC
          ADC #<IDXBASE
          STA $02
          LDA $03
          ADC #>IDXBASE
          STA $03
          LDY #0
          LDA ($02),Y
          STA tbank
          INY
          LDA ($02),Y
          TAX
          INY
          LDA ($02),Y
          STA $03
          STX $02
          LDA tbank
          JSR MapBank
          LDY #0
          LDA ($02),Y
          STA tcap
          JSR IncSrc
          LDA #0
          STA ljong
          JSR Expand
          JMP pi_d
pi_emp:   LDA #2
          STA tcap
          LDA #0
          LDX #$80
          JSR PutAX
pi_d:     LDA savbk
          JSR MapBank
          LDA #<PBUF
          STA pbr
          LDA #>PBUF
          STA pbr+1
          LDA #1
          STA wst
          LDA $3A
          AND #$03
          ASL A
          ASL A
          ASL A
          STA e0
          LDA $39
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA e0
          STA winrow
          LDA tcap
          ASL A
          CLC
          ADC winrow
          TAX
          LDA winrow
          SEC
          SBC #1
          JMP WinAdd

; ---- expand token stream ($02) into PBUF ($0E) ----
Expand:   LDY #0
          LDA ($02),Y
          JSR IncSrc
          CMP #$10
          BCS ex_g
          CMP #$04
          BCS ex_v
          CMP #$03
          BEQ ex_c
          CMP #0
          BNE ex_ct
          LDX exdep
          BNE ex_ret
          LDX #$80
          JMP PutAX
ex_ret:   RTS
ex_ct:    LDX #$80
          JSR PutAX
          JMP Expand
ex_c:     LDY #0
          LDA ($02),Y
          JSR IncSrc
          LDX #$81
          JSR PutAX
          JMP Expand
ex_g:     CMP #$F0
          BCS ex_g2
          SEC
          SBC #$10
          LDX #0
          JSR PutGJ
          JMP Expand
ex_g2:    AND #$0F
          STA e2
          LDY #0
          LDA ($02),Y
          JSR IncSrc
          CLC
          ADC #224
          PHA
          LDA e2
          ADC #0
          TAX
          PLA
          JSR PutGJ
          JMP Expand
ex_v:     CMP #$0D
          BEQ ex_j
          SEC
          SBC #4
          JSR DoVar
          JMP Expand
ex_j:     LDY #0
          LDA ($02),Y
          JSR IncSrc
          JSR Josa
          JMP Expand
; Josa: A=type; table JOSAT 12 bytes/type: 3 forms (none,batchim,rieul) x 2 glyphs (lo,hi; hi=$FF none)
Josa:     STA j0
          ASL A
          CLC
          ADC j0
          ASL A
          ASL A
          STA j0
          LDA ljong
          AND #$03
          CMP #3
          BNE jo0
          LDA #1
jo0:      ASL A
          ASL A
          CLC
          ADC j0
          STA e7
          TAX
          LDA JOSAT+1,X
          CMP #$FF
          BEQ jo_x
          TAY
          LDA JOSAT,X
          STY e2
          LDX e2
          JSR PutGJ
          LDX e7
          LDA JOSAT+3,X
          CMP #$FF
          BEQ jo_x
          TAY
          LDA JOSAT+2,X
          STY e2
          LDX e2
          JSR PutGJ
jo_x:     RTS
; put glyph (A=lo,X=hi) and update ljong
PutGJ:    STA j0
          STX j1
          JSR PutAX
          LDA j1
          STA $01
          LDA j0
          LSR $01
          ROR A
          LSR $01
          ROR A
          CLC
          ADC #<JONG
          STA $00
          LDA $01
          ADC #>JONG
          STA $01
          LDY #0
          LDA ($00),Y
          STA e2
          LDA j0
          AND #3
          TAY
          LDA e2
pj1:      DEY
          BMI pj2
          LSR A
          LSR A
          JMP pj1
pj2:      AND #3
          CMP #3
          BEQ pj3
          STA ljong
pj3:      RTS
IncSrc:   INC $02
          BNE is1
          INC $03
is1:      RTS
PutAX:    LDY #0
          STA ($0E),Y
          INY
          TXA
          STA ($0E),Y
          LDA $0E
          CLC
          ADC #2
          STA $0E
          BCC pa1
          INC $0F
pa1:      RTS

; ---- variables ----
DoVar:    CMP #3
          BNE dv1
          JMP dv_n3
dv1:      CMP #4
          BNE dv2
          JMP dv_n4
dv2:      CMP #6
          BNE dv3
          LDA $0159
          JMP Icon
dv3:      CMP #7
          BNE dv4
          JMP dv_i7
dv4:      CMP #8
          BNE dv5
          LDA #<SPEC8
          STA e4
          LDA #>SPEC8
          STA e5
          JMP ExpSub
dv5:      CMP #2
          BEQ dv_b
          TAX
          LDA nvar,X
          TAX
          LDA $0100,X
          ASL A
          TAY
          LDA #<NAMEA
          STA e4
          LDA #>NAMEA
          STA e5
          JMP dv_name
dv_b:     LDA $015B
          ASL A
          TAY
          BCC dvb1
          TYA
          ORA #$80
          TAY
dvb1:     LDA #<NAMEB
          STA e4
          LDA #>NAMEB
          STA e5
dv_name:  LDA #TXB0
          JSR MapBank
          LDA e4
          STA e6
          LDA e5
          STA e7
          LDA (e6t),Y
          ; placeholder replaced below
nvar:     .db $59,$5A,$00,$00,$00,$61
'''

# dv_name needs a ZP pointer; we use $00/$01 (scratch) -> rewrite section precisely
ENGINE_ASM = ENGINE_ASM.replace(r'''dv_name:  LDA #TXB0
          JSR MapBank
          LDA e4
          STA e6
          LDA e5
          STA e7
          LDA (e6t),Y
          ; placeholder replaced below
''', r'''dv_name:  LDA #TXB0
          JSR MapBank
          LDA e4
          STA $00
          LDA e5
          STA $01
          LDA ($00),Y
          STA e4
          INY
          LDA ($00),Y
          STA e5
ExpSub:   LDA #TXB0
          JSR MapBank
          LDA $02
          PHA
          LDA $03
          PHA
          LDA e4
          STA $02
          LDA e5
          STA $03
          INC exdep
          JSR Expand
          DEC exdep
          PLA
          STA $03
          PLA
          STA $02
          LDA tbank
          JMP MapBank
''')

ENGINE_ASM += r'''
dv_n3:    LDA $015E
          STA e2
          LDX $015C
          LDA $015D
          JMP dvn
dv_n4:    LDA #0
          STA e2
          LDX $015F
          LDA $0160
dvn:      STA e3
          LDA $0E
          STA e6
          LDA $0F
          STA e7
          LDA $00
          PHA
          LDA $01
          PHA
          LDA $02
          PHA
          LDA $03
          PHA
          LDA $10
          PHA
          STX $00
          LDA e3
          STA $01
          LDA e2
          STA $02
          JSR $C4E0
          LDX #5
dn0:      LDA $09,X
          STA dgt,X
          DEX
          BPL dn0
          PLA
          STA $10
          PLA
          STA $03
          PLA
          STA $02
          PLA
          STA $01
          PLA
          STA $00
          LDA e6
          STA $0E
          LDA e7
          STA $0F
          LDX #0
dn1:      LDA dgt,X
          BNE dn2
          INX
          CPX #5
          BCC dn1
dn2:      STX e2
          LDA dgt,X
          CLC
          ADC #DIG0
          LDX #0
          JSR PutGJ
          LDX e2
          INX
          CPX #6
          BCC dn2
          RTS

Icon:     ASL A
          ASL A
          STA e2
          TAY
          LDA $D997,Y
          LDX #$82
          JSR PutAX
          LDY e2
          LDA $D999,Y
          LDX #$83
          JSR PutAX
          LDY e2
          LDA $D998,Y
          LDX #$82
          JSR PutAX
          LDY e2
          LDA $D99A,Y
          LDX #$83
          JMP PutAX
dv_i7:    LDA #0
          STA e3
di7:      LDA e3
          JSR Icon
          INC e3
          LDA e3
          CMP #6
          BCS di8
          LDA #0
          LDX #0
          JSR PutAX
          JMP di7
di8:      RTS

; ---- render one line ----
Adv:      LDA $0E
          CLC
          ADC #2
          STA $0E
          BCC adv1
          INC $0F
adv1:     RTS
GWidth:   LDA e1
          BNE gw2
          LDA e0
          CMP #HALFN
          BCS gw2
          LDA #1
          RTS
gw2:      LDA #2
          RTS
MeasureWord: LDA #0
          STA e4
          LDY #0
mw1:      INY
          LDA ($0E),Y
          BMI mw_c
          STA e1
          DEY
          LDA ($0E),Y
          STA e0
          ORA e1
          BEQ mw_x
          JSR GWidth
          CLC
          ADC e4
          STA e4
          INY
          INY
          BNE mw1
          BEQ mw_x
mw_c:     CMP #$82
          BEQ mw_r
          CMP #$83
          BNE mw_x
          INY
          BNE mw1
          BEQ mw_x
mw_r:     INC e4
          INY
          BNE mw1
mw_x:     LDA e4
          RTS

PutGlyph: LDA e0
          AND #$3F
          ASL A
          ASL A
          STA e2
          LDA e1
          ASL A
          ASL A
          STA e4
          LDA e0
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA e4
          CLC
          ADC #FONTB
          STA e4
          LDX lx
          STA exl,X
          LDA e2
          STA $0127,X
          ORA #2
          STA $0140,X
          LDA e3
          CMP #2
          BNE pg1
          LDA e4
          STA exl+1,X
          LDA e2
          ORA #1
          STA $0128,X
          ORA #3
          STA $0141,X
pg1:      LDA lx
          CLC
          ADC e3
          STA lx
          RTS

RenderLine: JSR FillCombo
          LDX $38
          DEX
          STX rlim
          LDA #0
          STA lx
          STA lbrk
          LDA pbr
          STA $0E
          LDA pbr+1
          STA $0F
          LDA wrapf
          BEQ rl_lp
rl_sk:    LDY #1
          LDA ($0E),Y
          BNE rl_skd
          DEY
          LDA ($0E),Y
          BNE rl_skd
          JSR Adv
          JMP rl_sk
rl_skd:   LDA #0
          STA wrapf
          LDA #1
          STA wst
rl_lp:    LDY #1
          LDA ($0E),Y
          BMI rl_ctl
          STA e1
          DEY
          LDA ($0E),Y
          STA e0
          ORA e1
          BEQ rl_space
          LDA wst
          BEQ rl_ng
          LDA #0
          STA wst
          JSR MeasureWord
          CLC
          ADC lx
          CMP rlim
          BCC rl_ng
          BEQ rl_ng
          LDA lx
          BEQ rl_ng
          JMP rl_wrap
rl_ng:    LDY #0
          LDA ($0E),Y
          STA e0
          INY
          LDA ($0E),Y
          STA e1
          JSR GWidth
          STA e3
          CLC
          ADC lx
          CMP rlim
          BCC rl_put
          BEQ rl_put
          JMP rl_wrap
rl_put:   JSR PutGlyph
          JSR Adv
          JMP rl_lp
rl_space: JSR Adv
          LDA #1
          STA wst
          INC lx
          LDA lx
          CMP rlim
          BCC rl_lp
          JMP rl_wrap
rl_ctl:   CMP #$81
          BEQ rl_col
          CMP #$82
          BEQ rl_raw
          CMP #$83
          BEQ rl_s83
          DEY
          LDA ($0E),Y
          BEQ rl_done
          PHA
          JSR Adv
          PLA
          CMP #2
          BEQ rl_pb
          LDA #1
          STA lbrk
          JMP rl_done
rl_pb:    LDA #2
          STA lbrk
          JMP rl_done
rl_wrap:  LDA #3
          STA lbrk
          LDA #1
          STA wrapf
          JMP rl_done
rl_col:   LDA $38
          STA rlim
          LDY #0
          LDA ($0E),Y
          STA lx
          JSR Adv
          LDA #1
          STA wst
          JMP rl_lp
rl_s83:   JSR Adv
          JMP rl_lp
rl_raw:   LDA lx
          CMP rlim
          BCS rl_wrap
          LDY #0
          LDA ($0E),Y
          LDX lx
          STA $0127,X
          JSR Adv
          LDY #0
          LDA ($0E),Y
          LDX lx
          STA $0140,X
          JSR Adv
          INC lx
          JMP rl_lp
rl_done:  LDA $0E
          STA pbr
          LDA $0F
          STA pbr+1
          INC tline
          LDY #1
          LDA ($0E),Y
          CMP #$80
          BNE rd_more
          DEY
          LDA ($0E),Y
          BNE rd_more
          JSR FlushLine
          LDA #$FF
          STA $37
          RTS
rd_more:  LDA lbrk
          CMP #2
          BEQ rd_wait
          LDA tline
          CMP tcap
          BCC rd_fl
rd_wait:  LDX $38
          DEX
          LDA #ARROWT
          STA $0127,X
          ORA #2
          STA $0140,X
          LDA #FONTB
          STA exl,X
          LDA #1
          STA twait
rd_fl:    JMP FlushLine
'''

ENGINE_ASM += r'''
; ===== list name renderer (small font) =====
nt_lo   = $7EC0
nt_hi   = $7EC1
no_y    = $7EC2
nd0     = $7EC3
nd1     = $7EC4
no_n    = $7EC5
savbk2  = $7EC6
nrow    = $7EC7
nq      = $7EC8
NBUF    = $7ED0
NBT     = $7ED0
NBB     = $7EDC
PNQ     = $7D00
pnl     = $7EFD
nsave   = $7EE8
nsa     = $7EF8
nsx     = $7EF9
nsy     = $7EFA
nx0     = $7EFB
njl     = $7EFC
nflg    = $7EFE

NameA:    STY no_y
          JSR $C03A
          JSR NmPre
          JSR $80AB
          JSR NmPost
          LDA #<SNAMEA
          STA nt_lo
          LDA #>SNAMEA
          STA nt_hi
          JMP NmRun
NameB:    STY no_y
          JSR $C03D
          JSR NmPre
          JSR $80AB
          JSR NmPost
          LDA #<SNAMEB
          STA nt_lo
          LDA #>SNAMEB
          STA nt_hi
          JMP NmRun
; spell list pages 2-4: the game draws names with its own routine ($BF1A)
NameC:    TYA
          ORA #$80
          STA no_y
          LDA $02
          PHA
          LDA $03
          PHA
          JSR NmPre
          JSR $BF1A
          JSR NmPost
          PLA
          STA $03
          PLA
          STA $02
          LDX nx0
          LDA $0600,X
          STA $04
          LDA #<SNAMEB
          STA nt_lo
          LDA #>SNAMEB
          STA nt_hi
NmRun:    JSR NameOut
          ; restore regs/zp
          LDX #4
nr0:      LDA nsave,X
          STA $00,X
          DEX
          BPL nr0
          LDY nsy
          LDX nsx
          LDA nsa
          RTS
NmPre:    JSR $C808
          STX nx0
          RTS
NmPost:   STA nsa
          STX nsx
          STY nsy
          LDX #4
np0:      LDA $00,X
          STA nsave,X
          DEX
          BPL np0
          ; flag the original packets as mine, measure jp length
          LDX nx0
          LDA $0601,X
          ORA #$80
          STA nflg
np1:      LDA $0600,X
          BEQ np2
          STA njl
          LDA $0601,X
          ORA #$80
          STA $0601,X
          TXA
          CLC
          ADC $0600,X
          ADC #4
          TAX
          CPX #$70
          BCC np1
np2:      RTS
NameOut:  LDA $04
          CMP #12
          BCC nl0
          LDA #12
nl0:      STA njl
          LDA $02
          STA nd0
          LDA $03
          STA nd1
          LDA $00
          PHA
          LDA $01
          PHA
          LDA $0E
          PHA
          LDA $0F
          PHA
          JSR SmallExp
          ; row of bottom line
          LDA nd1
          AND #$03
          ASL A
          ASL A
          ASL A
          STA e0
          LDA nd0
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA e0
          STA nrow
          TAX
          JSR WinAdd
          LDA no_n
          BEQ no_done
          ; in-place: rewrite original packets at nx0
          LDX nx0
          LDA $0600,X
          BNE ip0
          JMP no_done
ip0:      STA p5
          LDA no_n
          CMP p5
          BCC ip1
          LDA p5
          STA no_n
ip1:      LDY #0
ip2:      LDA #0
          CPY no_n
          BCS ip4
          LDA NBT,Y
ip4:      STA $0604,X
          INX
          INY
          CPY p5
          BCC ip2
          ; second packet (top row): drop if last, else zero data
          TXA
          CLC
          ADC #4
          TAX
          LDY $0600,X
          BEQ ip6
          TXA
          CLC
          ADC $0600,X
          ADC #4
          STA e5
          TYA
          LDY e5
          LDA $0600,Y
          BNE ip5a
          STA $0600,X
          BEQ ip6
ip5a:     LDY $0600,X
          LDA #0
ip5:      STA $0604,X
          INX
          DEY
          BNE ip5
ip6:      LDA p5
          STA no_n
          ; ExRAM bottom row
          LDA nd0
          STA $00
          STA $0E
          LDA nd1
          AND #$03
          PHA
          CLC
          ADC #>EXSH
          STA $01
          PLA
          CLC
          ADC #$5C
          STA $0F
          LDX nrow
          LDA rowcombo,X
          STA e6
          LDA rowcombo-1,X
          STA e7
          LDY #0
no_e1:    LDA NBB,Y
          BNE no_e3
no_e2:    LDA e6
no_e3:    STA ($00),Y
          STA ($0E),Y
          INY
          CPY no_n
          BCC no_e1
no_done:  PLA
          STA $0F
          PLA
          STA $0E
          PLA
          STA $01
          PLA
          STA $00
          LDA nd0
          STA $02
          LDA nd1
          STA $03
          RTS

SmallExp: LDX #0
sc1:      LDA no_y
          CMP scache,X
          BNE sc2
          LDA nt_lo
          CMP scache+1,X
          BNE sc2
          LDA njl
          ORA #$80
          CMP scache+2,X
          BNE sc2
          LDA scache+3,X
sc_c:     STA no_n
          LDY #0
sc3:      LDA scache+4,X
          STA NBT,Y
          LDA scache+16,X
          STA NBB,Y
          INX
          INY
          CPY #12
          BCC sc3
          RTS
sc2:      TXA
          CLC
          ADC #28
          TAX
          CPX #112
          BCC sc1
          LDA $8000
          STA savbk2
          LDA tbank
          PHA
          LDA #TXB0
          STA tbank
          JSR MapBank
          LDA nt_lo
          STA $00
          LDA nt_hi
          STA $01
          LDY no_y
          LDA ($00),Y
          STA $02
          INY
          LDA ($00),Y
          STA $03
          LDA #<NBUF
          STA $0E
          LDA #>NBUF
          STA $0F
          LDA exdep
          PHA
          LDA #1
          STA exdep
          JSR Expand
          PLA
          STA exdep
          LDA $0E
          SEC
          SBC #<NBUF
          LSR A
          STA no_n
se1:      LDA no_n
          CMP njl
          BCS se2
          ASL A
          TAX
          LDA #0
          STA NBUF,X
          STA NBUF+1,X
          INC no_n
          JMP se1
se2:
          PLA
          STA tbank
          LDA savbk2
          JSR MapBank
          LDA no_n
          CMP #13
          BCC sc6
          LDA #12
          STA no_n
sc6:      LDA scptr
          CLC
          ADC #28
          CMP #112
          BCC sc4
          LDA #0
sc4:      STA scptr
          TAX
          LDA no_y
          STA scache,X
          LDA nt_lo
          STA scache+1,X
          LDA njl
          ORA #$80
          STA scache+2,X
          LDA no_n
          STA scache+3,X
          ; glyph id -> tile / bank (blank = 0,0)
          LDY #0
sc5:      LDA #0
          STA scache+4,X
          STA scache+16,X
          CPY no_n
          BCS sc8
          STY ki
          TYA
          ASL A
          TAY
          LDA NBUF,Y
          ORA NBUF+1,Y
          BEQ sc7
          LDA NBUF+1,Y
          ASL A
          ASL A
          STA kt
          LDA NBUF,Y
          ROL A
          ROL A
          ROL A
          AND #3
          ORA kt
          CLC
          ADC #FONTB
          STA scache+16,X
          LDA NBUF,Y
          AND #$3F
          ASL A
          ASL A
          ORA #2
          STA scache+4,X
sc7:      LDY ki
sc8:      INX
          INY
          CPY #12
          BCC sc5
          LDX scptr
          LDA no_n
          JMP sc_c


; ===== battle list window ($0350) / mini popup ($0500): small Korean =====
KX3 = $7D00
KX5 = $7C00
kq  = $7EB8
kn  = $7EB9
kj  = $7EBA
krow= $7EBB
kt  = $7EBE
ki  = $7EBF
kx0 = $7E2A
kw  = $7E2B
; BE92 replacement: name ptr ($00) -> buffer at X
KList:    STX kx0
          LDA $01
          CMP #$EF
          BCC klF
          CMP #$F5
          BCS klF
          LDY #0
kl0:      LDA $D60D,Y
          CMP $00
          BNE kl1
          LDA $D60E,Y
          CMP $01
          BEQ klA
kl1:      INY
          INY
          CPY #208
          BCC kl0
          LDY #0
kl2:      LDA $D6DD,Y
          CMP $00
          BNE kl3
          LDA $D6DE,Y
          CMP $01
          BEQ klB
kl3:      INY
          INY
          BNE kl2
klF:      LDY #0
kf0:      LDA kfl+1,Y
          BEQ kf9
          CMP $01
          BNE kf1
          LDA kfl,Y
          CMP $00
          BEQ kf2
kf1:      INY
          INY
          INY
          BNE kf0
kf9:      JMP $BE92
kf2:      LDA kfl+2,Y
          TAY
          LDA kfd,Y
          STA no_n
          STA kt
          LDA #15
          LDX $A9
          CPX #12
          BNE kf3
          TXA
kf3:      CLC
          ADC kx0
          STA kw
kf4:      INY
          LDX kx0
          LDA #0
          STA $0350,X
          STA KX3,X
          INC kx0
          LDX kw
          LDA kfd,Y
          STA $0350,X
          STY ki
          TYA
          CLC
          ADC kt
          TAY
          LDA kfd,Y
          STA KX3,X
          LDY ki
          INC kw
          DEC no_n
          BNE kf4
          LDX kx0
          RTS
klA:      LDA #<SNAMEA
          LDX #>SNAMEA
          BNE klC
klB:      LDA #<SNAMEB
          LDX #>SNAMEB
klC:      STA nt_lo
          STX nt_hi
          STY no_y
          LDX #15
kl4:      LDA $00,X
          STA nsave,X
          DEX
          BPL kl4
          LDA #0
          STA njl
          JSR SmallExp
          LDX #15
kl5:      LDA nsave,X
          STA $00,X
          DEX
          BPL kl5
          LDA #15
          LDY $A9
          CPY #12
          BNE kl6
          TYA
kl6:      CLC
          ADC kx0
          STA kw
          LDY #0
kl7:      CPY no_n
          BCS kl9
          LDA NBT,Y
          LDX kx0
          PHA
          LDA #0
          STA $0350,X
          STA KX3,X
          INC kx0
          LDX kw
          PLA
          STA $0350,X
          LDA NBB,Y
          STA KX3,X
          INC kw
          INY
          BNE kl7
kl9:      LDX kx0
          RTS
; template hooks
KClr3:    STX $00
          STA $02
          STY $03
          LDA #0
          TAX
kc3:      STA KX3,X
          INX
          BNE kc3
          LDX $00
          LDA $02
          RTS
KClr5:    LDA #$40
          STA $AD
          LDA #0
          LDX #$37
kc5:      STA KX5,X
          DEX
          BPL kc5
          RTS
; fixed strings into mini popup ($051E..)
KStrA:    LDX #0
          BEQ ks0
KStrB:    LDX #10
ks0:      LDY #0
ks1:      LDA kstr,X
          STA $051E,Y
          LDA kstrx,X
          STA KX5+$1E,Y
          INX
          INY
          CPY #10
          BCC ks1
          RTS
; row upload hooks (after swap loop): swap ExRAM like tiles
KRow3:    LDA #<KX3
          LDX #>KX3
          LDY $A9
          BNE kr0
KRow5:    LDA #<KX5
          LDX #>KX5
          LDY $AF
kr0:      STY kn
          LDY $0E
          STY kx0
          LDY $0F
          STY kw
          LDY #3
kr00:     PHA
          LDA $0000,Y
          STA ksave,Y
          PLA
          DEY
          BPL kr00
          CLC
          ADC $10
          STA $02
          TXA
          ADC #0
          STA $03
          LDX #0
          STX kq
kr1:      LDA $0600,X
          BEQ kr2
          STX kq
          TXA
          CLC
          ADC $0600,X
          ADC #4
          TAX
          CPX #$64
          BCC kr1
kr2:      LDX kq
          LDA $0603,X
          AND #3
          STA kt
          ASL A
          ASL A
          ASL A
          STA krow
          LDA $0602,X
          STA $00
          STA $0E
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA krow
          STA krow
          LDA kt
          CLC
          ADC #>EXSH
          STA $01
          LDA kt
          CLC
          ADC #$5C
          STA $0F
          LDY #0
kr3:      LDA ($02),Y
          BNE kr4
          LDA ($00),Y
          CMP #FONTB
          BCS kr4
          INY
          CPY kn
          BCC kr3
          JMP krx
kr4:      LDA winr0
          CMP #$FF
          BEQ kr5
          LDA krow
          CMP winr0
          BCC kr5
          CMP winr1
          BCC kr6
          BEQ kr6
kr5:      LDA krow
          LDX krow
          JSR WinFill
          LDX kq              ; WinFill clobbers the row pointers
          LDA $0602,X
          STA $00
          STA $0E
          LDA $0603,X
          AND #3
          CLC
          ADC #>EXSH
          STA $01
          ADC #$E4
          STA $0F
kr6:      LDX krow
          LDA rowcombo,X
          STA kt
          LDY #0
kr7:      LDA ($00),Y
          STA ki
          LDA ($02),Y
          BNE kr8
          LDA kt
kr8:      STA ($00),Y
          STA ($0E),Y
          LDA ki
          CMP #FONTB
          BCS kr9
          LDA #0
kr9:      STA ($02),Y
          INY
          CPY kn
          BCC kr7
          LDX kq
          LDA $0601,X
          ORA #$80
          STA $0601,X
krx:      LDY #3
krx1:     LDA ksave,Y
          STA $0000,Y
          DEY
          BPL krx1
          LDA kx0
          STA $0E
          LDA kw
          STA $0F
          LDA #0
          STA $0664
          RTS
ksave = $7E2C
rlim = $7EBC
lmode = $7EBD

; enemy count "N마리" (Y = count) at ($02,$03)+9
EnemyCnt: LDA $02
          CLC
          ADC #9
          STA nd0
          LDA $03
          ADC #0
          STA nd1
          TYA
          JSR $DA58
          STA e2
          JSR $C808
          LDA #3
          STA $0600,X
          LDA nflg
          STA $0601,X
          LDA nd0
          STA $0602,X
          LDA nd1
          STA $0603,X
          LDA e2
          STA $0604,X
          LDA #SG1T
          STA $0605,X
          LDA #SG2T
          STA $0606,X
          LDA #0
          STA $0607,X
          LDA $00
          PHA
          LDA $01
          PHA
          LDA nd1
          AND #$03
          STA $01
          ASL A
          ASL A
          ASL A
          STA e0
          LDA nd0
          STA $00
          LSR A
          LSR A
          LSR A
          LSR A
          LSR A
          ORA e0
          TAX
          LDA rowcombo,X
          LDY #0
          JSR ExPut
          INC $00
          LDA #SG1B
          JSR ExPut
          INC $00
          LDA #SG2B
          JSR ExPut
          PLA
          STA $01
          PLA
          STA $00
          RTS
; ExPut: A -> EXSH/ExRAM at ea ($01:$00), $01 = 0..3
ExPut:    PHA
          LDA $01
          CLC
          ADC #>EXSH
          STA $01
          PLA
          STA ($00),Y
          PHA
          LDA $01
          SEC
          SBC #>EXSH
          CLC
          ADC #$5C
          STA $01
          PLA
          STA ($00),Y
          PHA
          LDA $01
          SEC
          SBC #$5C
          STA $01
          PLA
          RTS
'''

ENGINE_ASM += r'''
; QWait: A = bytes needed; returns X = free queue offset with room (waits for NMI drain)
QWait:    STA qneed
          LDA #0
          STA qto
          STA qto+1
qw0:      JSR $C808
          LDA $0600,X
          BNE qw1
          TXA
          CLC
          ADC qneed
          BCS qw1
          CMP #$63
          BCC qw2
qw1:      INC qto
          BNE qw0
          INC qto+1
          LDA qto+1
          CMP #$30
          BCC qw0
          LDX #0
qw2:      RTS
qneed = $7ECA
qto   = $7ECB
'''

ENGINE_ASM += r'''
; ---- NMI timing helpers ----
IrqSetup: LDA $30
          JSR IrqLo
          LDA $31
          JSR IrqHi
          LDA #$01
          JSR IrqEn
ipr1:     RTS
; PPU queue upload, replaces $C7CC: sets $2000/mirroring only when they change, so that the
; sprite DMA that follows still ends inside vblank
QUp:      LDA $2002
          LDX #0
          LDA #$FF
          STA qlf
          BNE qu1
qu0:      LDA $0601,X
          AND #7
          CMP qlf
          BEQ qu2
          STA qlf
          STX qmx
          TAX
          AND #4
          STA $2000
          LDA mirtab,X
          STA $5105
          LDX qmx
qu2:      LDA $0603,X
          STA $2006
          LDA $0602,X
          STA $2006
qu3:      LDA $0604,X
          STA $2007
          INX
          DEY
          BNE qu3
          INX
          INX
          INX
          INX
qu1:      LDY $0600,X
          BNE qu0
          JMP QHook
qlf = $7F4A
qmx = $7ECC
; defer palette upload one frame when the update queue is big (vblank overrun)
QPal:
qp2:      JSR $C7CC
          JSR $C35D
          LDA #0
          STA $2003
          LDA #7
          STA $4014
          JMP IrqSetup
DicPre:   LDA #$02
          STA $5104
          LDA #1
          STA dicf
          LDA #$FF
          STA winst
          STA winen
          STA winr0
          STA winr1
          LDA $4F
          AND #$FB
          STA $2000
          RTS
BusyPre:  JSR IrqSetup
          LDA #0
          STA $2F
          RTS
qsz = $7ECD
dicf = $7ECE
titf = $7ECF
titv = $7EC9




rcdirty = $7F44
lwr0 = $7F45
lwr1 = $7F46
scptr = $7F47
scache = $7F50
rbc = $7F30
InitEnd:  LDA #$80
          STA $5115
          RTS
ScrOff:   STA $2001
          PHA
          LDA #2
          STA $5104
          PLA
          RTS
QTH = 40
'''

ENGINE_ASM += r'''
; ---- title screen prompt (rows 4 and 6, cols 4..10) ----
SpellTxt: LDY #2
          BNE Cold
TitleTxt: LDY #0
; call rarely used code kept in bank 14 ($9A00), Y = selector
Cold:     LDA $8000
          PHA
          LDA #14
          JSR MapBank
          JSR $9A00
          PLA
          JMP MapBank
'''

# 6번 뱅크 빈 공간($BFAA~)에 두는 코드
BANK6_ASM = r'''
MagOpen:  JSR $A6D5
          LDY #1
          JMP Cold
MagIdle:  LDA mgfl
          BEQ mi_x
          LDA $A7
          ORA $AA
          BNE mi_x
          STA mgfl
          LDA $3D
          CMP #$5B
          BNE mi_x
          LDA $37
          CMP #$FF
          BNE mi_x
          LDA #0
          STA $3B
          STA $3C
          STA $37
mi_x:     LDA #$5B
          CMP $3D
          RTS
'''

# 14번 뱅크 $9A00: 드물게 쓰는 코드
COLD_ASM = r'''
          TYA
          BEQ TitCold
          DEY
          BEQ MagClr
          JMP SpellC
TitCold:  LDA #<tblob
          STA $00
          LDA #>tblob
          STA $01
          JSR $C838
          JSR $C7CC
          LDA #3
          LDX #6
          JSR WinAdd
          LDX #31
tt0:      LDA rowcombo+6
          STA EXSH+$E0,X
          STA $5CE0,X
          LDA rowcombo+3
          STA EXSH+$40,X
          STA $5C40,X
          DEX
          BPL tt0
          LDX #0
tt1:      LDA tex,X
          BNE tt2
          LDA rowcombo+4
tt2:      STA EXSH+$84,X
          STA $5C84,X
          LDA tex+7,X
          BNE tt3
          LDA rowcombo+6
tt3:      STA EXSH+$C4,X
          STA $5CC4,X
          INX
          CPX #7
          BCC tt1
          RTS
MagClr:   LDX #0
          LDA $2B
          CMP #8
          BEQ mo_0
          CMP #15             ; same list opened from the map menu ($3D=$4A)
          BNE mo_x
          LDX #6
mo_0:     STX p2
          LDA #1
          STA mgfl
          JSR $C808
          CPX #24
          BCS mo_x
          LDY p2
          LDA mo_e,Y
          STA p2
mo_2:     LDA mo_n,Y
          STA $0600,X
          STA p3
          LDA mo_f,Y
          STA $0601,X
          LDA mo_l,Y
          STA $0602,X
          LDA mo_h,Y
          STA $0603,X
          LDA #0
mo_3:     STA $0604,X
          INX
          DEC p3
          BNE mo_3
          INX
          INX
          INX
          INX
          INY
          CPY p2
          BCC mo_2
          LDA #0
          STA $0600,X
mo_x:     RTS
mo_n:     .db 8,8,8,8,2,2,15,15,15,15
mo_f:     .db 0,0,0,0,4,4,0,0,0,0
mo_l:     .db $B3,$D3,$F3,$13,$AE,$AF,$AD,$CD,$ED,$0D
mo_h:     .db $21,$21,$21,$22,$21,$21,$21,$21,$21,$22
mo_e:     .db 6,0,0,0,0,0,10
; summoning chant: $00 = low byte of the original packet list ($E5/$F4/$03)
SpellC:   LDY #0
          LDA $00
          CMP #$E5
          BEQ sp_0
          INY
          CMP #$F4
          BEQ sp_0
          INY
sp_0:     LDA spl,Y
          STA $02
          LDA sph,Y
          STA $03
          LDY #0
          LDA ($02),Y
          STA p0              ; cells
          INY
          LDA ($02),Y
          STA p1              ; address inside the nametable
          STA $00
          STA $0E
          INY
          LDA ($02),Y
          STA p2
          CLC
          ADC #>EXSH
          STA $01
          LDA p2
          CLC
          ADC #$5C
          STA $0F
          JSR $C808
          LDY #3
          JSR sp_row
          LDA p1
          CLC
          ADC #32
          STA p1
          BCC sp_1
          INC p2
sp_1:     JSR sp_row
          LDA #0
          STA $0600,X
          ; attributes: both rows
          LDA $02
          CLC
          ADC p0
          BCC sp_2
          INC $03
          CLC
sp_2:     ADC p0
          BCC sp_3
          INC $03
          CLC
sp_3:     ADC #3
          STA $02
          BCC sp_4
          INC $03
sp_4:     LDX #2
sp_5:     LDY #0
sp_6:     LDA ($02),Y
          BEQ sp_7
          STA ($00),Y
          STA ($0E),Y
sp_7:     INY
          CPY p0
          BCC sp_6
          LDA $00
          CLC
          ADC #32
          STA $00
          STA $0E
          BCC sp_8
          INC $01
          INC $0F
sp_8:     DEX
          BNE sp_5
          RTS
sp_row:   LDA p0
          STA $0600,X
          STA p3
          LDA #$80
          STA $0601,X
          LDA p1
          STA $0602,X
          LDA p2
          ORA #$20
          STA $0603,X
sp_r1:    LDA ($02),Y
          STA $0604,X
          INY
          INX
          DEC p3
          BNE sp_r1
          INX
          INX
          INX
          INX
          RTS
'''
