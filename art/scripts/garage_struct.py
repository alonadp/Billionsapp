import sys; sys.path.insert(0,'/tmp/claude-0/s/409149731919/scratchpad')
from gitems import *
B="""Image 1 is an approved empty garage of a game. Image 2 is a reference garage. Add to image 1 ONLY the building structure from image 2, at the same places as in image 2:
- four short brown wooden ceiling beams with diagonal braces sticking out from the top of the left ochre wall into the room;
- one long rusty red-brown steel I-beam running along the upper part of the right grey wall, parallel to its top edge, and one vertical rusty steel column on the right wall just right of the roller gate, from the floor to the top;
- a bundle of three thin black conduit cables with clamps running along the upper part of the left wall below the beams and going down vertically near the left end of this wall.
Everything else in image 1 stays EXACTLY as it is: the geometry, room outline, walls, window, roller gate, floor, colors, camera, flat dark blue background. The floor stays completely EMPTY. No lamps, no fan, no furniture, no car, no tools, no platforms, no labels, no text, no front walls. Same hand-painted style with thin dark ink outlines as image 1."""
C="""The attached image is one game object on a flat green background. Redesign it into a different car: a legendary low wide wedge-shaped supercar of an invented brand, bright orange-yellow paint, sharp angular body, black side air intakes, big black wheels with golden rims, thin glowing white headlights, small rear wing, no roof rack, no luggage, no logo, no badge, no text.
Keep EXACTLY the same isometric camera angle, facing direction, position and length on the canvas, all wheels stand on the same ground lines. The car is much lower than the original.
Style: {look} The paint is bright and catches the light. The background stays a perfectly flat solid pure green (#00FF00) color, no floor, no shadow."""
g=Image.open(S/'garage_empty.png').convert('RGB').crop((0,420,1080,1500)).resize((1024,1024),Image.LANCZOS)
r=REF.crop((0,144,864,1008)).resize((1024,1024),Image.LANCZOS)
async def one(c,n,p,im,s):
    try: (await call(c,p,im,s)).save(D/n)
    except Exception as e: print('FAIL',n,e)
async def m():
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(one(c,'struct_1.png',B,[g,r],31),one(c,'struct_2.png',B,[g,r],32),one(c,'car_sport_raw.png',C.format(look=hand.LOOK),[Image.open(D/'car_old_raw.png')],33))
    import gitems; print('paid',gitems.paid)
asyncio.run(m())
