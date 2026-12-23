"""Вырезать вещь с любого ровного цветного фона (не обязательно чистого ключа)."""
import sys,glob,os; import numpy as np; from PIL import Image; from scipy import ndimage as ndi
D='/tmp/claude-0/s/409149731919/scratchpad/gar/'
OPT={'bike':dict(hole=60),'can_red':dict(hole=45),'extinguisher':dict(lo=.75),'notes':dict(lo=.3,T=44),'pendant':dict(lo=.6)}
def cut(im,hole=15,lo=.42,T=30):
    a=np.asarray(im.convert('RGB'),np.float32); H,W=a.shape[:2]
    e=np.concatenate([a[:10].reshape(-1,3),a[-10:].reshape(-1,3),a[:,:10].reshape(-1,3),a[:,-10:].reshape(-1,3)]); bg=np.median(e,0)
    t=np.clip((a@bg)/(bg@bg),lo,1.25)[...,None]; r=np.linalg.norm(a-t*bg,axis=2)        # тень на фоне: тот же цвет, но темнее
    r=ndi.gaussian_filter(r,.6); m=r<T; lab,n=ndi.label(m); edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    idx=np.arange(1,n+1); med=ndi.median(r,lab,idx) if n else []; sz=np.bincount(lab.ravel(),minlength=n+1)[1:]
    out=np.isin(lab,[i for i in idx if i in edge or (med[i-1]<hole and sz[i-1]>60)])
    near=ndi.binary_dilation(out,iterations=3); al=np.where(out,0,1.); al=np.where(near&~out,np.clip((r-T+6)/40,0,1),al)
    l2,n2=ndi.label(al>.5); s2=np.bincount(l2.ravel())[1:]; keep=ndi.binary_dilation(np.isin(l2,np.where(s2>=.004*s2.max())[0]+1),iterations=2); al*=keep
    ring=ndi.binary_dilation(al<.98,iterations=3)&(al>0)                      # убрать отсвет фона по краю
    u=bg-bg.mean(); u/=np.linalg.norm(u); sp=np.clip((a-a.mean(2,keepdims=True))@u,0,None)[...,None]; a=np.where(ring[...,None],a-sp*u*.9,a)
    o=Image.fromarray(np.dstack([np.clip(a,0,255),al*255]).astype(np.uint8),'RGBA'); return o.crop(o.getchannel('A').point(lambda v:255*(v>10)).getbbox())
if __name__=='__main__':
    names=sys.argv[1:] or sorted(os.path.basename(f)[:-8] for f in glob.glob(D+'*_raw.png'))
    w=Image.new('RGB',(7*300,-(-len(names)//7)*300),(176,170,158))
    for i,n in enumerate(names):
        g=cut(Image.open(D+n+'_raw.png'),**OPT.get(n,{})); g.save(D+n+'.png'); g.thumbnail((284,284)); w.paste(g,(i%7*300+8,i//7*300+8),g)
    w.save(D+'../z.png')
