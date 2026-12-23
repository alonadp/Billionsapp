"""Студия, шаг 3: слои вещей, окна, цены и расстановка в layouts.json. Размеры здесь в метрах, в игре единица 1,5 м."""
import sys,json; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import numpy as np; from pathlib import Path; from PIL import Image,ImageDraw,ImageFilter,ImageEnhance; from scipy import ndimage as ndi
import sgen as Q; from roombot import ground as G, cables as K
R=Path('/home/user/Billionsapp/art/rooms'); O=Q.O; SC=round(2/3,4); OUT=[[540,928],[974,1192],[540,1456],[106,1192]]
L=json.loads((R/'layouts.json').read_text('utf-8')); rows={}
def fix(n,im):
    a=np.asarray(im).astype(np.float32); r,g,b=a[...,0],a[...,1],a[...,2]
    if n in('dining_rare','cabinets_rare','sofa_neon2','armchair_rare'): a[...,3]*=~((g>r+22)&(g>b+14))
    if n=='dining_rare': a[:int(a.shape[0]*.1),:,3]=0
    if n=='cabinets_rare': l_,_=ndi.label(a[...,3]>120); a[...,3]*=ndi.binary_dilation(l_==1+np.argmax(np.bincount(l_.ravel())[1:]),iterations=1)
    if n=='cabinets_legendary':
        al=a[...,3]>120; f=ndi.binary_closing(np.pad(al,40),iterations=22)[40:-40,40:-40]&~al; f=ndi.binary_opening(f,iterations=2); a[f]=(14,14,18,255)
    if n=='arcade_rare':        # пустой экран: нарисовать игру
        m=ndi.binary_opening(np.minimum(np.minimum(r,g),b)>196,iterations=4); l,k=ndi.label(m); m=l==1+np.argmax(np.bincount(l.ravel())[1:]); m=ndi.binary_fill_holes(ndi.binary_dilation(m,iterations=5)); ys,xs=np.where(m); x0,x1=xs.min(),xs.max(); yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]
        s=(xx-x0)/(x1-x0); top=np.array([np.where(m[:,min(max(x,x0),x1)])[0].min() if m[:,min(max(x,x0),x1)].any() else 0 for x in range(a.shape[1])]); hh=np.median([np.ptp(np.where(m[:,x])[0]) for x in range(x0+8,x1-8)]); v=(yy-top[xx])/hh
        c=np.stack([30+60*v,18+30*v,74+70*v],-1); gx,gy=np.floor(s*16),np.floor(v*18); inv=((gy==3)|(gy==6))&(gx%4<2)&(gx>0)&(gx<15); inv2=(gy==4)&(gx%4<1)&(gx>0); ship=((gy==15)&(gx>6)&(gx<10))|((gy==14)&(gx==8)); shot=(gx==8)&(gy>8)&(gy<12)
        c[inv]=(110,240,190); c[inv2]=(250,120,220); c[ship]=(255,214,90); c[shot]=(255,255,255); a[m,:3]=c[m]
    o=Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'); o=o.crop(o.getchannel('A').point(lambda v:255*(v>10)).getbbox()); al=o.getchannel('A'); o=ImageEnhance.Color(o.convert('RGB')).enhance(1.1); o.putalpha(al); return o
def save(n,im,w): k=min(1,max(3*w,240)/im.width); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); im.save(R/f'layers/{n}.webp',quality=90); return im
def rar(n): return 'legendary' if n.endswith('legendary') else 'rare' if n.endswith(('rare','neon2')) else 'common'
def floor_item(n,name,w,cat,im,src=None):
    if cat=='box': im=G.rectify(im,.22) or im
    im=save(n,im,w); gr=G.feet(im,cat); sh,pad=G.shadow(im.size,gr); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh); l.resize((max(1,l.width//3),max(1,l.height//3))).save(R/f'layers/{n}_shadow.webp',quality=80)
    rows[n]=dict(id=n,name=name,slot='floor',rarity=rar(n),category=cat,width=w,image=f'layers/{n}.webp',ground=gr,shadow=dict(image=f'layers/{n}_shadow.webp',pad=round(pad/im.width,4)))
def wall_item(n,name,w,im,iso='left'): save(n,im,w); rows[n]=dict(id=n,name=name,slot='wall',rarity=rar(n),category='wall',width=w,iso=iso,image=f'layers/{n}.webp')
NAMES={'sofa_common':'Старый диван','sofa_neon2':'Геймерский диван','sofa_legendary':'Диван «Честер»','tv_common':'Телевизор с приставкой','tv_rare':'Неоновый телевизор','tv_legendary':'Телевизор в золоте','kitchen_common':'Старая кухня','kitchen_rare':'Неоновая кухня','kitchen_legendary':'Кухня из мрамора',
'fridge_common':'Старый холодильник','fridge_rare':'Холодильник с энергетиками','fridge_legendary':'Мраморный холодильник','dining_common':'Обеденный стол','dining_rare':'Неоновый стол','dining_legendary':'Мраморный стол','coffee_common':'Столик с пиццей','coffee_rare':'Стеклянный столик','coffee_legendary':'Столик с шахматами',
'cabinets_common':'Кухонные шкафчики','cabinets_rare':'Неоновые шкафчики','cabinets_legendary':'Мраморные шкафчики','armchair_common':'Жёлтое кресло','armchair_rare':'Неоновое кресло','armchair_legendary':'Кресло «Честер»','arcade_rare':'Игровой автомат','aquarium_rare':'Аквариум','wardrobe_common':'Старый шкаф','wardrobe_legendary':'Чёрный шкаф','washer_common':'Стиральная машина'}
for n,name in NAMES.items():
    im=fix(n,Image.open(O/f'{n}.png').convert('RGBA')); w=round(Q.blockout(Q.I2[n][0])[1]*1.5)
    wall_item(n,name,w,im) if n.startswith('cabinets') else floor_item(n,name,w,'box',im)
# плетёный коврик: кольца, нарисованные кодом
W=1140; H_=round(W*.61); yy,xx=np.mgrid[:H_,:W]; rng=np.random.default_rng(5); r=np.hypot((xx-W/2)/(W/2-6),(yy-H_/2)/(H_/2-6))+.004*ndi.gaussian_filter(rng.normal(0,1,(H_,W)),14)*14; th=np.arctan2(yy-H_/2,(xx-W/2)*.61)
ring=np.floor(r*15); pal=np.array([(178,92,70),(214,190,150),(120,84,72),(226,206,170),(160,120,84)],float); c=pal[(ring.astype(int))%5]; f=r*15-ring; br=np.sin(th*np.maximum(ring,1)*9+ring*2+f*3); c=c*(.86+.1*br+.05*ndi.gaussian_filter(rng.normal(0,1,(H_,W)),1.2)*2)[...,None]; c[(f<.09)|(r>.985)]*=.45
im=Image.fromarray(np.dstack([np.clip(c,0,255),255*(r<1)]).astype(np.uint8),'RGBA'); floor_item('rug_common','Плетёный ковёр',380,'rug',im)
# окна: рама со старой комнаты, вид отдельно
def window(n,name,src,view=None):
    im=Image.open(R/src).convert('RGB').crop((590,570,800,1130)).resize((840,2240),Image.LANCZOS); k=4/3
    dx=-3 if src.startswith('gold') else 0; pl=lambda p:[((x+dx)*k,y*k) for x,y in p]; m=Image.new('L',im.size); ImageDraw.Draw(m).polygon(pl([(98,84),(523,322),(523,1030),(552,1046),(552,1073),(526,1088),(60,838),(56,800),(98,797)] if not dx else [(107,87),(535,326),(535,1032),(557,1050),(557,1078),(536,1094),(76,840),(72,808),(107,802)]),fill=255)
    if view is not None:
        for p in ([(217,281),(518,446),(518,618),(217,458)],[(217,505),(518,674),(518,915),(217,752)]):
            g=Image.new('L',im.size); ImageDraw.Draw(g).polygon(pl(p),fill=255); im.paste(view.resize((420,1000)).transform(im.size,Image.AFFINE,(420/(301*k),0,-217*420/301,-(.55)*1000/(480*k),1000/(480*k),(-(270)+.55*217)*1000/480),Image.BICUBIC),(0,0),g)
    im=im.convert('RGBA'); im.putalpha(m.filter(ImageFilter.GaussianBlur(1.2))); im=im.crop(m.getbbox()); wall_item(n,name,164,im,'right'); rows[n]['rarity']='rare' if 'sunset' in n else 'legendary' if 'sea' in n else 'common'
tv=Image.open(O/'tv_legendary_raw.png').convert('RGB'); sea=tv.transform((900,560),Image.QUAD,(298,416,302,668,722,434,722,172),Image.BICUBIC)      # море с экрана телевизора
window('window_city','Окно: неоновый город','coder_empty.webp'); window('window_sunset','Окно: закат','gold_empty.webp'); window('window_sea','Окно: море','coder_empty.webp',ImageEnhance.Color(sea.crop((300,40,640,560))).enhance(1.15))
im=Image.open(R/'coder_empty.webp').convert('RGB').crop((590,570,800,1130)).resize((840,2240),Image.LANCZOS); m=Image.new('L',im.size); k=4/3
ImageDraw.Draw(m).polygon([(x*k,y*k) for x,y in [(92,942),(104,915),(140,903),(164,918),(200,925),(246,950),(285,968),(322,990),(360,1010),(400,1040),(440,1062),(444,1090),(475,1112),(485,1140),(485,1425),(490,1440),(452,1448),(450,1370),(430,1368),(405,1384),(370,1376),(290,1332),(214,1290),(140,1255),(126,1252),(94,1240)]],fill=255); im=im.convert('RGBA'); im.putalpha(m.filter(ImageFilter.GaussianBlur(1.2))); wall_item('radiator','Батарея',132,im.crop(m.getbbox()),'right')
# ---- группы вещей и цены в звёздах ----
KINDS=[('sofa','Диваны',15,90,350),('armchair','Кресла',10,60,220),('coffee','Столики',8,40,160),('tv','Телевизоры',15,120,400),('kitchen','Кухни',20,140,450),('cabinets','Кухонные шкафчики',10,60,200),('fridge','Холодильники',12,90,300),('dining','Обеденные столы',8,45,180),('bed','Кровати',15,100,350),('desk','Столы с ПК',15,120,400),('chair','Рабочие кресла',8,60,220),
('shelf','Стеллажи',10,70,240),('wardrobe','Шкафы',12,80,260),('stand','Тумбы',5,40,150),('rug','Ковры',10,60,200),('lamp','Лампы',8,40,140),('plant','Растения',6,30,120),('speaker','Колонки',10,60,200),('fun','Развлечения и техника',10,110,300),('window','Окна',10,60,150),('poster','На стену',5,35,120),('cat','Коты',15,60,250),('small','Мелочи',3,15,40)]
kindof=lambda n:next((k for k,*_ in KINDS if n.startswith(k+'_')),None)
SPEC={'cat_tabby':'cat','cat_neon':'cat','cat_gold':'cat','arcade_rare':'fun','aquarium_rare':'fun','washer_common':'fun','robot_vacuum':'fun','radiator':'fun','neon_cat':'poster','hex_panels':'poster','poster':'poster','chart_poster':'poster','hustle_poster':'poster','code_poster':'poster','sticky_notes':'poster','whiteboard':'poster','neon_chart':'poster','gold_bull':'poster','gold_clock':'poster'}
for n in ('trash_bin','trash_neon','trash_gold','paper_balls','papers','cans','cans_neon','noodle_open','pizza_box','sneakers','slippers','headset','gamepad','hoodie','cash','coins','champagne','briefcase','backpack','books'): SPEC[n]='small'
RAR={'cat_neon':'rare','cat_gold':'legendary','robot_vacuum':'rare','neon_cat':'rare','hex_panels':'rare','neon_chart':'rare','gold_bull':'legendary','gold_clock':'legendary','trash_neon':'rare','trash_gold':'legendary','cans_neon':'rare','headset':'rare','gamepad':'rare','hoodie':'rare','cash':'legendary','coins':'legendary','champagne':'legendary','briefcase':'legendary','slippers':'legendary'}
items=[i for i in L['items'] if i['id'] not in rows]+list(rows.values())
for i in items:
    n=i['id']; i.pop('kind',None); i.pop('stars',None); k=SPEC.get(n) or (None if n in('chair_garage','cat_garage') else kindof(n))
    if k: r=RAR.get(n) or i['rarity']; i['rarity']=r; i['kind']=k; i['stars']=dict(zip(('common','rare','legendary'),next(q for q in KINDS if q[0]==k)[2:]))[r]
next(i for i in items if i['id']=='bay_room')['width']=165
next(i for i in items if i['id']=='desk_garage')['width']=267      # в магазине, значит в игре мельче в 1,5 раза: на сцене 178
L['items']=items; I={i['id']:i for i in items}; L['kinds']=[dict(id=k,title=t) for k,t,*_ in KINDS]
LOOK=[('warm','Светлая штукатурка','Тёплый орех',0,0),('white','Белая краска','Шахматная плитка',25,40),('loft','Кирпич','Бетон',60,45),('sage','Зелёная с панелями','Паркет ёлочкой',80,90),('neon','Неоновая','Фиолетовые доски',150,120),('gold','Чёрный мрамор','Мрамор с золотом',350,300)]
L['looks']=dict(wall=[dict(id=n,name=a,stars=x,image=f'shell/wall_{n}.webp') for n,a,_,x,_2 in LOOK],floor=[dict(id=n,name=b,stars=y,image=f'shell/floor_{n}.webp') for n,_,b,_1,y in LOOK])
# ---- расстановка ----
r3=lambda v:round(v,3); U=lambda v:r3(v/1.5)
FL=[('rug_common','rug',2.15,2.15,0),('sofa_common','sofa',.55,2.1,0),('coffee_common','coffee',1.95,2.1,0),('tv_common','tv',1.95,.3,1),('plant_common','plant',.35,.35,0),('speaker_rare','speaker',.98,.3,0),('desk_common','desk',3.6,.48,1),('chair_common','chair',3.6,1.4,1),('stand_common','stand',4.6,.32,0),('bed_common','bed',5.4,1.15,1),
('fridge_common','fridge',.38,3.62,0),('kitchen_common','kitchen',.36,5.02,0),('dining_common','dining',2.05,4.45,0),('trash_bin','trash_bin',1.05,3.75,0),('bay_room','slot1',5.3,3.1,0),('bay_room','slot2',5.3,4.22,0),('bay_room','slot3',5.3,5.34,0),
('power_strip','strip',4.35,1.75,0),('pizza_box','pizza_box',2.7,3.5,0),('paper_balls','paper_balls',2.85,1.35,0),('papers','papers',4.2,2.75,0),('sneakers','sneakers',4.55,2.35,0),('backpack','backpack',3.45,5.4,0),('cans','cans',3.1,4.0,0),('hoodie','hoodie',3.9,4.35,0)]
floor=[]
for n,key,u,v,f in FL:
    it=I[n]; w=it['width']*SC; im=Image.open(R/it['image']); h=w*im.height/im.width; at=G.project(u/1.5,v/1.5); gr=it['ground']; pts=G.outline(gr,w,h,at)
    if f: pts=[(2*at[0]-x,y) for x,y in pts]
    dx,dy=G.keep_inside(pts,7,3,OUT); a,b=K.unproject(at[0]+dx,at[1]+dy)
    if abs(dx)+abs(dy)>1: print('подвинуто',key,round(dx),round(dy))
    floor.append(dict(id=n,key=key,u=r3(a),v=r3(b),flip=bool(f)))
F={f['key']:f for f in floor}
def wl(n,side,al,he,sc=1,key=None): return dict(id=n,**({'key':key} if key else {}),side=side,along=U(al),height=U(he),scale=sc)
wall=[wl('window_sunset','left',1.95,2.05,1.1,'window1'),wl('cabinets_common','left',5.0,2.1,1,'cabinets'),wl('chart_poster','left',3.3,2.42,.85),wl('hustle_poster','left',.72,2.3),wl('poster','right',1.45,2.25,1.05),wl('window_city','right',3.6,2.05,1.1,'window2'),wl('neon_cat','right',5.4,2.15,.9),wl('code_poster','right',2.5,2.35,.85),wl('wall_socket','right',4.48,.42,.8)]
top=[dict(on='desk',id='mug',du=.55,dv=.12,z=.77,scale=1),dict(on='stand',id='lamp_rare',du=0,dv=0,z=0,scale=.55),dict(on='sofa',id='cat_tabby',du=.12,dv=.55,z=.42,scale=1)]
DARK,GREY,WOOD=[38,38,44],[92,92,100],[176,134,58]; cab=[]
def link(a,b,line,col,plugs=(True,True),behind=(),w=2): cab.append(dict(**{'from':a,'to':b},color=col,width=w,glow=0,line=[[U(x),U(y),U(z)] for x,y,z in line],behind=list(behind),plugs=list(plugs),jacks=[False,False]))
su,sv=F['strip']['u']*1.5,F['strip']['v']*1.5; s=[F[f'slot{i}'] for i in(1,2,3)]; S=[(q['u']*1.5,q['v']*1.5) for q in s]; e=.4
link('wall_socket','strip',[(4.48,.02,.42),(4.46,.06,.2),(4.42,.14,.02),(4.3,.6,0),(4.28,1.2,0),(su-.05,sv-.17,.06)],DARK,(True,'S'))
link('desk','strip',[(4.1,.5,.3),(4.14,.62,.05),(4.16,1.0,0),(4.1,1.5,0),(su-.14,sv-.02,.07)],WOOD,(False,'S'),['desk'])
link('strip','slot1',[(su+.05,sv+.15,.07),(su+.08,sv+.4,.01),(su+.05,sv+.95,0),(su+.3,S[0][1]-.05,0),(S[0][0]-e,S[0][1],.045)],GREY,('S',True))
for i in(0,1): link(f'slot{i+1}',f'slot{i+2}',[(S[i][0]-.05,S[i][1]+e,.045),(S[i][0]-.12,S[i][1]+.5,.01),(S[i+1][0]-.05,S[i+1][1]-e,.045)],GREY)
L['rooms']={'studio':dict(title='Студия',scale=SC,outline=OUT,shell=dict(wall='warm',floor='warm'),wallh=2.2,light=[1,1,1],glow=0,wall=wall,floor=floor,top=top,rig=['rig_blue','rig_red'],rig_scale=1,starter='slot1',cables=cab,lights=[dict(at=[U(4.6),U(.32),U(.8)],color=[190,110,255],radius=70,power=.25),dict(at=[U(3.6),U(.9),0],color=[140,90,255],radius=80,power=.2)],lift={}),'garage':L['rooms']['garage']}
g=Image.open(Q.S/'garage_orig.webp').convert('RGB'); m=Image.new('L',(2160,3840)); P=Q.P; t,b,h=.18,-.42,3.7; N=Q.N; ImageDraw.Draw(m).polygon([(x*2,y*2) for x,y in (P(-t,-t,h),P(N+t,-t,h),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,h))],fill=255); g=g.convert('RGBA'); g.putalpha(m.resize(g.size,Image.LANCZOS).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(.7))); g.save(R/'garage_empty.webp',quality=90)
side={w['id']:w['side'] for w in L['rooms']['garage']['wall']}
for i in L['items']:
    if i.get('iso') in(True,'any'): i['iso']=side[i['id']]
L['rooms']['garage']['wallh']=2.47
(R/'layouts.json').write_text(json.dumps(L,ensure_ascii=False,indent=1),'utf-8')
w=Image.new('RGB',(1500,1000),(96,104,120)); T=['window_city','window_sunset','window_sea','radiator','arcade_rare','cabinets_legendary','cabinets_rare','dining_rare','rug_common','sofa_neon2','tv_common','kitchen_common']
for i,n in enumerate(T): q=Image.open(R/I[n]['image']).convert('RGBA'); q.thumbnail((360,320)); w.paste(q,(i%4*375,i//4*333),q)
w.save(Q.S/'z.png'); print(len(rows),'вещей; в магазине',sum('kind' in i for i in L['items']))
