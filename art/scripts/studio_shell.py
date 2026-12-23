"""Студия, шаг 2: стены и полы переносятся по углам на точную геометрию, рамка общая. Поэтому любая стена стыкуется с любым полом."""
import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from PIL import Image,ImageDraw,ImageFilter; from pathlib import Path
from sgen import P,N,H,t,O; b=-.36; SC=2; R=Path('/home/user/Billionsapp/art/rooms'); (R/'shell').mkdir(exist_ok=True)
C={'warm':((83,270),(488,38),(888,268),(83,524),(488,283),(888,520),(491,766)),'loft':((55,283),(477,40),(895,281),(55,533),(477,290),(895,533),(479,773)),'neon':((56,284),(476,43),(896,286),(57,533),(476,293),(896,533),(478,786)),
'gold':((57,291),(475,54),(893,291),(57,532),(475,297),(893,533),(482,790)),'sage':((57,299),(475,64),(890,300),(57,540),(476,289),(891,543),(480,788)),'white':((58,293),(484,61),(901,293),(58,534),(484,295),(901,538),(486,792))}
T=lambda p:((p[0])*SC,(p[1]-420)*SC); size=(1080*SC,1080*SC)
def put(dst,src,q,to,inset=2.5):
    q=np.array(q,float)+(40,180); c=q.mean(0); q=c+(q-c)*(1-inset/np.linalg.norm(q-c,axis=1,keepdims=True)); to=[T(p) for p in to]
    A=[];B=[]
    for (x,y),(X,Y) in zip(to,q): A+=[[x,y,1,0,0,0,-X*x,-X*y],[0,0,0,x,y,1,-Y*x,-Y*y]]; B+=[X,Y]
    im=src.transform(size,Image.PERSPECTIVE,np.linalg.solve(np.array(A),np.array(B)),Image.BICUBIC); m=Image.new('L',size); ImageDraw.Draw(m).polygon(to,fill=255); dst.paste(im,(0,0),m.filter(ImageFilter.MaxFilter(3)))
def ink(im,lines,w=4):
    rng=np.random.default_rng(3); l=Image.new('L',size); d=ImageDraw.Draw(l)
    for a,c in lines:
        a,c=np.array(T(a)),np.array(T(c)); n=max(2,int(np.linalg.norm(c-a)/16)); o=np.convolve(rng.normal(0,1.1,n+9),np.ones(9)/9,'same')[4:4+n+1]; k=np.convolve(rng.normal(0,1.6,n+9),np.ones(5)/5,'same')[4:4+n+1]; nrm=np.array([-(c-a)[1],(c-a)[0]])/np.linalg.norm(c-a)
        q=[tuple(a+(c-a)*i/n+nrm*o[i]) for i in range(n+1)]
        for i in range(n): d.line([q[i],q[i+1]],fill=235,width=max(2,round(w+k[i])))
    im.paste((38,30,28),(0,0),l.filter(ImageFilter.GaussianBlur(.7)))
A,B,CC,D,E,F,Gp=P(0,N,H),P(0,0,H),P(N,0,H),P(0,N),P(0,0),P(N,0),P(N,N); a_,b_,c_=P(-t,N+t,H),P(-t,-t,H),P(N+t,-t,H); d_,f_,g_=P(-t,N+t),P(N+t,-t),P(N+t,N+t); d2,f2,g2=P(-t,N+t,b),P(N+t,-t,b),P(N+t,N+t,b)
def alpha(im,poly): m=Image.new('L',size); ImageDraw.Draw(m).polygon([T(p) for p in poly],fill=255); m=m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.8)); im=im.convert('RGBA'); im.putalpha(m); return im
if __name__=='__main__':
    raw={n:Image.open(O/f'{n}_raw.png').convert('RGB') for n in C}; L=raw['loft']; w=Image.new('RGB',(1620,1080),(27,40,54)); out={}
    for n,(a,b0,c,d,e,f,g) in C.items():
        im=Image.new('RGB',size,(38,30,28)); put(im,raw[n],(a,b0,e,d),(A,B,E,D)); put(im,raw[n],(b0,c,f,e),(B,CC,F,E))
        put(im,L,((34,280),(477,20),(477,38),(55,281)),(a_,b_,B,A),1); put(im,L,((477,20),(918,276),(895,280),(477,38)),(b_,c_,CC,B),1); put(im,L,((34,282),(55,285),(55,533),(34,528)),(a_,A,D,d_),1.5); put(im,L,((895,283),(918,279),(918,527),(895,533)),(CC,c_,f_,F),1.5)
        ink(im,[(A,B),(B,CC),(B,E),(A,D),(CC,F),(a_,A),(CC,c_),(b_,B),(E,D),(E,F),(a_,d_),(c_,f_)],3); ink(im,[(a_,b_),(b_,c_)],5); out['wall',n]=alpha(im,(a_,b_,c_,f_,F,E,D,d_))
        im=Image.new('RGB',size,(38,30,28)); put(im,raw[n],(d,e,f,g),(D,E,F,Gp)); put(im,L,((28,528),(55,533),(479,775),(479,787)),(d_,D,Gp,g_),.6); put(im,L,((895,533),(922,528),(479,787),(479,775)),(F,f_,g_,Gp),.6); put(im,L,((28,531),(479,788),(479,811),(28,556)),(d_,g_,g2,d2),1); put(im,L,((479,788),(922,531),(922,556),(479,811)),(g_,f_,f2,g2),1)
        ink(im,[(D,Gp),(Gp,F),(g_,g2)],3); ink(im,[(d_,g_),(g_,f_)],3); ink(im,[(d_,d2),(d2,g2),(g2,f2),(f2,f_)],5); out['floor',n]=alpha(im,(E,F,f_,f2,g2,d2,d_,D))
    for (k,n),im in out.items(): im.resize((1620,1620),Image.LANCZOS).save(R/f'shell/{k}_{n}.webp',quality=86)
    K=list(C)
    for i in range(6):
        for k,j in (('floor',(i+2)%6),('wall',i)): q=out[k,K[j]].resize((540,540),Image.LANCZOS); w.paste(q,(i%3*540,i//3*540),q)
    w.save(R.parent.parent/'../../..'/str(O.parent/'z2.png')); print(sum(f.stat().st_size for f in (R/'shell').glob('*'))//1024,'КБ')
