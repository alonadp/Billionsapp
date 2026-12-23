"""Студия: пустые комнаты (стены+пол) и новая мебель. Форма задаётся болванкой, манера берётся с утверждённой комнаты."""
import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import garage as g, hand; from gitems import *; from PIL import ImageDraw; import math
O=S/'st'; P=g.P; N=g.N; H=3.3; t=.18; b=-.42
STYLE=Image.open('/home/user/Billionsapp/art/rooms/coder.jpg').convert('RGB').resize((1024,1024),Image.LANCZOS)
def block(wl=(196,180,160),wr=(180,166,150),fl=(120,78,52)):
    im=Image.new('RGB',(1080,1920),(34,52,74)); d=ImageDraw.Draw(im); q=lambda pts,c:(d.polygon(pts,fill=c),d.line(pts+[pts[0]],fill=(40,34,30),width=3))
    q([P(N+t,-t,b),P(N+t,N+t,b),P(N+t,N+t,0),P(N+t,-t,0)],(70,54,46)); q([P(-t,N+t,b),P(N+t,N+t,b),P(N+t,N+t,0),P(-t,N+t,0)],(88,68,56))
    q([P(-t,-t),P(N+t,-t),P(N+t,N+t),P(-t,N+t)],(104,80,62)); q([P(0,0),P(N,0),P(N,N),P(0,N)],fl)
    q([P(0,0),P(0,N),P(0,N,H),P(0,0,H)],wl); q([P(0,0),P(N,0),P(N,0,H),P(0,0,H)],wr)
    for a,c in (([P(0,0,H),P(0,N,H),P(-t,N+t,H),P(-t,-t,H)],(214,200,178)),([P(0,0,H),P(N,0,H),P(N+t,-t,H),P(-t,-t,H)],(214,200,178)),([P(0,N,0),P(-t,N+t,0),P(-t,N+t,H),P(0,N,H)],(176,160,140)),([P(N,0,0),P(N+t,-t,0),P(N+t,-t,H),P(N,0,H)],(176,160,140))): q(a,c)
    d.polygon([P(0,0),P(0,N),P(0,N,.12),P(0,0,.12)],fill=(96,66,46)); d.polygon([P(0,0),P(N,0),P(N,0,.12),P(0,0,.12)],fill=(84,58,42)); return im
ROOM="""Image 1 is a flat color block-out of a large EMPTY isometric studio apartment. Image 2 is a style reference: only its painting manner matters, not its size and objects. Repaint image 1 as a finished hand-painted 2D game illustration in the manner of image 2: thin dark ink outlines, visible brush texture, muted colors, soft even light.
Keep EXACTLY the geometry of image 1: camera, outline, both walls, wall height, baseboards, floor corners, plain dark blue background.
Walls: {w}. Floor: {f}. The room is LARGE, so the pattern of the walls and the floor is small and fine.
The room is completely EMPTY: no windows, no doors, no furniture, no radiator, no pictures, no lamps, no text. Everything is evenly lit and clearly readable."""
ROOMS={'warm':((None,)*3,'light warm grey-beige plaster, mostly clean, a few thin cracks and small peeling patches','warm brown worn walnut planks running to the lower right, narrow planks'),
'loft':(((150,84,66),(134,76,60),(140,138,132)),'red-brown old brick with small bricks and light mortar, a few bricks chipped','polished grey concrete with fine cracks and soft stains'),
'neon':(((84,62,130),(72,54,116),(52,40,78)),'dark purple-blue concrete with scuffs, one thin glowing pink neon line running along the very top of both walls','scratched dark violet narrow planks with soft reflections'),
'gold':(((38,36,40),(32,30,34),(40,38,42)),'black marble slabs with thin uneven golden veins, thin golden strip along the baseboard','black marble tiles in a small grid with thin golden joints'),
'sage':(((150,168,140),(136,154,128),(206,176,132)),'muted sage green paint, the lower third is covered with cream wooden wainscot panels','light oak herringbone parquet with small pieces'),
'white':(((226,222,212),(210,206,198),(200,196,188)),'clean off-white painted plaster with a slightly uneven brushed surface','small black and white checkerboard ceramic tiles, slightly worn')}
# болванки: (u,v,z,du,dv,dz) в метрах; лицом вправо-вниз (+u), спинкой к левой стене
B={'sofa':[(0,0,0,.95,2.1,.42),(0,0,.42,.28,2.1,.42),(0,0,.42,.95,.22,.22),(0,1.88,.42,.95,.22,.22)],
'tv_old':[(0,0,0,.5,1.4,.5),(.04,.3,.5,.42,.75,.62)],'tv_big':[(0,0,0,.42,1.8,.4),(.14,.35,.4,.2,1.1,.06),(.18,.1,.46,.08,1.6,.92)],
'kitchen':[(0,0,0,.62,2.1,.88),(0,0,.88,.66,2.1,.05)],'fridge':[(0,0,0,.66,.7,1.8)],
'dining':[(.08,.08,0,.08,.08,.7),(.94,.08,0,.08,.08,.7),(.08,.84,0,.08,.08,.7),(.94,.84,0,.08,.08,.7),(0,0,.7,1.1,1.0,.06)],
'coffee':[(0,0,0,.08,.08,.36),(.52,0,0,.08,.08,.36),(0,.92,0,.08,.08,.36),(.52,.92,0,.08,.08,.36),(0,0,.36,.6,1.0,.06)],'cabinets':[(0,0,0,.36,2.1,.7)],
'arm':[(0,0,0,.9,.95,.42),(0,0,.42,.28,.95,.45),(0,0,.42,.9,.18,.2),(0,.77,.42,.9,.18,.2)],'fridge_low':[(0,0,0,.6,.62,.86)],'arcade':[(0,0,0,.8,.72,.95),(0,0,.95,.45,.72,.85)],'aqua':[(0,0,0,.45,1.2,.65),(.02,.03,.65,.41,1.14,.55)],'wardrobe':[(0,0,0,.6,1.3,2.0)]}
I2={'sofa_common':('sofa','an old three-seat fabric sofa, faded grey-blue, the tall part at the upper left is the backrest, seats face the lower right, wrinkled cushions, a crumpled brown plaid blanket on one armrest, a small patch'),
'sofa_rare':('sofa','a dark violet-black modern three-seat gamer sofa with thin glowing violet and cyan light strips along the bottom and armrests, the tall part at the upper left is the backrest, seats face the lower right, wrinkled soft cushions'),
'sofa_legendary':('sofa','a luxurious black leather chesterfield three-seat sofa with golden buttons and golden carved legs, two golden pillows, the tall part at the upper left is the backrest, seats face the lower right'),
'tv_common':('tv_old','a low worn wooden TV cabinet with a big old CRT television on it, its glowing screen faces the lower right and shows a bright pixel art space game without text, antenna on top, an old game console with a gamepad beside it'),
'tv_rare':('tv_big','a low black TV stand with a very big thin flat television on it, its bright screen faces the lower right and shows a vivid violet neon city, thin glowing light strip on the stand, a small game console'),
'tv_legendary':('tv_big','a low black marble TV stand with golden edges and a very big thin flat television in a thin golden frame, its bright screen faces the lower right and shows a sunset over the sea'),
'kitchen_common':('kitchen','an old kitchen counter with wooden doors and drawers facing the lower right: a metal sink with a tap and dirty dishes at the left part, an old gas stove with an oven and a pan at the right part, worn wooden worktop, a towel hanging, mugs'),
'kitchen_rare':('kitchen','a dark violet-black modern kitchen counter with doors facing the lower right: black sink with a tap, glowing violet induction hob with a pan, coffee machine, thin cyan light strip under the worktop'),
'kitchen_legendary':('kitchen','a luxurious kitchen counter, black marble worktop, dark doors with golden handles facing the lower right, golden sink and tap, golden stove with a copper pan, golden coffee machine'),
'fridge_common':('fridge','an old rounded cream white two-door fridge covered with a few small magnets and stickers, doors face the lower right, a cereal box on top, light rust spots'),
'fridge_rare':('fridge','a black modern fridge with a glowing violet light strip along the doors and a glass door with energy drink cans, doors face the lower right'),
'dining_common':('dining','a small worn wooden dining table with an open noodle box, a plate and a mug on it. No chairs'),
'coffee_common':('coffee','a low worn wooden coffee table with a pizza box, a soda can and a gamepad on it'),
'sofa_neon2':('sofa','a modern three-seat gamer sofa, every part including the seats, backrest and armrests is upholstered in dark violet fabric, plump soft quilted cushions, thin glowing cyan and pink light strip along the bottom edge, one small pink cushion, the tall part at the upper left is the backrest, seats face the lower right'),
'fridge_legendary':('fridge','a luxurious two-door black marble fridge with golden edges and golden handles, doors face the lower right, a golden bowl with fruit on top'),
'dining_rare':('dining','a small modern black dining table with a thin glowing violet edge, ramen bowl, energy drink can and a phone on it. No chairs'),
'dining_legendary':('dining','a small black marble dining table with golden legs and golden edge, champagne bucket and two glasses on it. No chairs'),
'coffee_rare':('coffee','a low black glass coffee table with a thin glowing cyan edge, a headset, a gamepad and a soda can on it'),
'coffee_legendary':('coffee','a low black marble coffee table with golden legs and golden edge, a chess set and a small golden statue of a bull on it'),
'cabinets_rare':('cabinets','a row of dark violet-black modern kitchen wall cabinets with doors facing the lower right, thin glowing cyan light strip along the lower edge. It hangs in the air'),
'cabinets_legendary':('cabinets','a row of black marble kitchen wall cabinets with golden edges and golden handles, doors facing the lower right. It hangs in the air'),
'armchair_common':('arm','an old soft mustard yellow fabric armchair with a worn patch, the tall part at the upper left is the backrest, the seat faces the lower right'),
'armchair_rare':('arm','a dark violet soft gamer armchair fully upholstered in violet fabric, thin glowing cyan strip along the bottom, the tall part at the upper left is the backrest, the seat faces the lower right'),
'armchair_legendary':('arm','a black leather chesterfield armchair with golden buttons and golden legs, a golden pillow, the tall part at the upper left is the backrest, the seat faces the lower right'),
'arcade_rare':('arcade','a retro arcade game machine, its bright screen and the control panel with a joystick and buttons face the lower right, black cabinet with violet and cyan stripes, no text'),
'aquarium_rare':('aqua','a glass aquarium full of clear blue glowing water with orange fish, plants and stones, standing on a dark wooden cabinet, the front faces the lower right'),
'wardrobe_common':('wardrobe','an old two-door wooden wardrobe, doors face the lower right, one door slightly open with clothes inside, a cardboard box and a suitcase on top'),
'wardrobe_legendary':('wardrobe','a luxurious two-door black lacquered wardrobe with golden frames and golden handles, doors face the lower right'),
'washer_common':('fridge_low','an old white washing machine, round glass door faces the lower right, laundry inside, a detergent box and a folded towel on top'),
'cabinets_common':('cabinets','a row of old wooden kitchen wall cabinets with doors facing the lower right, one door slightly open with cups inside. It hangs in the air')}
ITEM="""Image 1 is a grey 3D blockout of ONE piece of furniture on a flat green background. Image 2 is a style reference. Turn the blockout into a finished game asset: {t}.
Painting manner exactly like the furniture in image 2: {look} Lightly used, clear readable details, not dark.
Keep the blockout geometry: the same position, size, outline, isometric angle, parallel edges and the points where the bottom touches the ground.
Soft parts are rounded, puffy and natural, not boxy. EXACTLY ONE object. Everything around it and in its gaps is a perfectly flat solid pure green (#00FF00) background: no floor, no wall, no shadow, no other objects, no text, no green tint on the object."""
def blockout(k):
    L=B[k]; pr=lambda u,v,z,s,o:(o[0]+(u-v)*g.AX*s,o[1]+(u+v)*g.AY*s-z*g.AZ*s); A=[pr(u+a*i,v+bb*j,z+c*l,1,(0,0)) for u,v,z,a,bb,c in L for i in(0,1) for j in(0,1) for l in(0,1)]
    x0,x1=min(p[0] for p in A),max(p[0] for p in A); y0,y1=min(p[1] for p in A),max(p[1] for p in A); s=1024*.74/max(x1-x0,y1-y0); o=(512-(x0+x1)/2*s,512-(y0+y1)/2*s)
    im=Image.new('RGB',(1024,1024),(0,255,0)); d=ImageDraw.Draw(im)
    for u,v,z,a,bb,c in L:
        q=lambda i,j,l:pr(u+a*i,v+bb*j,z+c*l,s,o)
        for f,col in (((q(0,1,0),q(1,1,0),q(1,1,1),q(0,1,1)),125),((q(1,0,0),q(1,1,0),q(1,1,1),q(1,0,1)),165),((q(0,0,1),q(1,0,1),q(1,1,1),q(0,1,1)),208)): d.polygon(f,fill=(col,)*3,outline=(60,60,60),width=3)
    return im,(x1-x0)*100      # ширина в комнате: 100 точек на метр
async def main(names,seed):
    sem=asyncio.Semaphore(8)
    async def one(c,n):
        async with sem:
            try:
                if n in ROOMS:
                    col,w,f=ROOMS[n]; bl=block() if col[0] is None else block(*col); im=await call(c,ROOM.format(w=w,f=f),[bl.crop((0,420,1080,1500)).resize((1024,1024),Image.LANCZOS),STYLE],seed)
                else: k,t_=I2[n]; im=await call(c,ITEM.format(t=t_,look=hand.LOOK),[blockout(k)[0],STYLE],seed)
                im.save(O/f'{n}_raw.png')
            except Exception as e: print('FAIL',n,type(e).__name__,e)
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(*(one(c,n) for n in names))
    import gitems; print('paid',sum(1 for _ in names))
if __name__=='__main__':
    names=sys.argv[2:]; asyncio.run(main(names,int(sys.argv[1]))); cols=min(4,len(names)); w=Image.new('RGB',(cols*500,-(-len(names)//cols)*500))
    for i,n in enumerate(names):
        if (O/f'{n}_raw.png').exists(): w.paste(Image.open(O/f'{n}_raw.png').resize((500,500)),(i%cols*500,i//cols*500))
    w.save(S/'z.png')
