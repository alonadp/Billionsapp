"""Студия, шаг 1: вырезать вещи, выровнять стены и полы по одной геометрии, снять окна со старых комнат."""
import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from PIL import Image,ImageDraw,ImageFilter; from scipy import ndimage as ndi; from scipy.optimize import minimize; from concurrent.futures import ProcessPoolExecutor as Pool
import sgen as G; from gcut import cut; P,N,H,t,b,O=G.P,G.N,G.H,G.t,G.b,G.O
SC=2                                   # хранить вдвое крупнее, чтобы не мылилось при приближении
sh=lambda pts,s=1:[(x*s,(y-420)*s) for x,y in pts]
def mask(polys,s=1):
    m=Image.new('L',(1080*s,1080*s)); d=ImageDraw.Draw(m); [d.polygon(sh(p,s),fill=255) for p in polys]; return m
WALL=[[P(-t,-t,H),P(N+t,-t,H),P(N+t,-t,0),P(N,0,0),P(0,0,0),P(0,N,0),P(-t,N+t,0),P(-t,N+t,H)]]
FLOOR=[[P(0,0),P(N,0),P(N+t,-t),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t),P(0,N)]]
FULL=[[P(-t,-t,H),P(N+t,-t,H),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,H)]]
def edge(im): g=ndi.gaussian_filter(np.asarray(im.convert('L'),float),1.2); e=np.minimum(np.hypot(ndi.sobel(g,0),ndi.sobel(g,1)),120); return ndi.gaussian_filter(e,2)[::2,::2]
def room(n):
    col=G.ROOMS[n][0]; E=(G.block() if col[0] is None else G.block(*col)).crop((0,420,1080,1500)); im=Image.open(O/f'{n}_raw.png').convert('RGB'); im1=im.resize((1080,1080),Image.LANCZOS)
    ln=Image.new('L',(1080,1080)); d=ImageDraw.Draw(ln)          # сравниваем только у линий углов: рисунок обоев не сбивает
    for a,c in ((P(-t,-t,H),P(N+t,-t,H)),(P(-t,-t,H),P(-t,N+t,H)),(P(0,0),P(N,0)),(P(0,0),P(0,N)),(P(0,0),P(0,0,H)),(P(-t,N+t,b),P(N+t,N+t,b)),(P(N+t,-t,b),P(N+t,N+t,b)),(P(-t,N+t,b),P(-t,N+t,H)),(P(N+t,-t,b),P(N+t,-t,H))): d.line(sh([a,c]),fill=255,width=60)
    m=np.asarray(ln.resize((540,540)))>0; a,b_=edge(E),edge(im1); yy,xx=np.where(m); A=a[m]-a[m].mean()
    def f(p): v=ndi.map_coordinates(b_,[(yy-270)*p[1]+270+p[0],(xx-270)*p[3]+270+p[2]],order=1); v=v-v.mean(); return -(v@A)/np.sqrt((v@v)*(A@A)+1e-9)
    s=min((f((dy,k,0,k)),dy,k) for dy in range(-24,25,2) for k in (.97,.985,1,1.015,1.03)); r=minimize(f,(s[1],s[2],0,s[2]),method='Nelder-Mead',options=dict(maxiter=300,initial_simplex=[(s[1],s[2],0,s[2]),(s[1]+3,s[2],0,s[2]),(s[1],s[2]+.01,0,s[2]),(s[1],s[2],3,s[2]),(s[1],s[2],0,s[2]+.01)])); p=r.x
    k=1024/1080; aff=(p[3]*k/SC,0,(540-540*p[3]+2*p[2])*k,0,p[1]*k/SC,(540-540*p[1]+2*p[0])*k); big=im.transform((1080*SC,1080*SC),Image.AFFINE,aff,Image.BICUBIC)
    for nm,poly in (('wall',WALL),('floor',FLOOR)): q=big.convert('RGBA'); q.putalpha(mask(poly,SC*2).resize((1080*SC,1080*SC),Image.LANCZOS)); q.save(O/f'{nm}_{n}.png')
    return n,round(-s[0],2),round(-r.fun,2),[round(float(v),3) for v in p]
def item(n):
    g=cut(Image.open(O/f'{n}_raw.png')); g.save(O/f'{n}.png'); return n,g.size
ITEMS=[n for n in G.I2 if n!='sofa_rare']
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.map(room,G.ROOMS): print(*r)
        list(p.map(item,ITEMS))
    w=Image.new('RGB',(1500,1800),(200,120,190)); 
    for i,n in enumerate(ITEMS): g=Image.open(O/f'{n}.png'); g.thumbnail((240,240)); w.paste(g,(i%6*250,i//6*250),g)
    w.save(G.S/'z.png'); w=Image.new('RGB',(1620,1080),(27,40,54)); L=list(G.ROOMS)
    for i in range(6):
        for nm,j in (('floor',(i+2)%6),('wall',i)): g=Image.open(O/f'{nm}_{L[j]}.png').resize((540,540),Image.LANCZOS); w.paste(g,(i%3*540,i//3*540),g)
    w.save(G.S/'z2.png')
