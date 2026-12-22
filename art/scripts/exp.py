import sys,json,io,contextlib; S='/tmp/claude-0/s/409149731919/scratchpad/'; sys.path[:0]=[S,'.']
from pathlib import Path; from PIL import Image
import room2 as R, hand; from roombot import catalog as C, ground as G
g=R.p; ld=g.load_item; rr=R.pl['rig_red']['id']; bl=R.pl['rig_blue']['id']
def load(i):
    it=ld(i)
    if i==rr: it.image=R.red(ld(bl).image)
    if i in (rr,bl): it.width=112
    return it
g.load_item=load
out=Path('art/collection_draft'); cat=json.load(open(out/'catalog.json')); by={r['id']:r for r in cat}
for e in C.ALL:
    if e.slot not in ('floor','table'): continue
    it=load(R.pl[e.slug]['id']); r=by[e.slug]; box=e.cat=='box'
    if box: it.image.save(out/f'{e.slug}.webp',quality=92); r['category']='box'; r['room_width']=it.width
    ft=G.feet(it.image,it.meta['category'] if e.slot=='floor' else 'prop')
    if ft['shape']!='box' and not box: continue
    sh,pad=G.shadow(it.image.size,ft); l=Image.new('RGBA',sh.size,(10,7,14,0)); l.putalpha(sh); l.resize((max(1,l.width//3),max(1,l.height//3))).save(out/f'{e.slug}_shadow.webp',quality=80)
    r.update(ground=ft,shadow={'image':f'{e.slug}_shadow.webp','pad':round(pad/it.image.width,4)})
if 'wall_socket' not in by:
    c0=C.BY_SLUG['wall_socket']; it=load(R.pl['wall_socket']['id']); it.image.save(out/'wall_socket.webp',quality=92); cat.append(dict(n=max(q['n'] for q in cat)+1,id='wall_socket',name=c0.name,slot=c0.slot,rarity=c0.rarity,key=c0.key,flat=c0.flat,category=it.meta['category'],room_width=it.width,image='wall_socket.webp'))
json.dump(cat,open(out/'catalog.json','w'),ensure_ascii=False,indent=1)
L=json.load(open(out/'layouts.json')); orig=R.room
def wrap(st,wall,floor,top,t,g_,cables=(),lights=()):
    R.FINAL.pop(st,None)
    with contextlib.redirect_stdout(io.StringIO()): orig(st,wall,floor,top,t,g_,cables,lights)
    old={f['key']:f for f in L[st]['floor']}
    for (x,ax,ay),f in zip(R.FINAL[st],floor):
        s=(ay-G.CORNER[1])/(G.AY*G.M); d=(ax-G.CORNER[0])/(G.AX*G.M); old[x].update(u=round((s+d)/2,3),v=round((s-d)/2,3))
    L[st]['cables']=[{'after':list(c['after']),'tail':list(c['tail']) if c.get('tail') else None,'color':c['color'],'width':c.get('width',5),'glow':c.get('glow',0),
        'points':[{'item':q[1],'at':[q[2],q[3]],'shift':list(q[4:]) or [0,0]} if q[0]=='@' else {'floor':list(q)} for q in c['points']]} for c in cables]
    L[st]['wall']=[dict(zip(('id','side','along','height','scale'),w)) for w in wall]; L[st]['lift']={k[1]:v for k,v in R.LIFT.items() if k[0]==st}
    L[st]['lights']=[dict(zip(('at','color','radius','power'),l)) for l in lights]
R.room=wrap; [R.A[k]() for k in ('coder','neon','gold')]; json.dump(L,open(out/'layouts.json','w'),ensure_ascii=False,indent=1)
o=Path('art/collection_hand'); W={}
for f in sorted(Path(S+'art2').glob('*.png')):
    im=Image.open(f); e=C.BY_SLUG.get(f.stem)
    if e and e.cat=='box':
        im=G.rectify(im) or im
        if f.stem.startswith('rig_'): im=G.fill_holes(im)
    im.save(o/(f.stem+'.webp'),quality=92); w=f.with_suffix('.w')
    if w.exists(): W[f.stem]=int(w.read_text())
json.dump(W,open(o/'widths.json','w'),indent=1)
0 and None; p=Path('art/PROMPTS.md'); t=p.read_text()
b=Image.open(S+'hand_coder.png'); b.save(S+'koder_5.jpg',quality=94); b.crop((330,690,730,1000)).resize((1600,1240),Image.LANCZOS).save(S+'koder_5_blizko.jpg',quality=93)
