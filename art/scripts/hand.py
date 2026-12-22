"""hand.py slug... : перерисовать готовые вещи в рисованной манере, форма и размер прежние. Результат в art2/, старое не трогаем"""
import sys,os,asyncio; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import gen; from pathlib import Path; from PIL import Image; from roombot import items as T, imaging, catalog as C
from roombot.storage import Store
D2=Path('/tmp/claude-0/s/409149731919/scratchpad/art2'); D2.mkdir(exist_ok=True)
LOOK="""hand-painted 2D game illustration, like a detailed cozy indie game background: visible brush texture, thin dark brown ink outlines of uneven thickness,
muted dusty slightly desaturated colors, soft painted shadows inside the object. NOT a 3D render, NOT glossy, NOT plastic, no perfect clean surfaces."""
WEAR={'coder':"The object is old, cheap and really used: scratches, chipped corners, stains, dust, faded paint, small dents, slightly uneven edges, wrinkled fabric, a bit of tape or a patch where it makes sense.",
 'neon':"The object is used every day: light scratches, fingerprints, dust, small stickers, worn edges, wrinkled fabric, uneven soft neon glow.",
 'gold':"The object is luxurious but lived-in: aged gold with patina in the grooves, small scuffs, wrinkled fabric, uneven painted highlights instead of mirror shine."}
CLEAN="It is clean and healthy: no dirt, no stains, no scratches. Soft uneven painted strokes."
EXTRA={'power_strip':"Only light wear, sockets stay empty: no plugs.",'strip_neon':"Only light wear, sockets stay empty: no plugs.",'bed_rare':"The bed is used: the dark blanket is wrinkled with deep folds and unevenly pulled, pillows dented. Neon edge light stays bright.",
 'bed_legendary':"The bed is used: the black silk blanket is wrinkled with deep folds and unevenly pulled, golden pillows dented.",
 'desk_rare':"Screens are switched on and bright with violet code lines, PC fans glow. Neon edge light stays bright.", 'desk_legendary':"Screens are switched on and bright with colorful charts, the PC glows warm gold.",
 'miner_rare':"The fans glow bright violet and cyan.", 'miner_legendary':"The golden frame is bright and readable, fans glow warm orange.",
 'neon_cat':"The neon tubes stay very bright pink.", 'neon_chart':"The neon tubes stay very bright cyan and violet.", 'hex_panels':"The panels stay very bright glowing violet.",
 'hustle_poster':"The lettering is bright cream white with strong contrast on dark paper, clearly readable.", 'code_poster':"The lettering is bright cream white with strong contrast on dark paper, clearly readable.",'bed_common':"The bed is unmade: a crumpled grey-beige wool blanket thrown over it unevenly with deep folds, one corner hanging down over the side, white wrinkled sheet visible, dented pillows. Only light wear on the wood, no stains.",
 'chair_common':"A patch of brown tape on the seat.", 'desk_common':"Only a few coffee rings and scratches. The monitor is switched on: the screen is the brightest spot, very bright white-cyan with thin code lines and a soft light on the keyboard. The PC tower fans glow bright rainbow colors.",
 'whiteboard':"The board surface stays bright clean white, marker drawings stay saturated and colorful.",
 'rig_blue':"Only light wear. The fans glow bright cyan, graphics cards are clearly readable with light edges.", 'rig_red':"Only light wear. The fans glow bright violet and orange, graphics cards are clearly readable with light edges."}
P="""The attached image is one game object on a flat {key} chroma-key background. Repaint it in a new art style: {look}
{wear}
Neutral white balance, no yellow filter. Keep the SAME object, the same type of details, the same colors in general, and EXACTLY the same position, size, isometric angle and outline. {txt}
The background stays a perfectly flat solid {key} color, no shadow, no floor, no paper texture on it, no {word} tint on the object."""
async def item(p,slug,st):
    m=p.plan()[slug]; src=p.load_item(m['id']); key=m['key']; e=C.BY_SLUG[slug]
    txt=f'The lettering stays exactly "{e.text}".' if e.text else 'No text.'
    base=imaging.to_png(T.on_key(src.image,key)); last=''
    for a in range(3):
        raw=await p._call(base,P.format(key=T.COLORS[key][2],word=key,look=LOOK,wear=(CLEAN if any(q in slug for q in ('cat_','plant','pizza','noodle','mug','champagne','whiteboard','rig_')) else WEAR[st])+' '+EXTRA.get(slug,''),txt=txt)+f'\nVariation token: {a}{slug}'+os.getenv('SEED',''),int(os.getenv('SEED','1000'))+a,gen.charge,'draft')
        try:
            cut=T.cut_out(imaging.fit_to_canvas(imaging.load_rgb(raw)),key)
            r=(cut.width/cut.height)/(src.image.width/src.image.height)
            if not .88<r<1.14: raise T.ItemRejected(f'форма {r:.2f}')
            k=T.key_scale(src.image); cut.info={}; w=round(cut.width*src.width/(src.image.width*k)); cut.save(D2/f'{slug}.png'); (D2/f'{slug}.w').write_text(str(w)); print('OK',slug,src.width,'->',w,flush=True); return
        except (T.ItemRejected,ValueError) as x: last=str(x)
    print('FAIL',slug,last,flush=True)
RP="""Repaint this empty isometric game room in a new art style: {look}
Walls: {w}. Keep EXACTLY the same geometry: camera, room outline, corners, baseboards, window and radiator position, dark blue background. The floor stays completely empty. No text."""
ROOM={'coder':'light warm grey-beige plaster, mostly clean and evenly lit, with only a few thin cracks and two or three small peeling patches, no water stains, no dark grime. Floor: warm brown worn walnut planks with light scratches',
 'neon':'dark purple-blue concrete with scuffs and stains, one hand-drawn looking pink neon line as it is now, floor: scratched dark violet planks with uneven soft reflections',
 'gold':'black marble with uneven hand-painted golden veins, golden light strips as they are now, floor: worn black marble tiles with soft matte reflections'}
async def room(p,st):
    s=C.SETS[st]; src=p.base if s['room'] is None else Image.open(p.store.path(p.store.best_for_style(s['room']))).convert('RGB')
    raw=await p._call(imaging.to_png(src),RP.format(look=LOOK,w=ROOM[st]),77,gen.charge,'draft'); g=imaging.fit_to_canvas(imaging.load_rgb(raw)).convert('RGB')
    v=imaging.validate(p.base,p.mask,g,max_outside=1,min_corr=.2,window=p.zones.window_box); print('room',st,v.short(),v.ok,flush=True); g.save(D2/f'room_{st}_raw.png')
async def main(st,names):
    p=gen.make(); sem=asyncio.Semaphore(5)
    async def one(x):
        async with sem:
            try: await (room(p,st) if x=='room' else item(p,x,st))
            except Exception as e: print('ERR',x,e,flush=True)
    await asyncio.gather(*map(one,names)); print('paid',gen.paid)
if __name__=='__main__': asyncio.run(main(sys.argv[1],sys.argv[2:]))
