import sys; sys.path.insert(0,'/tmp/claude-0/s/409149731919/scratchpad')
from gitems import *; import numpy as np; from garage import P,N,H; from PIL import ImageDraw,ImageFilter
t=.18; b=-.42
base=Image.open(S/'garage_empty.png').convert('RGB'); st=Image.open(D/'struct_1.png').resize((1080,1080),Image.LANCZOS); m=Image.new('L',(1080,1920),0)
ImageDraw.Draw(m).polygon([P(-t,-t,H),P(N+t,-t,H),P(N+t,-t,b),P(N+t,N+t,b),P(-t,N+t,b),P(-t,N+t,H)],fill=255)
base.paste(st,(0,420),m.crop((0,420,1080,1500)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))); base.save(D/'base.png')
Q="""Image 1 is an approved empty garage of a game. Image 2 is a reference garage. Add to image 1 ONLY the low broken grey concrete front walls from image 2, at the same places as in image 2: a knee-high ruined wall along the front-left floor edge starting at the far left corner and ending with jagged broken steps before the middle of this edge, a separate short low piece of the same wall close to the front corner on the front-left edge, and one short broken low wall piece at the far right corner on the front-right edge.
Everything else in image 1 stays EXACTLY as it is: geometry, outline, walls, beams, cables, window, gate, floor, colors, camera, flat dark blue background. The floor stays completely EMPTY. No objects, no labels, no text. Same hand-painted style with thin dark ink outlines."""
async def m_():
    async with httpx.AsyncClient(timeout=80) as c: (await call(c,Q,[base.crop((0,420,1080,1500)).resize((1024,1024),Image.LANCZOS),REF.crop((0,144,864,1008)).resize((1024,1024),Image.LANCZOS)],41)).save(D/'front_raw.png')
if not (D/'front_raw.png').exists(): asyncio.run(m_())
f=Image.open(D/'front_raw.png').resize((1080,1080),Image.LANCZOS); a=base.crop((0,420,1080,1500))
d=np.abs(np.asarray(f,int)-np.asarray(a,int)).sum(2); w=Image.new('RGB',(2160,1080)); w.paste(f,(0,0)); w.paste(Image.fromarray(np.clip(d,0,255).astype(np.uint8)),(1080,0)); w.save(S/'z.png')
