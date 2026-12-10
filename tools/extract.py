import json
from tbl import dec
d=open('orig.nes','rb').read()[16:]
def off(bank,a):
    return (0x1C000+a-0xC000) if a>=0xC000 else bank*0x4000+a-0x8000
TABLES=[(1,0xA5BB),(1,0xA68B),(1,0xA6CF),(1,0xA70F),(1,0xA745),(1,0xA775),(6,0x8111),(7,0xDB30),(7,0xDB42),(7,0xDB56)]
SPEC={0x7A:'円',0x7B:'パ',0x7C:'ピ',0x7D:'プ',0x7E:'ペ',0x7F:'ポ'}
def page(bank,t):
    o=off(bank,t); s=''; raw=[]
    while True:
        b=d[o]; raw.append(b); o+=1
        if b==0x70: break
        if b==0x72: s+='!'; break
        if b==0x73: s+='。'; break
        if b==0x74: s+='た!'; break
        if b==0x71: s+='/'
        elif b in SPEC: s+=SPEC[b]
        elif b<0x80 and ((b&0x30)==0x10 and (b&15)>=6 or (b&0x30)!=0x10 and (b&15)>=0x0B): s+=dec(b) or '[%02X]'%b
        elif 0x40<=b<0x50: s+='{%X}'%(b-0x40)
        elif b==0: s+=' '
        elif b<0x80: s+='[%02X]'%b
        else:
            c=dec(b); s+= c if c else '[%02X]'%b
    return s,raw
pages={}
tabinfo=[]
for bank,tb in TABLES:
    ents=[]
    for i in range(256):
        p=d[off(bank,tb)+2*i]|d[off(bank,tb)+2*i+1]<<8
        ents.append(p)
    tabinfo.append((bank,tb,ents))
# determine valid count: stop when entry points outside text-ish or into another table
starts=set(tb for _,tb,_ in tabinfo)
res=[]
for bank,tb,ents in tabinfo:
    n=0
    lo=min(e for e in ents[:4])
    for i,e in enumerate(ents):
        a=tb+2*i
        if i>0 and (a in starts or a>=lo): break
        if not (0x8000<=e<0x10000): break
        if bank!=7 and e<0xC000 and not (0x8000<=e<0xC000): break
        n+=1
        lo=min(lo,e)
    res.append((bank,tb,n))
    for e in ents[:n]:
        bk = 7 if e>=0xC000 else bank
        pages[(bk,e)]=None
if __name__=='__main__':
  for r in res: print('table',r[0],hex(r[1]),r[2])
out=[]
for (bk,t) in sorted(pages):
    s,raw=page(bk,t)
    out.append(dict(bank=bk,addr='%04X'%t,len=len(raw),jp=s))
json.dump(out,open('pages_jp.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
if __name__=='__main__': print(len(out),'pages', sum(o['len'] for o in out),'bytes; short:',[o for o in out if o['len']<3])
