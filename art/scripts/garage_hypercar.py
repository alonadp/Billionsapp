from gvar import *; import sgen
sgen.B['hyper']=[(0,.05,.16,1.95,4.5,.36),(.1,1.0,.52,1.75,3.3,.14),(.32,1.35,.66,1.3,1.9,.34),(.02,.05,.72,1.9,.32,.07)]
T="""Image 1 is a rough grey 3D blockout of ONE car on a flat green background: only its direction, length, width and height matter. Image 2 is a style reference of the garage where it will stand. Turn the blockout into a finished game asset: a futuristic hypercar of an invented brand. The nose of the car points to the LOWER LEFT, the tail with a huge rear wing is at the upper right, we see its left headlight side, the front, the roof and the long side facing the lower right.
Design: extremely low teardrop body, glossy pearl white with black carbon lower parts, one-piece bubble glass cockpit in the middle, big open air tunnels in the sides, covered rear wheels, a thin full-width glowing cyan light bar on the nose, glowing cyan rims on the front wheels. It looks like a concept car from the future, not like an ordinary supercar.
Painting manner exactly like the objects in image 2: {l} Clear readable details, bright.
EXACTLY ONE complete car standing on the ground. Everything around it is a perfectly flat solid pure green (#00FF00) background: no floor, no shadow, no other objects, no text, no logo, no green tint on the car."""
async def m():
    b=sgen.blockout('hyper')[0]
    async def one(c,i,s): (await call(c,T.format(l=hand.LOOK),[b,STYLE],s)).save(O/f'hyper{i}_raw.png')
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(one(c,1,81),one(c,2,82))
    w=Image.new('RGB',(2100,700)); [w.paste(q.convert('RGB').resize((700,700)),(i*700,0)) for i,q in enumerate((b,Image.open(O/'hyper1_raw.png'),Image.open(O/'hyper2_raw.png')))]; w.save(S/'z.png')
asyncio.run(m())
