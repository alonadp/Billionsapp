"""Пробные вещи гаража: вырезка, опора, тень. Пишет в копию игры, не в проект."""
import sys,json; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from pathlib import Path; from PIL import Image,ImageEnhance; from scipy import ndimage as ndi
from gcut import cut; from roombot import ground as G
S=Path('/tmp/claude-0/s/409149731919/scratchpad'); R=S/'web/art/rooms'; L=json.loads((R/'layouts.json').read_text('utf-8'))
def cut_dark(im):           # тёмная вещь на зелёном: фон узнаём по зелени, а не по яркости
    a=np.asarray(im.convert('RGB'),np.float32); g=ndi.gaussian_filter(a[...,1]-np.maximum(a[...,0],a[...,2]),.7); bg=np.median(g[:12]); al=np.clip(1-(g-bg*.18)/(bg*.42),0,1)
    hard=al>.5; l,n=ndi.label(hard); z=np.bincount(l.ravel())[1:]; al*=ndi.binary_dilation(l==1+z.argmax(),iterations=2); hole,n=ndi.label(al<.5); z=np.bincount(hole.ravel()); al[np.isin(hole,np.where(z<90)[0])&(hole>0)]=1
    a[...,1]=np.minimum(a[...,1],np.maximum(a[...,0],a[...,2])+3); o=Image.fromarray(np.dstack([a,al*255]).clip(0,255).astype(np.uint8),'RGBA'); return o.crop(o.getchannel('A').point(lambda v:255*(v>10)).getbbox())
def box(w,h,f,du,dv,W):          # опора по нижнему углу f и длинам сторон в точках комнаты
    l=G.SLOPE*w/h; a,b=du/W,dv/W; c=[(f[0]-a+b,f[1]-(a+b)*l),(f[0]+b,f[1]-b*l),f,(f[0]-a,f[1]-a*l)]
    return {'shape':'box','foot':[round((c[0][0]+c[2][0])/2,4),round((c[0][1]+c[2][1])/2,4)],'corners':[[round(v,4) for v in p] for p in c]}
N={'workbench_rare':('Верстак хакера',178,None,{}),'bike_legendary':('Мотоцикл «Чёрная искра»',128,((.86,.955),92,24),dict(hole=45)),'car_hyper':('Гиперкар «Комета»',250,((.42,.955),92,132),{})}
for n,(name,w,b,o) in N.items():
    q=Image.open(S/f'gv/{n}_raw.png'); im=cut_dark(q) if o else cut(q)
    if n=='workbench_rare': im=G.rectify(im,.22) or im
    al=im.getchannel('A'); im=ImageEnhance.Color(im.convert('RGB')).enhance(1.1); im.putalpha(al); im.save(S/f'gv/{n}.png')
    k=min(1,3*w/im.width); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(R/f'layers/{n}.webp',quality=90)
    gr=G.feet(im,'desk') if b is None else box(*im.size,*b,w); sh,pad=G.shadow(im.size,gr); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh); l.resize((l.width//3,l.height//3)).save(R/f'layers/{n}_shadow.webp')
    L['items'].append(dict(id=n,name=name,slot='floor',rarity='rare' if n!='bike_legendary' else 'legendary',category='box',width=w,image=f'layers/{n}.webp',ground=gr,shadow=dict(image=f'layers/{n}_shadow.webp',pad=round(pad/im.width,4))))
M={'workbench':'workbench_rare','bike':'bike_legendary','car_old':'car_hyper'}
for f in L['rooms']['garage']['floor']: f['id']=M.get(f['id'],f['id']); f.update(dict(u=2.35,v=2.45) if f['key']=='bike' else {})
(R/'layouts.json').write_text(json.dumps(L,ensure_ascii=False),'utf-8')
w=Image.new('RGB',(1800,600),(190,120,180))
for i,n in enumerate(N): q=Image.open(S/f'gv/{n}.png'); q.thumbnail((590,590)); w.paste(q,(i*600,0),q)
w.save(S/'z.png')
