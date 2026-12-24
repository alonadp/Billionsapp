"""Вид сзади: болванка, повёрнутая на 180 градусов, плюс готовая картинка вещи спереди."""
import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import sgen; from sgen import *
O=S/'bk'; R='/home/user/Billionsapp/art/rooms/layers/'
P="""Image 1 is a grey 3D blockout of ONE piece of furniture seen FROM BEHIND, on a flat green background. Image 2 shows the same piece of furniture from the front. Draw this same furniture from image 2 turned around by 180 degrees, seen from behind, exactly in the position of the blockout of image 1: {t}.
Same materials, colors, wear and painting manner as in image 2: thin dark ink outlines, visible brush texture. Clear readable details, not dark.
Keep the blockout geometry: the same position, size, outline, isometric angle, parallel edges and the points where the bottom touches the ground. The blockout is rough: take the real shapes, rounded edges and details from image 2. Do NOT copy the front view.
EXACTLY ONE object. Everything around it and in its gaps is a perfectly flat solid pure green (#00FF00) background: no floor, no wall, no shadow, no other objects, no text, no green tint on the object."""
def soft(U,V,Z,arm,aw,seat,bk): return [(0,0,0,U-bk,V,seat),(0,0,0,U-bk,aw,arm),(0,V-aw,0,U-bk,aw,arm),(U-bk,0,0,bk,V,Z)]
def bed(U,V,Z): return [(0,0,0,.12,V,.75),(.12,.05,.15,U-.24,V-.1,.55),(U-.12,0,0,.12,V,Z)]
def desk(U,V,mon,tz): return [(0,0,0,.09,.09,1.1),(0,V-.09,0,.09,.09,1.1),(U-.09,0,0,.09,.09,1.1),(U-.09,V-.09,0,.09,.09,1.1),(0,0,1.1,U,V,.07)]+mon+[(U-.62,V-.42,1.17,.55,.34,tz)]
chair=lambda Z:[(.1,.45,.05,.95,.12,.08),(.5,.05,.05,.12,.95,.08),(.5,.45,.1,.12,.12,.5),(.1,.1,.6,.9,.9,.16),(.12,.86,.66,.84,.14,Z-.66)]
box=lambda U,V,Z:[(0,0,0,U,V,Z)]
BK={'sofa_common':soft(1.38,2.91,1.2,.85,.32,.62,.4),'sofa_neon2':soft(1.4,3.15,1.2,.98,.32,.62,.4),'sofa_legendary':soft(1.33,2.79,1.2,1.0,.32,.62,.36),
'armchair_common':soft(1.31,1.39,1.2,.85,.28,.6,.4),'armchair_rare':soft(1.32,1.36,1.25,.95,.27,.6,.36),'armchair_legendary':soft(1.25,1.31,1.3,.9,.26,.6,.34),
'bed_common':bed(3.1,1.72,1.45),'bed_rare':bed(3.04,1.65,1.4),'bed_legendary':bed(2.99,1.65,1.45),
'desk_common':desk(1.24,2.49,[(.42,.72,1.17,.66,.72,.62)],.62),'desk_rare':desk(1.22,2.41,[(.98,.2,1.3,.07,1.5,.52)],.64),'desk_legendary':desk(1.2,2.38,[(.98,.2,1.3,.07,1.5,.52)],.64),
'desk_garage':[(0,0,0,.62,1.1,1.05),(2.27,0,0,.08,1.1,1.05),(.62,1.0,.3,1.65,.06,.75),(0,0,1.05,2.35,1.16,.08),(.2,.32,1.13,.55,.05,.42),(1.05,.42,1.13,.66,.62,.62)],
'chair_common':chair(1.75),'chair_rare':chair(1.8),'chair_legendary':chair(1.75),
'shelf_common':box(2.2,.75,1.6),'stand_rare':box(.76,.86,.84),'stand_legendary':box(.78,.83,.8),'speaker_rare':box(.64,.5,1.81),'speaker_legendary':box(.65,.51,1.77),
'tv_common':[(0,0,0,.82,2.01,.66),(.08,.55,.66,.66,1.0,.68)],'tv_rare':[(0,0,0,.62,2.65,.5),(.24,.6,.5,.2,1.4,.06),(.3,.15,.56,.09,2.35,1.25)],'tv_legendary':[(0,0,0,.62,2.68,.5),(.24,.6,.5,.2,1.4,.06),(.3,.15,.56,.09,2.35,1.25)],
'kitchen_common':box(.97,3.1,1.24),'kitchen_rare':box(.96,3.11,1.24),'kitchen_legendary':box(.97,3.08,1.24),'fridge_common':box(.89,1.05,2.3),'fridge_rare':box(.94,1.01,2.44),'fridge_legendary':box(1,1,2.25),
'wardrobe_common':box(.92,1.82,2.4),'wardrobe_legendary':box(.91,1.89,2.68),'washer_common':box(.88,.92,1.1),'arcade_rare':[(0,0,0,.62,1.04,1.4),(.55,0,0,.65,1.04,2.6)]}
U_='the tall flat back side is the big face at the lower right, nearest to the viewer'; D_='the tall flat back side is the big face at the lower left, nearest to the viewer'
sf=U_+', upholstered and slightly padded with soft rounded top edge and rounded corners, wrinkles and seams; it hides the seat; behind its top edge only the upper parts of the cushions and of the rounded armrests are visible; short legs'
bd='the headboard is nearest to the viewer at the lower right and we see its plain wooden BACK side; behind it over its top edge the pillows and then the blanket stretching away to the upper left, the low footboard is far at the upper left'
dk='a desk seen from behind: we see the BACK side of the monitor'
V={'sofa_common':sf+'; the brown plaid blanket hangs over one end','sofa_neon2':sf+'; quilted fabric, a thin glowing cyan and pink light strip along the bottom edge','sofa_legendary':sf+'; chesterfield: deep button tufting with golden buttons all over the leather back, rolled armrests, golden carved legs',
'armchair_common':sf,'armchair_rare':sf+'; thin glowing cyan strip along the bottom edge','armchair_legendary':sf+'; deep button tufting with golden buttons all over the leather back, golden legs',
'bed_common':bd,'bed_rare':bd+'; the headboard back is dark with one thin glowing cyan light strip around its edge','bed_legendary':bd+'; the headboard back is black with a golden frame',
'desk_common':dk+' (a big old grey CRT computer monitor with ventilation slots and a cable, NO visible screen) in the middle and the plain back panel of the PC tower with ports and a fan at the left; keyboard and mouse behind them','desk_rare':dk+'s (two thin black monitors with stands, NO visible screens) and the back panel of the black PC tower with ports and one violet fan at the left; thin glowing violet strip along the desk edge','desk_legendary':dk+'s (three thin black and gold monitors with golden stands, NO visible screens) and the back panel of the black and gold PC tower with ports and a fan at the left; black marble top, golden legs',
'desk_garage':'an office desk seen from behind: a wooden modesty panel closes the lower part, on top the BACK side of a big old beige CRT monitor with ventilation slots (NO visible screen) and the back of an open laptop lid (no screen visible), a drink cup',
'chair_common':'an office chair seen from behind: the plain back shell of the backrest is nearest to the viewer at the lower left and hides the seat, below it a round center column and a round star base with five wheels','chair_rare':'a gamer chair seen from behind: the dark violet back shell of the tall backrest with thin glowing violet lines is nearest to the viewer at the lower left and hides the seat, below it a round center column and a star base with five wheels','chair_legendary':'a throne office chair seen from behind: the plain black leather back of the backrest in a golden carved frame is nearest to the viewer at the lower left and hides the seat, golden carved armrests, below it a golden round center column and a golden star base with five wheels',
'shelf_common':D_+': plain old wooden planks nailed across the crates, no openings, no boxes visible','stand_rare':'a plain black metal cabinet box seen from behind: both visible sides are plain scratched metal without doors and without lights, a small ventilation grille','stand_legendary':'a steel safe seen from behind: both visible sides are plain dark blue steel with rivets, no door, no wheel; three gold bars lie on top',
'speaker_rare':D_+': a plain black wooden cabinet back with a small round port and a metal plate with two cable sockets, no speaker cones, no glow','speaker_legendary':D_+': a plain golden cabinet back with a small round port and a metal plate with two cable sockets, no speaker cones',
'tv_common':'seen from behind: the plain back of the low wooden cabinet is at the lower right, on it the BACK of the old CRT television: grey plastic bulging back cover with ventilation slots and a cable, NO visible screen; antenna on top','tv_rare':'seen from behind: the plain back of the low black cabinet is at the lower right, above it the plain matte black BACK panel of the very big thin flat television with ventilation slots and a small socket plate, NO visible screen, soft violet glow along its edge','tv_legendary':'a television seen from BEHIND: the plain back of the low black marble cabinet is at the lower right, above it the rear cover of a very big thin flat television: light grey matte metal rear cover with a raised plastic box in the middle, rows of ventilation slots, four screws, a small socket plate and one hanging black cable, thin golden edge. It is NOT a screen',
'kitchen_common':U_+': plain wooden planks without doors and handles; the worktop with the stove at the lower left end and the metal sink with a tap at the upper right end','kitchen_rare':U_+': one plain dark violet panel without doors and lights; the worktop with a coffee machine at the lower left end, the induction hob in the middle and the black sink at the upper right end','kitchen_legendary':U_+': plain dark wooden panels without handles; the black marble worktop with the golden coffee machine at the lower left end, the golden sink in the middle and the golden stove at the upper right end',
'fridge_common':'the plain back of the old cream fridge: at the lower right face a black metal condenser grille with thin tubes and a compressor at the bottom, no doors, no handles, no stickers; the cereal box stands on top','fridge_rare':'the plain back of the black fridge: at the lower left face a dark metal condenser grille with thin tubes, no glass, no doors, no cans','fridge_legendary':'the plain back of the black marble fridge with golden edges: at the lower right face a black metal grille, no doors, no handles; the golden bowl with fruit stands on top',
'wardrobe_common':U_+': plain old plywood back panel with small nails, no doors; the cardboard box and the suitcase lie on top','wardrobe_legendary':U_+': plain black back panel with a thin golden frame, no doors, no handles','washer_common':U_+': plain white metal back panel with screws, a grey water hose and a cable, no round door; the detergent box and the folded towel lie on top','arcade_rare':U_+': plain black back panel with a ventilation grille and a cable, no screen, no buttons; the side at the lower left has violet and cyan stripes'}
def front(n):
    a=Image.open(R+n+'.webp').convert('RGBA'); k=1024*.78/max(a.size); a=a.resize((round(a.width*k),round(a.height*k)),Image.LANCZOS); g_=Image.new('RGB',(1024,1024),(0,255,0)); g_.paste(a,((1024-a.width)//2,(1024-a.height)//2),a); return g_
def bback(k):
    if k.startswith('chair'): return chairb(k),0
    sgen.B['_b']=BK[k]; return sgen.blockout('_b')
def chairb(k):          # спинка закруглённая, сиденье круглое, крестовина на пяти колёсах
    im=Image.new('RGB',(1024,1024),(0,255,0)); d=ImageDraw.Draw(im); s=330; L=(70,70,70)
    p=lambda u,v,z:(500+(u-v)*g.AX*s,640+(u+v)*g.AY*s-z*g.AZ*s); pol=lambda q,c:d.polygon(q,fill=(c,)*3,outline=L,width=4); T=[2*math.pi*i/48 for i in range(48)]
    for i in range(5):
        t=2*math.pi*i/5+.5; x,y=.6*math.cos(t),.6*math.sin(t); d.line([p(0,0,.12),p(x,y,.08)],fill=(110,)*3,width=30); q=p(x,y,0); d.ellipse((q[0]-20,q[1]-24,q[0]+20,q[1]+24),fill=(70,)*3)
    d.line([p(0,0,.1),p(0,0,.75)],fill=(120,)*3,width=34)
    for z,c in ((.68,130),(.84,208)): pol([p(.58*math.copysign(abs(math.cos(t))**.7,math.cos(t)),.58*math.copysign(abs(math.sin(t))**.7,math.sin(t)),z) for t in T],c)
    top=1.95 if k!='chair_common' else 2.3; w=.5; f=lambda t:(w*math.copysign(abs(math.cos(t))**.55,math.cos(t)),(top+.78)/2+(top-.78)/2*math.copysign(abs(math.sin(t))**.55,math.sin(t)))
    for v,c in ((.42,200),(.46,190),(.5,180),(.54,165),(.58,130)): pol([p(f(t)[0],v,f(t)[1]) for t in T],c)
    return im
async def main(names,seed):
    sem=asyncio.Semaphore(8)
    async def one(c,n):
        t_=V[n]
        async with sem:
            try: (await call(c,P.format(t=t_),[bback(n)[0],front(n)],seed)).save(O/f'{n}_raw.png')
            except Exception as e: print('FAIL',n,type(e).__name__,str(e)[:150])
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(*(one(c,n) for n in names))
def sheet(names,cols=6,q=330):
    w=Image.new('RGB',(cols*q,-(-len(names)//cols)*3*q))
    for i,n in enumerate(names):
        for j,m in enumerate((front(n),bback(n)[0],Image.open(O/f'{n}_raw.png') if (O/f'{n}_raw.png').exists() else None)):
            if m: w.paste(m.convert('RGB').resize((q,q)),(i%cols*q,(i//cols*3+j)*q))
    w.save(S/'z.png')
if __name__=='__main__': names=sys.argv[2:]; asyncio.run(main(names,int(sys.argv[1]))); sheet(names,min(6,len(names)))
