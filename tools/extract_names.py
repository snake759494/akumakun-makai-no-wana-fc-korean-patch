import json
from extract import page, off, d
out={}
for name,tb,n in (('A',0xD60D,104),('B',0xD6DD,128)):
    L=[]
    for i in range(n):
        p=d[off(7,tb)+2*i]|d[off(7,tb)+2*i+1]<<8
        s,raw=page(7,p); L.append(s)
    out[name]=L
json.dump(out,open('names_jp.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
for k in out: print(k, ' | '.join('%d:%s'%(i,s) for i,s in enumerate(out[k])))
