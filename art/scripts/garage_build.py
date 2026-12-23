"""Собрать гараж: слои, тени и запись в layouts.json. Координаты с референса переводятся в координаты комнаты."""
import sys,json; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from pathlib import Path; from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
from garage import P,N,H; from roombot import ground as G, cables as K
S=Path('/tmp/claude-0/s/409149731919/scratchpad'); D=S/'gar'; R=Path('/home/user/Billionsapp/art/rooms'); t=.18; b=-.42
sx=lambda X:540+(X-432)*1.163; sy=lambda Y:619+(Y-195)*1.1645
# ---- комната ----
base=Image.open(D/'base.png').convert('RGB'); rim=Image.new('L',base.size,0); d=ImageDraw.Draw(rim)
d.polygon([P(0,0,H),P(0,N,H),P(-t,N+t,H),P(-t,-t,H)],fill=255); d.polygon([P(0,0,H),P(N,0,H),P(N+t,-t,H),P(-t,-t,H)],fill=255)
base.paste(Image.open(S/'garage_empty.png').convert('RGB'),(0,0),rim.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.6))); base.save(R/'garage_empty.webp',quality=90)
fr=Image.open(D/'fr.png').convert('RGBA'); m=Image.new('L',(2160,2160),0); d=ImageDraw.Draw(m)
for p in ([(81,724),(122,735),(138,752),(150,775),(165,800),(190,826),(186,836),(81,772)],[(355,874),(378,879),(410,893),(428,910),(450,940),(470,965),(486,986),(486,997),(478,997),(336,908),(336,897),(350,891)],[(912,796),(912,808),(925,805),(997,765),(997,724),(985,729),(960,745),(945,760),(930,776)]): d.polygon([(2*x,2*y) for x,y in p],fill=255)
fr.putalpha(m.resize((1080,1080),Image.LANCZOS)); fr.save(R/'garage_front.webp',quality=90)
# ---- вещи: имя, ширина, категория ----
FLOOR={'car_old':('Старая машина',222,'car'),'car_sport':('Спорткар «Искра»',246,'car'),'workbench':('Верстак',178,'desk'),'tires':('Шины',90,'prop'),'boxes':('Коробки',88,'box'),'bike':('Велосипед',106,'bike'),
 'desk_garage':('Стол с двумя экранами',178,'box'),'chair_garage':('Кресло',58,'chair'),'box_parts':('Коробка с деталями',72,'box'),'gas_tank':('Баллон',29,'prop'),'can_red':('Красная канистра',36,'box'),'oil_bottle':('Масло',27,'prop'),
 'can_green':('Старая канистра',37,'box'),'battery':('Зарядка для аккумулятора',54,'box'),'bay':('Место под ферму',170,'box')}
WALL={'power_panel':('Электрощит',58),'switch_box':('Рубильник',30),'meter':('Счётчик',43),'pegboard':('Инструменты',104),'wall_shelf':('Полка с канистрами',116),'wall_clock':('Часы',34),'extinguisher':('Огнетушитель',21),
 'plan_board':('Доска с планом',114),'notes':('Записки',54),'vent_fan':('Вентилятор',46),'tube_lamp':('Лампа',76),'pendant':('Подвесная лампа',42)}
rows={}
def fixcol(n,im):
    a=np.asarray(im).astype(np.float32); r,g,bl=a[...,0],a[...,1],a[...,2]
    if n=='can_red': q=(g>r+4)&(g>bl); a[q,:3]=(30,24,22)
    if n=='car_sport': q=(g>r+4)&(g>bl+4); a[q,:3]=((r+bl)[q]/2)[:,None]
    if n=='notes':
        from scipy import ndimage as ndi
        k=ndi.binary_opening((r>bl+14)&(r>120),iterations=3); k=ndi.binary_fill_holes(ndi.binary_closing(k,iterations=6)); k=ndi.binary_dilation(k,iterations=5); a[...,3]*=ndi.gaussian_filter(k.astype(np.float32),1)
    o=Image.fromarray(a.astype(np.uint8),'RGBA'); o=o.crop(o.getchannel('A').point(lambda v:255*(v>10)).getbbox()); al=o.getchannel('A'); o=ImageEnhance.Color(o.convert('RGB')).enhance(1.12); o.putalpha(al); return o
def ground(n,im,cat):
    w,h=im.size
    if cat in('car','bike'):      # опора по колёсам: дно картинки плюс наклон пола
        L,F,Rr={'car_old':((.035,.70),(.42,.985),(.985,.60)),'car_sport':((.03,.80),(.42,.985),(.985,.50)),'bike':((.10,.60),(.72,.985),(.98,.86))}[n]
        l=G.SLOPE*w/h; f=F; k1=f[0]; L=(f[0]-k1+.03,f[1]-(k1-.03)*l); Rr=(.97,f[1]-(.97-f[0])*l)
        if n=='bike': f=(.80,.975); L=(.70,.975-.10*l); r0=.62; Rr=(f[0]-r0+.02,0); B=(L[0]-r0,L[1]-r0*l); Q=(f[0]-r0,f[1]-r0*l); c=[B,Q,f,L]; c=[(max(0,x),y) for x,y in c]
        else: c=[(L[0]+Rr[0]-f[0],L[1]+Rr[1]-f[1]),Rr,f,L]
        ft=[(c[1][0]+c[3][0])/2,(c[1][1]+c[3][1])/2]; return {'shape':'box','foot':[round(v,4) for v in ft],'corners':[[round(v,4) for v in p] for p in c]}
    return G.feet(im,cat)
sizes={}
for n,(name,w,cat) in FLOOR.items():
    im=fixcol(n,Image.open(D/f'{n}.png').convert('RGBA')); q=None
    if cat in('box','desk'):
        a=G.tilt(im); q=G.rectify(im,.22); print(n,'наклон',[round(v,2) for v in a],'ровно' if q else 'НЕ ВЫРОВНЯТЬ'); im=q or im
    k=min(1,max(3*w,240)/im.width); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(R/f'layers/{n}.webp',quality=90); gr=ground(n,im,cat); sizes[n]=im.size
    sh,pad=G.shadow(im.size,gr); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh.point(lambda v:int(v*(.5 if n=='bay' else 1)))); l.resize((max(1,l.width//3),max(1,l.height//3))).save(R/f'layers/{n}_shadow.webp',quality=80)
    rows[n]=dict(id=n,name=name,slot='floor',rarity='legendary' if n=='car_sport' else 'common',category=cat,width=w,image=f'layers/{n}.webp',ground=gr,shadow=dict(image=f'layers/{n}_shadow.webp',pad=round(pad/im.width,4)))
for n,(name,w) in WALL.items():
    im=fixcol(n,Image.open(D/f'{n}.png').convert('RGBA')); k=min(1,max(3*w,120)/im.width); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(R/f'layers/{n}.webp',quality=90); sizes[n]=im.size
    rows[n]=dict(id=n,name=name,slot='wall',rarity='common',category='wall',width=w,iso=True,image=f'layers/{n}.webp')
L=json.loads((R/'layouts.json').read_text('utf-8')); old={i['id']:i for i in L['items']}
for n,src,w in (('rig_g_blue','rig_blue',98),('rig_g_red','rig_red',98),('cat_garage','cat_tabby',40),('cans_g','cans',None),('paper_g','paper_balls',None)): rows[n]={**old[src],'id':n,'width':w or round(old[src]['width']*.74)}
# ---- расстановка ----
uv=lambda x,y,z=0:[round(v,3) for v in K.unproject(x,y,z)]
OUT=[[540,928],[974,1192],[540,1456],[106,1192]]
def foot(n,X,Y,flip=False,key=None): u,v=uv(sx(X),sy(Y)); return dict(id=n,key=key or n,u=u,v=v,flip=flip)
BAY=[(1.3,5.3),(1.3,3.86),(3.4,1.19),(5.12,3.1),(5.0,5.0)]; BAY=[(u/1.5,v/1.5) for u,v in BAY]
floor=[foot('car_old',476,533),foot('workbench',266,552),foot('tires',362,512),foot('boxes',420,470),foot('bike',640,578),foot('desk_garage',738,655),foot('chair_garage',704,680),
 foot('box_parts',698,748),foot('gas_tank',742,722),foot('can_red',560,838),foot('oil_bottle',536,846),foot('can_green',106,650),foot('battery',208,592),foot('cans_g',640,700),foot('paper_g',470,740)]
floor+=[dict(id='bay',key='bay' if i==0 else f'bay#{i+1}',u=round(u,3),v=round(v,3),flip=False) for i,(u,v) in enumerate(BAY)]
for f in floor:      # вся опора на полу, как в игре
    it=rows[f['id']]; w=it['width']; im=Image.open(R/it['image']); h=w*im.height/im.width; at=G.project(f['u'],f['v']); dx,dy=G.keep_inside(G.outline(it['ground'],w,h,at),7,3,OUT)
    if abs(dx)+abs(dy)>.5: f['u'],f['v']=uv(at[0]+dx,at[1]+dy); print('подвинуто',f['key'],round(dx),round(dy))
def wall(n,side,X,Y): x,y=sx(X),sy(Y); a=abs(x-540)/(G.AX*G.M); return dict(id=n,side=side,along=round(a,3),height=round((928+a*G.AY*G.M-y)/(G.AZ*G.M),3),scale=1)
W=[wall('power_panel','left',116,530),wall('switch_box','left',84,556),wall('meter','left',184,510),wall('pegboard','left',246,448),wall('wall_shelf','left',250,388),wall('pendant','left',368,398),wall('vent_fan','right',527,284),
 wall('wall_clock','right',650,413),wall('extinguisher','right',636,493),wall('plan_board','right',700,500),wall('notes','right',776,532),wall('tube_lamp','right',700,440)]
top=[dict(on='boxes',id='cat_garage',du=.1,dv=.17,z=.32,scale=1)]
r=170/2/2/(G.AX*G.M)-.03; Z=.03
def edge(i,e): u,v=BAY[i]; return {'+u':(u+r,v),'-u':(u-r,v),'+v':(u,v+r),'-v':(u,v-r)}[e]
BLACK,RED=[44,43,48],[122,44,40]; cab=[]
def link(a,b,A,B,mid,off):       # два провода рядом: чёрный и красный, как на референсе
    for s,col in ((-1,BLACK),(1,RED)):
        o=.03*s; q=lambda p,z=0:[round(p[0]+o*off[0],3),round(p[1]+o*off[1],3),z]
        cab.append(dict(**{'from':a,'to':b},color=col,width=2.7,glow=0,line=[q(A,Z),*[q(p) for p in mid(s)],q(B,Z)],behind=[],plugs=[True,True],jacks=[False,False]))
key=lambda i:'bay' if i==0 else f'bay#{i+1}'; c0=uv(*[162,1172]); a=edge(0,'-u'); link('power_panel',key(0),c0,a,lambda s:[(c0[0]+.12,c0[1]+.03*s),(a[0]-.1,a[1])],(0,1))
a,b_=edge(0,'-v'),edge(1,'+v'); link(key(0),key(1),a,b_,lambda s:[((a[0]+b_[0])/2+.05,(a[1]+b_[1])/2)],(1,0))
a1,b1=edge(0,'+u'),edge(4,'-u'); link(key(0),key(4),a1,b1,lambda s:[(a1[0]+.25,a1[1]+.03),(a1[0]+.75,a1[1]-.12+.03*s),(a1[0]+1.2,a1[1]+.02-.04*s),(b1[0]-.2,b1[1]+.02)],(0,1))
a2,b2=edge(1,'+u'),edge(2,'+v'); link(key(1),key(2),a2,b2,lambda s:[(a2[0]+.22,a2[1]+.02),(a2[0]+.62,a2[1]-.18+.03*s),(b2[0]-.12,b2[1]+.68),(b2[0]+.02,b2[1]+.22)],(.7,.7))
a3,b3=edge(2,'+u'),edge(3,'-v'); link(key(2),key(3),a3,b3,lambda s:[(a3[0]+.16,a3[1]+.03),(b3[0]-.2,a3[1]+.3+.03*s),(b3[0]-.02,b3[1]-.24)],(.7,-.7))
a4,b4=edge(3,'+v'),edge(4,'-v'); link(key(3),key(4),a4,b4,lambda s:[((a4[0]+b4[0])/2+.05,(a4[1]+b4[1])/2)],(1,0))
a5=edge(2,'+u'); D5=next(f for f in floor if f['id']=='desk_garage'); cab.append(dict(**{'from':'desk_garage','to':key(2)},color=BLACK,width=2.5,glow=0,line=[[round(D5['u']-.1,3),round(D5['v']-.1,3),.05],[round(D5['u']-.25,3),round(D5['v']+.12,3),0],[round(a5[0]+.62,3),round(a5[1]+.02,3),0],[round(a5[0]+.25,3),round(a5[1]-.12,3),0],[round(a5[0],3),round(a5[1]-.1,3),Z]],behind=['desk_garage'],plugs=[False,True],jacks=[False,False]))
L['items']=[i for i in L['items'] if i['id'] not in rows]+list(rows.values())
warm=[255,196,120]; lights=[dict(at=[0,0,0],color=warm,radius=110,power=.3)]
def light(x,y,rad,pw,col=warm): u,v=uv(sx(x),sy(y)); return dict(at=[u,v,0],color=col,radius=rad,power=pw)
L['rooms']['garage']=dict(title='Гараж',empty='garage_empty.webp',front='garage_front.webp',outline=OUT,light=[1,1,1],glow=0,wall=W,floor=floor,top=top,rig=['rig_g_blue','rig_g_red'],cables=cab,lights=[light(368,425,95,.3),light(702,455,95,.26,[255,232,190])],lift={})
# ---- слоты в комнатах: всего по три фермы ----
L['items']=[i for i in L['items'] if i['id']!='bay_room']+[{**rows['bay'],'id':'bay_room','width':128}]; r=.27
for st,spots,rig,rigs,col in (('coder',[(2.85,2.42)],'rig_red',['rig_blue'],[92,92,100]),('neon',[(2.85,2.45),(2.53,3.42)],'miner_rare',['miner_rare'],[70,62,96]),('gold',[(2.72,2.5),(2.53,3.3)],'miner_legendary',['miner_legendary'],[92,74,40])):
    R_=L['rooms'][st]; R_['floor']=[f for f in R_['floor'] if f['id']!='bay_room']; R_['cables']=[c for c in R_['cables'] if not c['from'].startswith('bay')]; g_=next(f for f in R_['floor'] if f['key']==rig); R_['rig']=rigs; R_['rig_scale']=.8
    for i,(u,v) in enumerate(spots):
        k='bay_room' if i==0 else f'bay_room#{i+1}'; R_['floor'].append(dict(id='bay_room',key=k,u=u,v=v,flip=False))
        ln=[[u,round(v+r,3),.03],[u+.02,round(v+r+.12,3),0],[round(g_['u']-.12,3),round(g_['v']-.42,3),0],[round(g_['u']-.05,3),round(g_['v']-.3,3),.06]] if i==0 else [[round(u+r,3),round(v-.06,3),.03],[round(u+r+.05,3),round(v-.08,3),.02],[round(g_['u']-.33,3),round(g_['v']-.03,3),.05]]
        R_['cables'].append(dict(**{'from':k,'to':rig},color=col,width=2.5,glow=0,line=ln,behind=[],plugs=[True,True],jacks=[False,False]))
(R/'layouts.json').write_text(json.dumps(L,ensure_ascii=False,indent=1),'utf-8'); print('ok',len(rows))
