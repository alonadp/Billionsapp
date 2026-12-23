import sys,io,os,base64,asyncio,time; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import gen,httpx; from pathlib import Path; from PIL import Image; from roombot import items as T, imaging; import hand
S=Path('/tmp/claude-0/s/409149731919/scratchpad'); D=S/'gar'; REF=Image.open('/root/.claude/uploads/0939d640-62cf-5356-b062-357a744d40be/f880657c-image.jpg').convert('RGB')
FL='standing on the floor'; LW='mounted on the LEFT wall (its horizontal edges rise to the right)'; RW='mounted on the RIGHT wall (its horizontal edges descend to the right)'
# id: (вырезка, описание, как стоит)
I={
'car_old':((368,438,572,592),'the small old blue compact car with a roof rack loaded with cardboard boxes, round headlights switched on, chrome bumper, a bit of rust and dust, blank plate without text',FL),
'workbench':((190,450,352,600),'the wooden workbench with a lower shelf with bins, on top an open dark blue metal toolbox and scattered hand tools, a small jar',FL),
'tires':((310,440,404,535),'the stack of three old car tires with silver rims and one more tire leaning against the stack on the right',FL),
'boxes':((374,396,458,494),'the pile of three closed cardboard boxes, one on top of two',FL),
'bike':((606,503,702,612),'the blue bicycle, whole, both wheels complete',FL),
'desk_garage':((655,560,818,706),'the wooden office desk with drawers, a beige old CRT monitor with a glowing green-teal screen, a keyboard, an open laptop with a glowing blue screen, a paper cup with a straw, a black PC tower standing under the right end. Without the chair, without the paper bag',FL),
'chair_garage':((676,612,738,706),'the dark grey office chair on five casters',FL),
'box_parts':((668,702,738,772),'the open cardboard box with flaps folded out, full of metal spare parts',FL),
'gas_tank':((724,684,762,744),'the small blue-grey gas cylinder with a red band and a valve on top, no text',FL),
'can_red':((530,805,574,862),'the red metal jerrycan',FL),
'oil_bottle':((508,822,546,872),'the grey-blue plastic engine oil bottle with an orange cap and an orange label without text',FL),
'can_green':((82,602,124,664),'the old olive green metal jerrycan',FL),
'battery':((176,546,238,608),'the black car battery charger box with a handle on top and an orange front panel, no cables',FL),
'bay':((490,556,642,662),'the low square metal floor platform with yellow-black hazard stripes along its edges, steel plate with bolts, two cable connector blocks on each of the two front edges and a glowing cyan square frame inlaid flush in the middle. EMPTY: no label, no text, no hologram, no light beams above it, no cables',FL),
'power_panel':((98,484,162,576),'the big grey metal electrical breaker panel with a meter window and six switches, no cables, no text',LW),
'switch_box':((70,530,104,584),'the small grey metal switch box with one lever, no cables',LW),
'meter':((156,472,204,546),'the light grey smart power meter with a glowing cyan-blue screen, no cables, no text',LW),
'pegboard':((204,424,296,500),'the grey perforated pegboard with hanging hand tools: wrenches, pliers with red handles, screwdrivers, a hammer. Whole rectangular board, nothing in front of it',LW),
'wall_shelf':((204,366,304,428),'one long wooden wall shelf with brackets, on it: blue and green canisters, spray bottles, red bottle, a small cardboard box, jars',LW),
'wall_clock':((632,392,666,434),'the round white wall clock with a black rim, clock hands, simple tick marks, no digits',RW),
'extinguisher':((624,472,648,514),'the red fire extinguisher with a black hose and a wall bracket',RW),
'plan_board':((646,438,746,568),'the whiteboard in a thin metal frame with the headline "BUILDING THE SETUP", hand-drawn marker schemes of boxes and arrows and one yellow sticky note, a small tray with markers',RW),
'notes':((746,512,798,614),'three small pinned paper sheets with scribbles and two yellow sticky notes, close to each other, all held together by tape so they make one group on a grey cork board',RW),
'vent_fan':((502,252,548,310),'the square grey metal wall ventilation fan with dark blades behind a grille, no light beams',RW),
'tube_lamp':((668,414,728,460),'the long fluorescent tube lamp in a grey metal housing with a bright warm white glowing tube, hanging on two short rods',RW),
'pendant':((350,362,386,428),'the round dark metal pendant workshop lamp on a black cord, warm light bulb, the cord goes straight up, no light beam','hanging from the ceiling'),
}
P="""Image 1 is a crop of a game illustration. Draw ONE object from it as a separate game asset: {t}.
The same object as in image 1: the same design, colors, details, the same isometric camera angle and the same direction it faces, {how}. Draw it whole, complete also where something covers it in the crop.
Style: {look} Slightly worn and used, clear readable details, not dark.
Centered, filling about two thirds of the canvas, empty margins on every side. Everything around it and in its gaps is a perfectly flat solid {key} background: no floor, no wall, no shadow, no other objects, no labels, no icons, no {word} tint on the object. No text except what is named above."""
uri=lambda im:(lambda b:(im.save(b,'PNG'),'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode())[1])(io.BytesIO())
paid=0
async def call(c,prompt,imgs,seed):
    global paid; paid+=1
    r=await c.post(f'https://fal.run/{gen.s.fal_model}',json={'prompt':prompt,'image_urls':[uri(i) for i in imgs],'image_size':{'width':1024,'height':1024},'output_format':'png','sync_mode':True,'seed':seed},headers={'Authorization':'Key proxy-injected'})
    if r.status_code!=200: raise RuntimeError(f'{r.status_code} {r.text[:150]}')
    u=r.json()['images'][0]['url']; raw=base64.b64decode(u.split(',',1)[1]) if u.startswith('data:') else (await c.get(u)).content
    return Image.open(io.BytesIO(raw)).convert('RGB')
def square(box,pad=.12):
    x0,y0,x1,y1=box; s=max(x1-x0,y1-y0)*(1+pad); cx,cy=(x0+x1)/2,(y0+y1)/2
    return REF.crop(tuple(round(v) for v in (cx-s/2,cy-s/2,cx+s/2,cy+s/2))).resize((1024,1024),Image.LANCZOS)
def keyed(im,key):
    w=Image.new('RGB',(1080,1920),T.COLORS[key][0]); w.paste(im.resize((1080,1080),Image.LANCZOS),(0,420)); return T.cut_out(w,key)
async def item(c,sem,slug,seed0,tries=2):
    box,t,how=I[slug]; key='magenta' if slug in('can_green','bike','desk_garage','wall_shelf') else 'green'; last=''
    for a in range(tries):
        async with sem:
            try:
                im=await call(c,P.format(t=t,how=how,look=hand.LOOK,key=T.COLORS[key][2],word=key),[square(box)],seed0+a); im.save(D/f'{slug}_raw.png'); keyed(im,key).save(D/f'{slug}.png'); print('OK',slug,flush=True); return
            except Exception as e: last=f'{type(e).__name__} {e}'
    print('FAIL',slug,last,flush=True)
def sheet(names,out='z.png',cols=7,cell=300):
    names=[n for n in names if (D/f'{n}.png').exists()]; w=Image.new('RGB',(cols*cell,-(-len(names)//cols)*cell),(120,116,108))
    for i,n in enumerate(names): g=Image.open(D/f'{n}.png'); g.thumbnail((cell-16,cell-16)); w.paste(g,(i%cols*cell+8,i//cols*cell+8),g)
    w.save(S/out); print(names)
async def main(names,seed):
    sem=asyncio.Semaphore(8)
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(*(item(c,sem,n,seed) for n in names))
    print('paid',paid)
if __name__=='__main__':
    seed=int(sys.argv[1]); names=sys.argv[2:] or list(I); asyncio.run(main(names,seed)); sheet(names)
