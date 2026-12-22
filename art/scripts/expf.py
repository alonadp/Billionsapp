import os,sys,json,io,contextlib; os.environ['HAND']='1'; S='/tmp/claude-0/s/409149731919/scratchpad/'; sys.path[:0]=[S,'.']
from pathlib import Path; from PIL import Image
import room2 as R; from roombot import catalog as C, ground as G
out=Path('art/rooms'); (out/'layers').mkdir(parents=True,exist_ok=True); p=R.p; orig=R.room; L={}; used=set(); CAP={'coder':'«Кодер»','neon':'«Неон»','gold':'«Золото»'}; rows=[]
def wrap(st,wall,floor,top,t,g_,cables=(),lights=()):
    im=orig(st,wall,floor,top,t,g_,cables,lights); im.save(out/f'{st}.jpg',quality=94); im.crop((230,560,790,1010)).resize((1680,1350),Image.LANCZOS).save(out/f'{st}_close.jpg',quality=90)
    rows.extend([{'file':f'{st}.jpg','caption':f'Комната {CAP[st]}'},{'file':f'{st}_close.jpg','caption':f'{CAP[st]} крупно: провода и мелочи'}])
    R.base(st).save(out/f'{st}_empty.webp',quality=92)
    fl=[]
    for (x,ax,ay),f in zip(R.FINAL[st],floor):
        s=(ay-G.CORNER[1])/(G.AY*G.M); d=(ax-G.CORNER[0])/(G.AX*G.M); fl.append({'id':x.split('#')[0],'key':x,'u':round((s+d)/2,3),'v':round((s-d)/2,3),'flip':bool(f[4])})
    used.update([w[0] for w in wall],[f['id'] for f in fl],[q[1] for q in top])
    L[st]={'title':C.SETS[st]['title'],'empty':f'{st}_empty.webp','light':t,'glow':g_,'wall':[dict(zip(('id','side','along','height','scale'),w)) for w in wall],'floor':fl,'top':[dict(zip(('on','id','du','dv','z','scale'),q)) for q in top],
     'cables':[{**c,'line':[[round(float(v),3) for v in q] for q in c['line']]} for c in R.ROUTES[st]],'lights':[dict(zip(('at','color','radius','power'),l)) for l in lights],'lift':{k[1]:v for k,v in R.LIFT.items() if k[0]==st}}
R.room=wrap
for k in ('coder','neon','gold'): R.A[k]()
cat=[]
for e in C.ALL:
    if e.slug not in used: continue
    it=p.load_item(R.pl[e.slug]['id']); im=it.image; im.save(out/'layers'/f'{e.slug}.webp',quality=92); r={'id':e.slug,'name':e.name,'slot':e.slot,'rarity':e.rarity,'category':it.meta['category'],'width':it.width,'image':f'layers/{e.slug}.webp'}
    if e.slot!='wall':
        c=it.meta['category'] if e.slot=='floor' else 'prop'; ft=G.feet(im,c); sh,pad=G.shadow(im.size,ft); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh); l.resize((max(1,l.width//3),max(1,l.height//3))).save(out/'layers'/f'{e.slug}_shadow.webp',quality=80); r.update(ground=ft,shadow={'image':f'layers/{e.slug}_shadow.webp','pad':round(pad/im.width,4)})
    cat.append(r)
json.dump({'items':cat,'rooms':L},open(out/'layouts.json','w'),ensure_ascii=False,indent=1); json.dump(rows,open(out/'rooms.json','w'),ensure_ascii=False,indent=1); print(len(cat))
o=Path('art/collection_hand'); W={}
for f in sorted(Path(S+'art2').glob('*.png')):
    Image.open(f).save(o/(f.stem+'.webp'),quality=92); w=f.with_suffix('.w')
    if w.exists(): W[f.stem]=int(w.read_text())
json.dump(W,open(o/'widths.json','w'),indent=1)
