"""Виды сзади: вырезать, вернуть оттенок как спереди, поставить на линии пола, записать в layouts.json (items[].back)."""
import sys,json; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from pathlib import Path; from PIL import Image; from concurrent.futures import ProcessPoolExecutor as Pool
import gback as B; from gcut import cut; from roombot import ground as G
R=Path('/home/user/Billionsapp/art/rooms'); L=json.loads((R/'layouts.json').read_text('utf-8')); IT={i['id']:i for i in L['items']}
FACE_V=('chair','shelf','fridge_rare','speaker','desk_garage')
def lab(im): return np.asarray(im.convert('RGB').convert('LAB'),np.float32)
def tone(im,fr):             # медиана оттенка по краскам без экранов и лампочек
    # Pillow хранит a и b со знаком в байте
    def ab(i): q=lab(i); al=np.asarray(i.getchannel('A'))>200; s=np.where(q[...,1:]>127,q[...,1:]-256,q[...,1:]); return q[...,0],s,al
    l,s,al=ab(im); l2,s2,al2=ab(fr); d=lambda s_,m:np.median(s_[m&(np.hypot(s_[...,0],s_[...,1])<62)],0); sh=np.clip(d(s2,al2)-d(s,al),-16,16)
    sh=np.clip(sh*.65,-6,8); n=np.clip(s+sh*np.clip(1.3-np.hypot(s[...,0],s[...,1])/90,0,1)[...,None],-128,127); q=np.dstack([l,np.where(n<0,n+256,n)]).round().astype(np.uint8)
    o=Image.fromarray(q,'LAB').convert('RGB'); o.putalpha(im.getchannel('A')); return o,sh
def one(n):
    it=IT[n]; fr=Image.open(R/it['image']).convert('RGBA'); im,sh_=tone(cut(Image.open(B.O/f'{n}_raw.png')),fr); g0=it['ground']; box=g0['shape']=='box'
    if box: im=G.rectify(im,.22) or im
    gr=G.feet(im,it['category']); w=it['width']*((g0['corners'][1][0]-g0['corners'][3][0])/(gr['corners'][1][0]-gr['corners'][3][0]) if box else g0['base']/gr['base']); w=it['width'] if n=='sofa_neon2' else round(w)
    k=min(1,max(3*w,240)/im.width); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(R/f'layers/{n}_back.webp',quality=90)
    gr=G.feet(im,it['category']); sh,pad=G.shadow(im.size,gr); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh); l.resize((max(1,l.width//3),max(1,l.height//3))).save(R/f'layers/{n}_back_shadow.webp',quality=80)
    hgt=lambda i,W:round(W*i.height/i.width); print(n,'ш',it['width'],w,'в',hgt(fr,it['width']),hgt(im,w),'оттенок',sh_.round())
    return n,dict(face='v' if n.startswith(FACE_V) else 'u',width=w,image=f'layers/{n}_back.webp',ground=gr,shadow=dict(image=f'layers/{n}_back_shadow.webp',pad=round(pad/im.width,4)))
if __name__=='__main__':
    with Pool(4) as p: out=dict(p.map(one,B.V))
    for n,b in out.items(): IT[n]['back']=b
    (R/'layouts.json').write_text(json.dumps(L,ensure_ascii=False,indent=1),'utf-8')
    w=Image.new('RGB',(9*220,4*440),(130,125,118))
    for i,n in enumerate(out):
        for j,f in enumerate((IT[n]['image'],out[n]['image'])): a=Image.open(R/f).convert('RGBA'); a.thumbnail((212,212)); w.paste(a,(i%9*220,(i//9*2+j)*220),a)
    w.save(B.S/'z.png')
