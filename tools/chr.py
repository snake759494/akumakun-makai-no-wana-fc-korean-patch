import sys
from PIL import Image
d=open('../Akuma-kun - Makai no Wana (Japan).nes','rb').read()
prg=d[16:16+0x20000]; chr_=d[16+0x20000:]
pal=[(0,0,0),(255,255,255),(150,150,150),(80,80,80)]
def tile(b,o):
    return [[((b[o+y]>>(7-x))&1)|(((b[o+8+y]>>(7-x))&1)<<1) for x in range(8)] for y in range(8)]
n=len(chr_)//16
W=32
im=Image.new('RGB',(W*8,(n//W)*8))
px=im.load()
for t in range(n):
    tl=tile(chr_,t*16)
    for y in range(8):
        for x in range(8): px[(t%W)*8+x,(t//W)*8+y]=pal[tl[y][x]]
im=im.resize((im.width*2,im.height*2),Image.NEAREST)
im.save('chr.png')
