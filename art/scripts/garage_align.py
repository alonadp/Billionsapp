import sys; sys.path.insert(0,'/tmp/claude-0/s/409149731919/scratchpad')
import numpy as np; from PIL import Image,ImageDraw,ImageFilter; from scipy import ndimage as ndi; from scipy.optimize import minimize
from garage import P,N,H; from pathlib import Path
S=Path('/tmp/claude-0/s/409149731919/scratchpad'); D=S/'gar'; t=.18; b=-.42
E=Image.open(S/'garage_empty.png').convert('RGB').crop((0,420,1080,1500))
def edge(im):
    g=ndi.gaussian_filter(np.asarray(im.convert('L'),float),1.2); e=np.hypot(ndi.sobel(g,0),ndi.sobel(g,1)); e=np.minimum(e,120); return ndi.gaussian_filter(e,2)[::2,::2]
def fit(im,mask):
    a,b_=edge(E),edge(im); m=np.asarray(mask.resize((540,540)))>0; best=None
    yy,xx=np.where(m); A=a[m]-a[m].mean()
    def f(p): v=ndi.map_coordinates(b_,[(yy*p[1]+p[0]),(xx*p[3]+p[2])],order=1); v=v-v.mean(); return -(v@A)/np.sqrt((v@v)*(A@A)+1e-9)
    s=min(((f((d,1,0,1)),d) for d in range(-40,41,1))); r=minimize(f,(s[1],1,0,1),method='Nelder-Mead',options=dict(maxiter=400,initial_simplex=[(s[1],1,0,1),(s[1]+3,1,0,1),(s[1],1.01,0,1),(s[1],1,3,1),(s[1],1,0,1.01)])); p=r.x; print('fit',s,-r.fun,p)
    return im.transform((1080,1080),Image.AFFINE,(p[3],0,p[2]*2,0,p[1],p[0]*2),Image.BICUBIC)
poly=lambda pts:(lambda m:(ImageDraw.Draw(m).polygon([(x,y-420) for x,y in pts],fill=255),m)[1])(Image.new('L',(1080,1080)))
full=poly([P(-t,-t,H),P(N+t,-t,H),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,H)]).filter(ImageFilter.MaxFilter(9)); low=poly([P(-t,-t,0),P(N+t,-t,0),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,0)]).filter(ImageFilter.MaxFilter(9))
st=fit(Image.open(D/'struct_1.png').resize((1080,1080),Image.LANCZOS),full); fr=fit(Image.open(D/'front_raw.png').resize((1080,1080),Image.LANCZOS),low); st.save(D/'st.png'); fr.save(D/'fr.png')
base=Image.open(S/'garage_empty.png').convert('RGB'); m=poly([P(-t,-t,H),P(N+t,-t,H),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,H)]).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
base.paste(st,(0,420),m); base.save(D/'base.png')
w=Image.new('RGB',(2160,1080)); w.paste(base.crop((0,420,1080,1500)),(0,0)); w.paste(Image.blend(fr,E,.4),(1080,0)); w.save(S/'z.png')
