import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import gen, numpy as np; from PIL import Image, ImageFilter, ImageChops, ImageOps
from roombot import cables as K, items as T, ground as G, geometry, catalog as C
import os
from pathlib import Path
HAND=os.getenv('HAND'); D2=Path('/tmp/claude-0/s/409149731919/scratchpad/art2')
TILT={'poster':2.5,'chart_poster':-3,'hustle_poster':1.5,'code_poster':-2.5,'sticky_notes':4,'whiteboard':-.8}
p=gen.make(); pl=p.plan()
if HAND:
    _load=p.load_item; ID={m['id']:k for k,m in pl.items()}
    def load(i):
        it=_load(i); f=D2/(ID.get(i,'')+'.png')
        if f.exists():
            
            if ID[i]=='rig_red': it.image=red(_load(pl['rig_blue']['id']).image)
            it.image=match(Image.open(f),it.image,.72); it.width=int(f.with_suffix('.w').read_text())
            if ID[i] in TILT:
                w0=it.image.width; it.image=it.image.rotate(TILT[ID[i]],expand=True,resample=Image.BICUBIC); it.width=round(it.width*it.image.width/w0)
        return it
    p.load_item=load
_l2=p.load_item
def fix(i):
    it=_l2(i); s=next((k for k,m in pl.items() if m['id']==i),''); e=C.BY_SLUG.get(s)
    if e and e.cat=='box':
        it.meta['category']='box'; it.image=G.rectify(it.image) or it.image
        if s.startswith('rig_'): it.image=G.fill_holes(it.image)
    return it
p.load_item=fix
def red(im):
    im=im.convert('RGBA'); al=im.getchannel('A'); h,s,v=im.convert('RGB').convert('HSV').split(); H=np.asarray(h).astype(int); m=(H>110)&(H<190)
    H=np.where(m,(H+np.where(H<150,85,88))%256,H).astype(np.uint8); o=Image.merge('HSV',(Image.fromarray(H),s,v)).convert('RGB'); o.putalpha(al); return o
SHINE={'desk_common':(1.0,14,.75),'rig_blue':(.55,12,.9),'rig_red':(.55,12,.9)}
def lit(im,x):
    # что светится само: насыщенные яркие пиксели вещи (экран, вентиляторы); ящик внизу фермы не считается
    a=np.asarray(im).astype(np.float32); c=a[...,:3]; mx=c.max(2); sat=mx-c.min(2); m=np.clip((sat-38)/40,0,1)*np.clip((mx-105)/50,0,1)*(a[...,3]>200); H=m.shape[0]; m[int(H*SHINE[x][0]):]=0
    if x=='desk_common': m*=(c[...,2]>c[...,0]*1.05)|(np.arange(m.shape[1])[None]>m.shape[1]*.55)&(np.arange(H)[:,None]<H*.35)
    return np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1,im.width/300)))).astype(np.float32)/255
def bloom(r,im,x,w,at,cat):
    m=lit(im,x)[...,None]; a=np.asarray(im).astype(np.float32); hot=a.copy(); hot[...,:3]=np.clip(a[...,:3]*1.35+18,0,255); hot[...,3]=m[...,0]*255; hot=Image.fromarray(hot.astype(np.uint8),'RGBA')
    k=w/im.width; hot=hot.resize((w,round(im.height*k)),Image.LANCZOS); f=G.feet(im,cat)['foot']; xy=(round(at[0]-f[0]*hot.width),round(at[1]-f[1]*hot.height)); r=r.copy(); r.paste(hot,xy,hot)
    l=Image.new('RGB',r.size); l.paste(hot,xy,hot); b=sum(np.asarray(l.filter(ImageFilter.GaussianBlur(q))).astype(np.float32) for q in (4,SHINE[x][1],30))*SHINE[x][2]*.6
    if x!='desk_common': b*=np.clip((xy[1]+hot.height*.62-np.arange(r.height))/(hot.height*.16),0,1)[:,None,None]   # пол у ящика не засвечивать, там тень
    q=np.asarray(r).astype(np.float32); return Image.fromarray((255-(255-q)*(255-np.clip(b,0,255))/255).astype(np.uint8))
def match(new,old,k):
    # вернуть вещи её исходный цвет: средние каналы и контраст подтягиваются к оригиналу, рисунок остаётся
    a=np.asarray(new.convert('RGBA')).astype(np.float32); b=np.asarray(old.convert('RGBA')).astype(np.float32); A=a[a[...,3]>200][:,:3]; B=b[b[...,3]>200][:,:3]
    ma,mb,sa,sb=A.mean(0),B.mean(0),A.std()+1,B.std()+1; q=(a[...,:3]-ma)*np.clip((sb/sa)**k,.9,1.5)+ma+(mb-ma)*k; a[...,:3]=np.clip(q,0,255); return Image.fromarray(a.astype(np.uint8),'RGBA')
def grade(im):
    a=np.asarray(im).astype(np.float32); g=a.mean(2,keepdims=True); a=g+(a-g)*.96; h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w]
    v=1.04-.26*np.clip((np.hypot((x-w*.5)/(w*.5),(y-h*.5)/(h*.52))-.35),0,1)[...,None]; n=np.random.default_rng(1).normal(0,1,(h,w)); n=n[...,None]*2.5
    return Image.fromarray(np.clip(a*v+n,0,255).astype(np.uint8))
S='/tmp/claude-0/s/409149731919/scratchpad/'
FINAL={}
ROUTES={}
from PIL import ImageDraw as _D
HEX=Image.new('L',(1080,1080)); _D.Draw(HEX).polygon([(540,48),(974+4,318),(974+4,1175-420),(541,1428-420),(106-4,1175-420),(106-4,318)],fill=255)
LIFT={('coder','code_poster'):(1.35,1.3,1.2),('neon','desk_rare'):(.62,.54,.86),('neon','chair_rare'):(.68,.6,.9),('neon','bed_rare'):(.85,.78,1.05),('neon','shelf_rare'):(.8,.72,1.0),('neon','wall_socket'):(.42,.38,.6),('gold','wall_socket'):(1.0,.78,.42),('neon','cat_neon'):(1.75,1.6,2.0),('neon','cans_neon'):(1.3,1.2,1.45),('neon','headset'):(1.25,1.15,1.4),('neon','robot_vacuum'):(1.3,1.25,1.5),('neon','gamepad'):(1.35,1.25,1.5),('neon','strip_neon'):(1.4,1.3,1.6)}
NAMES={}
def FINAL_Y(L): return [(NAMES.get(id(q[2])),q[1]) for q in L]
def tint(im,t):
    a=np.asarray(im).astype(np.float32); a[...,:3]=np.clip(a[...,:3]*np.array(t),0,255); return Image.fromarray(a.astype(np.uint8),'RGBA')
def base(st):
    r=base0(st)
    if HAND and st!='coder':     # один и тот же фон за комнатой во всех стилях
        m=Image.new('L',r.size); _D.Draw(m).polygon([(x,y+420) for x,y in ((540,36),(1008,312),(1010,776),(545,1052),(74,776),(76,312))],fill=255); q=Image.open(D2/'room_coder_raw.png').convert('RGB'); q.paste(r,(0,0),m.filter(ImageFilter.GaussianBlur(5))); return q
    return r
def base0(st):
    if HAND and (D2/f'room_{st}_raw.png').exists(): 
        n=Image.open(D2/f'room_{st}_raw.png').convert('RGB'); q=C.SETS[st]['room']; o=p.base if q is None else Image.open(p.store.path(p.store.best_for_style(q))).convert('RGB')
        m=p.zones.surfaces; m=Image.fromarray((np.asarray(m)>0).astype(np.uint8)*255) if not isinstance(m,Image.Image) else m.convert('L')
        x,y=n.copy(),o.copy(); x.putalpha(m); y.putalpha(m); f=match(x,y,.5).convert('RGB'); n.paste(f,(0,0),m.filter(ImageFilter.GaussianBlur(1))); return geometry.blend(n,Image.open(p.store.path(pl[C.SETS[st]['window']]['id'])).convert('RGB'),p.zones.glass)
    s=C.SETS[st]; r=p.base if s['room'] is None else Image.open(p.store.path(p.store.best_for_style(s['room'])))
    w=Image.open(p.store.path(pl[s['window']]['id'])).convert('RGB'); return geometry.blend(r.convert('RGB'),w,p.zones.glass)
def glow(r,im,xy,k):
    l=Image.new('RGB',r.size); l.paste(im,xy,im); a=np.asarray(l).astype(np.float32); m=a.max(2)*(a.max(2)-a.min(2)>90); a*=(m>120)[...,None]
    b=np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(26))).astype(np.float32)*k
    q=np.asarray(r).astype(np.float32); return Image.fromarray((255-(255-q)*(255-np.clip(b,0,255))/255).astype(np.uint8))
def spline(P,n=24):
    P=[P[0],*P,P[-1]]; o=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        for i in range(n):
            q=i/n; o.append(tuple(.5*(2*b[k]+(c[k]-a[k])*q+(2*a[k]-5*b[k]+4*c[k]-d[k])*q*q+(3*b[k]-a[k]-3*c[k]+d[k])*q**3) for k in (0,1)))
    return o+[P[-2]]
POS={}
def at_(q):
    # точка провода: (u,v,z) на полу или ('@',вещь,доля x,доля y[,сдвиг px]) — место на самой вещи
    if q[0]!='@': return G.project(*q)
    x,y,w,h=POS[q[1]]; d=q[4:] or (0,0); return (x+q[2]*w+d[0],y+q[3]*h+d[1])
def cable(r,pts,col,w=5,gl=0,tail=0):
    from PIL import ImageDraw
    Z=3; sp=spline([at_(q) for q in pts]); sp=sp[-24*tail-1:] if tail else sp; box=(0,420,1080,1500); sc=[(x*Z,(y-420)*Z) for x,y in sp]
    def line(wd,off=(0,0)):
        m=Image.new('L',(1080*Z,1080*Z)); d=ImageDraw.Draw(m); q=[(x+off[0]*Z,y+off[1]*Z) for x,y in sc]; d.line(q,fill=255,width=round(wd*Z),joint='curve'); e=wd*Z/2
        for x,y in (q[0],q[-1]): d.ellipse((x-e,y-e,x+e,y+e),fill=255)
        return m.resize((1080,1080),Image.LANCZOS)
    c=r.crop(box); c.paste((6,4,10),(0,0),line(w+2,(1.5,3)).filter(ImageFilter.GaussianBlur(2.2)).point(lambda v:int(v*.75)))
    if gl:
        b=np.asarray(Image.composite(Image.new('RGB',c.size,col),Image.new('RGB',c.size),line(w+2)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32)*gl; q=np.asarray(c).astype(np.float32); c=Image.fromarray((255-(255-q)*(255-np.clip(b,0,255))/255).astype(np.uint8))
    c.paste(tuple(int(v*.45) for v in col),(0,0),line(w)); c.paste(col,(0,0),line(w-1.4,(-.2,-.4))); c.paste(tuple(int(v+(255-v)*.55) for v in col),(0,0),line(1,(-.5,-w*.2)))
    def cap(ps):       # вилка на конце: провод заметно входит в вещь
        o=[ps[0]]; n=0
        for a,b in zip(ps,ps[1:]):
            n+=((a[0]-b[0])**2+(a[1]-b[1])**2)**.5; o.append(b)
            if n>6: break
        m=Image.new('L',(1080*Z,1080*Z)); ImageDraw.Draw(m).line([(x*Z,(y-420)*Z) for x,y in o],fill=255,width=round((w+1.6)*Z)); return m.resize((1080,1080),Image.LANCZOS)
    for ps,q in ((sp[::-1],pts[-1]),)+(() if tail else ((sp,pts[0]),)):
        if q[0]=='@':
            m=cap(ps); c.paste((14,13,18),(0,0),m.filter(ImageFilter.MaxFilter(3))); c.paste((52,50,60),(0,0),m)
    r.paste(c,box[:2]); return r
def light(r,at,col,rad,k):
    from PIL import ImageDraw
    m=Image.new('L',r.size); ImageDraw.Draw(m).ellipse((at[0]-rad,at[1]-rad*.7,at[0]+rad,at[1]+rad*.7),fill=int(255*k)); m=np.asarray(m.filter(ImageFilter.GaussianBlur(rad*.45))).astype(np.float32)[...,None]/255*np.array(col,np.float32)
    q=np.asarray(r).astype(np.float32); return Image.fromarray((255-(255-q)*(255-m)/255).astype(np.uint8))
def room(st,wall,floor,top,t,g,cables=(),lights=()):
    r=base(st)
    for x,side,d,z,k in wall:      # d — метры от угла вдоль стены, z — высота центра
        it=p.load_item(pl[x]['id']); im=T.on_wall(it.image,round(it.width*k),side); s=1 if side=='right' else -1
        cx=540+s*d*G.AX*G.M; cy=928+d*G.AY*G.M-z*G.AZ*G.M; xy=(round(cx-im.width/2),round(cy-im.height/2))
        if g and 'neon' in x or x=='hex_panels': r=glow(r,im,xy,g)
        sh=Image.new('L',r.size); sh.paste(120,(xy[0]+4,xy[1]+5),im.getchannel('A')); r.paste((8,6,12),(0,0),sh.filter(ImageFilter.GaussianBlur(4)))
        POS[x]=(*xy,im.width,im.height); im=im if 'neon' in x else tint(im,LIFT.get((st,x)) or t); r.paste(im,xy,im)
    L=[]
    for x0,mode,u,v,fl in floor:
        x=x0.split('#')[0]
        it=p.load_item(pl[x]['id']); cat=it.meta['category']; im=ImageOps.mirror(it.image) if fl else it.image; at=G.project(u,v)
        if it.meta.get('slot')=='table': cat='prop'
        if mode=='b':
            h=im.height*it.width/im.width; f=G.feet(im,cat); B=f['corners'][0]; at=(at[0]+(f['foot'][0]-B[0])*it.width, at[1]+(f['foot'][1]-B[1])*h)
        fd=G.feet(im,cat); H0=im.height*it.width/im.width; d=G.keep_inside(G.outline(fd,it.width,H0,at)); at=(at[0]+d[0],at[1]+d[1])
        if max(map(abs,d))>.5: print(st,x,'сдвиг px',round(d[0]),round(d[1]))
        FINAL.setdefault(st,[]).append((x0,round(at[0],1),round(at[1],1)))
        f=G.feet(im,cat)['foot']; POS[x0]=(at[0]-f[0]*it.width,at[1]-f[1]*H0,it.width,H0)
        NAMES[id(im)]=x0; L.append((0 if cat=='rug' else 1,at[1],im,it.width,at,cat,[q for q in top if q[0]==x0]))
    for o in L[:len(floor)]:     # места мелочей на поверхностях нужны проводам заранее
        for _,x,du,dv,z,k in o[6]:
            it=p.load_item(pl[x]['id']); W=round(it.width*k); H=W*it.image.height/it.image.width; z=z if z else (o[2].height*o[3]/o[2].width-o[3]*G.SLOPE)/(G.AZ*G.M)
            q=(o[4][0]+(du-dv)*G.AX*G.M, o[4][1]+(du+dv)*G.AY*G.M-z*G.AZ*G.M); POS[x]=(q[0]-W/2,q[1]-H+W*.25,W,H)
    THINGS=[]; CEN={}; bad=[]
    def thing(k,im,xy,w,h,box):
        m=Image.new('L',(1080,1080)); m.paste(im.getchannel('A').resize((w,h),Image.LANCZOS),(round(xy[0]),round(xy[1])-420)); THINGS.append((k,box,m))
        o=ImageChops.multiply(m,ImageChops.invert(HEX)).point(lambda v:255*(v>128)); n=np.asarray(o).sum()//255
        if n: bad.append((k,int(n),o.getbbox()))
    for _,_,im,w,at,cat,ts in L:
        k=NAMES[id(im)]; H0=im.height*w/im.width; b=[K.unproject(*q) for q in G.outline(G.feet(im,cat),w,H0,at)]; box=[max(q[0] for q in b),max(q[1] for q in b)]
        zt=.775 if k.startswith('desk') else (H0-w*G.SLOPE)/(G.AZ*G.M) if k.startswith(('stand','rig','miner','shelf')) else .5 if k.startswith('bed') else 9
        CEN[k]=(*K.unproject(*at),zt)
        if cat=='rug': continue
        thing(k,im,POS[k][:2],w,round(H0),(*box,zt))
        for _,x,du,dv,z,kk in ts:
            it=p.load_item(pl[x]['id']); a=it.width*kk/2/G.M*.9; u0,v0,_=CEN[k]; W=it.width*kk; H=W*it.image.height/it.image.width; z1=z or zt; q=G.project(u0+du,v0+dv,z1); thing(k+'/'+x,it.image,(q[0]-W/2,q[1]-H+W*.25),round(W),round(H),(u0+du+a,v0+dv+a,9))
    if bad: print('ЗА КОМНАТОЙ',st,bad)
    BOX={k:b for k,b,_ in THINGS}
    def pt(q):
        if q[0]=='S': u,v,z=CEN[q[1]]; return (u+q[2],v+q[3],z+q[4])
        if q[0]!='@': return q
        x,y,w,h=POS[q[1]]; X=x+q[2]*w; Y=y+q[3]*h; d=(X-540)/(G.AX*G.M)
        if q[4]=='Z': return (*K.unproject(X,Y,q[5]),q[5])
        u,v=(BOX[q[1]][1]+d,BOX[q[1]][1]) if q[4]=='L' else (BOX[q[1]][0],BOX[q[1]][0]-d)
        return (u,v,(928+(u+v)*G.AY*G.M-Y)/(G.AZ*G.M))
    for _,_,im,w,at,cat,ts in sorted(L,key=lambda q:q[:2]):
        r=G.put(r,tint(im,LIFT.get((st,NAMES[id(im)].split('#')[0])) or t),w,at,cat)
        if HAND and NAMES[id(im)] in SHINE: r=bloom(r,im,NAMES[id(im)],w,at,cat)
        for _,x,du,dv,z,k in ts:       # мелочь на поверхности: смещение от центра опоры в метрах и высота
            it=p.load_item(pl[x]['id']); W=round(it.width*k); H=W*it.image.height/it.image.width
            z=z if z else (im.height*w/im.width-w*G.SLOPE)/(G.AZ*G.M)
            q=(at[0]+(du-dv)*G.AX*G.M, at[1]+(du+dv)*G.AY*G.M-z*G.AZ*G.M); sm=tint(it.image,LIFT.get((st,x)) or t).resize((W,round(H)),Image.LANCZOS)
            sh=Image.new('L',r.size); sh.paste(120,(round(q[0]-W/2+2),round(q[1]-H+W*.25+2)),sm.getchannel('A')); r.paste((8,6,12),(0,0),sh.filter(ImageFilter.GaussianBlur(2)))
            r.paste(sm,(round(q[0]-W/2),round(q[1]-H+W*.25)),sm)
    for c in cables:
        P=[pt(q) for q in c['points']]; line=K.route(P); f=r.crop((0,420,1080,1500)); U=c.get('under',()); TH=[(k,(b[0],b[1],9) if k in U else b,m) for k,b,m in THINGS]; own=tuple(() if n in U else tuple(t for t in {x for x,_,_ in THINGS} if t==n or t.startswith(n+'/')) for n in (c['from'],c['to']))
        if not K.inside(line): print('ПРОВОД ЗА ПОЛОМ',st,c['from'],c['to'])
        ROUTES.setdefault(st,[]).append({'from':c['from'],'to':c['to'],'color':c['color'],'width':c.get('width',3.6),'glow':c.get('glow',0),'line':P,'behind':list(U),'plugs':list(c.get('plugs',(True,True))),'jacks':list(c.get('jacks',(False,False)))})
        r.paste(K.draw(f,line,c['color'],TH,c.get('width',3.6),c.get('glow',0),own,c.get('plugs',(True,True)),c.get('jacks',(False,False))),(0,420))
    for l in lights: r=light(r,G.project(*l[0]),*l[1:])
    if HAND and st=='neon':      # неон светит: яркие насыщенные места дают мягкое сияние
        a=np.asarray(r).astype(np.float32); m=np.clip((a.max(2)-150)/70,0,1)*np.clip((a.max(2)-a.min(2)-70)/60,0,1); l=Image.fromarray((a*m[...,None]).astype(np.uint8))
        b=sum(np.asarray(l.filter(ImageFilter.GaussianBlur(q))).astype(np.float32)*k for q,k in ((3,.45),(11,.6),(34,.75))); r=Image.fromarray((255-(255-a)*(255-np.clip(b,0,255))/255).astype(np.uint8))
    r=r.crop((0,420,1080,1500)); return grade(r) if HAND else r
def lay(r,rug=True,extra=()):
    return ([(f'rug_{r}','c',2.0,2.35,0)] if rug else [])+[(f'desk_{r}','b',.08,.5,0),(f'chair_{r}','c',1.45,1.35,0),(f'bed_{r}','b',2.85,.1,1),(f'shelf_{r}','b',.08,2.3,1),(f'stand_{r}','b',3.2,2.3,0),*extra]
BLK=(38,38,44)
A=dict(
 coder=lambda: room('coder',[('hustle_poster','left',.52,2.45,.9),('chart_poster','left',1.62,2.35,1),('poster','left',2.85,2.35,1),('sticky_notes','left',1.72,1.68,.8),('code_poster','right',.34,2.55,.72),('whiteboard','right',3.12,1.95,.9),('wall_socket','right',2.42,.66,.8)],
   lay('common',False,[('backpack','c',2.25,.4,0),('plant_common','c',.35,.25,0),('rig_blue','c',2.38,3.33,0),('rig_red','c',3.1,3.32,0),('stand_common#2','b',1.05,3.1,0),('trash_bin','c',1.0,2.72,0),
     ('paper_balls','c',.85,2.2,0),('papers','c',1.95,.95,0),('sneakers','c',1.95,1.6,0),('pizza_box','c',1.85,2.1,0),('power_strip','c',1.4,2.3,0),('power_strip#2','c',3.76,3.16,0),('cans','c',2.4,2.05,0)]),
   [('desk_common','mug',-.12,.55,.77,1),('desk_common','noodle_open',.0,.72,.77,1),('desk_common','cans',.27,.62,.77,.85),('shelf_common','kettle',-.06,-.5,0,1),('shelf_common','noodles',-.06,-.12,0,1),('shelf_common','noodle_open',.08,.12,0,.9),('shelf_common','books',-.08,.42,0,.8),('stand_common','router',0,0,0,1.1),('stand_common#2','cat_tabby',0,0,0,1.02)],(.97,.93,.9),0,
   [dict([('from','wall_socket'),('to','power_strip#2')],color=BLK,points=[(2.33,.01,.62),(2.35,.05,.5),(2.36,.1,.12),(2.42,.2,0),(2.7,.6,0),(3.2,1.3,0),(3.6,1.9,0),(3.74,2.3,0),(3.77,2.6,0),(3.76,2.8,0),('@','power_strip#2',.98,.28,'Z',.02)],width=2.5,plugs=(True,False)),
    dict([('from','power_strip#2'),('to','power_strip')],color=(92,92,100),points=[('@','power_strip#2',0.389,0.496,'Z',.07),(3.62,3.2,.09),(3.52,3.05,.01),(3.36,2.9,0),(2.95,2.86,0),(2.5,2.78,0),(2.1,2.84,0),(1.75,2.82,0),(1.5,2.74,0),('@','power_strip',.03,.8,'Z',.02)],width=2.5,plugs=('S',False)),
    dict([('from','desk_common'),('to','power_strip')],color=(92,92,100),points=[('@','desk_common',.255,.365,'Z',.785),(.3,1.6,.785),(.45,1.69,.785),(.62,1.66,.785),(.8,1.7,.785),(.895,1.72,.76),(.915,1.73,.6),(.925,1.72,.3),(.95,1.73,.06),(1.03,1.78,0),(1.2,1.8,0),(1.36,1.88,.01),(1.42,1.98,.07),('@','power_strip',0.801,0.16,'Z',.07)],width=2.6,plugs=(False,'S')),
    dict([('from','desk_common'),('to','power_strip')],color=(176,134,58),points=[(.06,.8,.5),(.07,.9,.05),(.2,1.2,0),(.45,1.5,0),(.62,1.85,0),(.85,2.0,0),(1.02,2.2,0),(1.2,2.27,.02),(1.3,2.28,.08),('@','power_strip',0.526,0.385,'Z',.07)],width=2.5,under=('desk_common',),plugs=(False,'S')),
    dict([('from','power_strip'),('to','rig_blue')],color=(112,102,150),points=[('@','power_strip',0.389,0.496,'Z',.07),(1.52,2.5,.08),(1.6,2.62,.01),(1.62,2.8,0),(1.56,3.0,0),(1.62,3.24,0),(1.84,3.42,0),(2.0,3.6,0),(2.14,3.72,.08),('@','rig_blue',.05,.62,'L'),('@','rig_blue',.15,.55,'L')],width=2.6,plugs=('S',True),jacks=(False,'L')),
    dict([('from','rig_blue'),('to','rig_red')],color=(70,225,185),points=[('@','rig_blue',.40,.60,'L'),('@','rig_blue',.37,.7,'L'),(2.3,3.69,.06),(2.34,3.76,0),(2.5,3.82,0),(2.7,3.79,0),(2.83,3.73,.06),('@','rig_red',.06,.62,'L'),('@','rig_red',.15,.55,'L')],glow=.7,width=2.6,jacks=('L','L')),
    dict([('from','power_strip#2'),('to','rig_red')],color=BLK,points=[('@','power_strip#2',0.526,0.385,'Z',.07),(3.68,3.12,.12),(3.56,3.16,.2),('@','rig_red',.96,.56,'R'),('@','rig_red',.86,.49,'R')],width=2.5,plugs=('S',True),jacks=(False,'R')),
    dict([('from','router'),('to','power_strip#2')],color=BLK,points=[('S','stand_common',.13,-.1,.02),('S','stand_common',.2,-.17,.01),('S','stand_common',.26,-.27,-.06),(3.76,2.2,.1),(3.8,2.3,0),(3.825,2.52,0),(3.82,2.76,0),(3.8,2.9,.05),('@','power_strip#2',0.801,0.16,'Z',.07)],width=2.5,plugs=(True,'S'))],
   [((1.35,.75,0),(140,90,255),110,.22)]),
 neon=lambda: room('neon',[('neon_chart','left',1.35,2.15,.95),('hex_panels','left',2.75,2.25,.8),('neon_cat','right',3.1,2.0,1),('wall_socket','left',1.86,1.15,.8)],
   lay('rare',True,[('speaker_rare','b',2.05,.1,0),('miner_rare','b',2.95,3.15,0),('lamp_rare','c',.35,.25,0),('trash_neon','c',1.0,2.8,0),('robot_vacuum','c',1.45,3.3,0),('hoodie','c',2.0,1.72,0),('pizza_box','c',2.1,2.95,0),('strip_neon','c',1.35,2.25,1),('cans_neon','c',2.45,2.15,0),('cans_neon#2','c',2.5,2.32,0)]),
   [('desk_rare','mug',.0,.62,.77,1),('desk_rare','cans_neon',.27,.6,.77,1),('desk_rare','cans_neon',.22,.72,.77,1),('shelf_rare','headset',-.05,-.4,0,1.05),('shelf_rare','gamepad',0,.1,0,1),('stand_rare','router',0,0,0,1.1),('bed_rare','cat_neon',.12,.35,.56,1)],(.86,.78,1.04),.75,
   [dict([('from','wall_socket'),('to','strip_neon')],color=BLK,points=[(.01,1.9,1.12),(.03,1.9,.95),(.05,1.92,.2),(.14,1.98,0),(.6,2.16,0),(.95,2.42,0),(1.15,2.68,0),('@','strip_neon',.03,.8,'Z',.02)],width=2.5,plugs=(True,False)),
    dict([('from','desk_rare'),('to','strip_neon')],color=(96,88,122),points=[('@','desk_rare',.2,.405,'Z',.785),(.32,1.62,.785),(.5,1.67,.785),(.68,1.64,.785),(.82,1.68,.785),(.895,1.7,.76),(.915,1.71,.6),(.925,1.7,.3),(.95,1.72,.06),(1.03,1.78,0),(1.12,1.95,0),(1.22,2.06,.06),('@','strip_neon',0.466,0.445,'Z',.07)],width=2.6,plugs=(False,'S')),
    dict([('from','desk_rare'),('to','strip_neon')],color=(78,92,140),points=[(.06,.8,.5),(.07,.9,.05),(.2,1.2,0),(.45,1.6,0),(.65,1.95,0),(.88,2.1,0),(1.05,2.26,0),(1.2,2.27,.06),('@','strip_neon',0.327,0.555,'Z',.07)],width=2.5,under=('desk_rare',),plugs=(False,'S')),
    dict([('from','strip_neon'),('to','miner_rare')],color=(50,220,255),points=[('@','strip_neon',0.193,0.66,'Z',.07),(1.47,2.45,.08),(1.55,2.58,.01),(1.58,2.82,0),(1.78,3.1,0),(1.84,3.42,0),(2.1,3.66,0),(2.45,3.68,0),(2.7,3.72,0),(2.84,3.78,.08),('@','miner_rare',.0,.73,'L'),('@','miner_rare',.06,.7,'L')],glow=.7,width=2.8,plugs=('S',True),jacks=(False,'L')),
    dict([('from','speaker_rare'),('to','strip_neon')],color=(120,78,116),points=[(2.12,.2,.2),(2.06,.3,.04),(1.95,.5,0),(1.72,.75,0),(1.62,1.1,0),(1.6,1.45,0),(1.4,1.7,0),(1.27,1.88,.03),('@','strip_neon',0.617,0.33,'Z',.07)],width=2.5,under=('speaker_rare',),plugs=(False,'S')),
    dict([('from','router'),('to','miner_rare')],color=BLK,points=[('S','stand_rare',.1,.17,.02),('S','stand_rare',.16,.24,.01),('S','stand_rare',.18,.285,-.04),(3.66,2.9,.2),(3.7,2.98,.02),(3.77,3.14,0),(3.74,3.32,.06),('@','miner_rare',.98,.62,'R'),('@','miner_rare',.94,.58,'R')],width=2.5,jacks=(False,'R'))],
   [((.6,1.4,1.0),(170,90,255),130,.3)]),
 gold=lambda: room('gold',[('gold_bull','left',1.4,2.35,1),('gold_clock','right',3.1,2.05,1),('wall_socket','left',1.86,1.15,.8)],
   lay('legendary',True,[('speaker_legendary','b',2.05,.1,0),('miner_legendary','b',2.95,3.15,0),('lamp_legendary','c',.35,.25,0),('cat_gold','c',2.0,2.3,0),('briefcase','c',1.4,3.35,0),('coins','c',1.72,3.74,0),('trash_gold','c',1.0,2.75,0),('slippers','c',2.0,1.55,0),('cash','c',2.12,3.7,0)]),
   [('desk_legendary','mug',.16,.42,.77,1),('desk_legendary','cash',.02,.66,.77,.62),('shelf_legendary','plant_legendary',-.12,-.4,0,.7),('shelf_legendary','champagne',-.04,.05,0,1),('shelf_legendary','coins',-.14,.5,0,.7)],(1.0,.94,.86),0,
   [dict([('from','wall_socket'),('to','miner_legendary')],color=(150,112,52),width=2.6,points=[(.01,1.9,1.12),(.03,1.9,.95),(.05,1.92,.2),(.14,1.98,0),(.6,2.2,0),(1.05,2.32,0),(1.35,2.6,0),(1.6,2.95,0),(2.0,3.12,0),(2.45,3.22,0),(2.74,3.5,0),(2.85,3.84,.05),('@','miner_legendary',.0,.78,'L'),('@','miner_legendary',.05,.7,'L')],jacks=(False,'L')),
    dict([('from','desk_legendary'),('to','wall_socket')],color=(150,112,52),width=2.6,points=[(.1,1.3,.85),(.07,1.5,.82),(.05,1.68,.86),(.03,1.77,1.0),(.01,1.78,1.12)],under=('desk_legendary',),plugs=(False,True))],
   [((.35,.25,1.75),(255,225,170),130,.3),((.6,1.4,1.0),(255,190,90),110,.2)]))
if __name__=='__main__':
    n=sys.argv[1]; A[n]().save(S+('hand_' if HAND else 'room_')+n+'.png')
