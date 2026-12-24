"""Варианты вещей гаража: форма и угол от утверждённой вещи, манера от готового гаража."""
import sys; sys.path[:0]=['/tmp/claude-0/s/409149731919/scratchpad','/home/user/Billionsapp']
import hand; from gitems import *
O=S/'gv'; R='/home/user/Billionsapp/art/rooms/'
STYLE=Image.open(R+'garage.jpg').convert('RGB').resize((1024,1024),Image.LANCZOS)
V={'workbench_rare':('workbench','a modern dark workbench for a hacker garage: matte black metal frame with a thin glowing cyan light strip under the worktop edge, on the worktop a small 3D printer with a glowing violet part, a soldering station and a small open graphics card, a violet toolbox and a dark crate on the lower shelf','the same table size, four legs, lower shelf and direction'),
'bike_legendary':('bike','a powerful black sport motorcycle with golden wheels, golden fork and golden exhaust pipe, standing on its side stand, both wheels on the ground, slightly dusty','the same direction and diagonal line of both wheels; the motorcycle is thicker and heavier than the bicycle'),
'car_hyper':('car_sport','a futuristic hypercar of an invented brand without any logo: very low and wide pearl white and black body, thin glowing cyan light lines, big rear wing, large black wheels with cyan rims, cockpit with dark glass, slightly dusty','the same direction, camera angle, length and wheel positions')}
P="""Image 1 shows ONE game asset on a flat green background. Image 2 is a style reference of the garage where it will stand. Draw a NEW asset to replace the one in image 1: {t}.
Keep from image 1: {k}, the isometric camera, the position and the overall size in the frame, and the points where it touches the ground.
Painting manner exactly like the objects in image 2: {l} Clear readable details, not too dark.
EXACTLY ONE object, complete, not cropped. Everything around it and in its gaps is a perfectly flat solid pure green (#00FF00) background: no floor, no wall, no shadow, no other objects, no text, no logo, no green tint on the object."""
def src(n):
    a=Image.open(R+f'layers/{n}.webp').convert('RGBA'); k=1024*.78/max(a.size); a=a.resize((round(a.width*k),round(a.height*k)),Image.LANCZOS); g=Image.new('RGB',(1024,1024),(0,255,0)); g.paste(a,((1024-a.width)//2,(1024-a.height)//2),a); return g
async def main(names,seed):
    async def one(c,n):
        b,t_,k=V[n]
        try: (await call(c,P.format(t=t_,k=k,l=hand.LOOK),[src(b),STYLE],seed)).save(O/f'{n}_raw.png'); print('ok',n)
        except Exception as e: print('FAIL',n,type(e).__name__,e)
    async with httpx.AsyncClient(timeout=80) as c: await asyncio.gather(*(one(c,n) for n in names))
if __name__=='__main__':
    names=sys.argv[2:]; asyncio.run(main(names,int(sys.argv[1]))); w=Image.new('RGB',(len(names)*600,1200))
    for i,n in enumerate(names):
        w.paste(src(V[n][0]).resize((600,600)),(i*600,0))
        if (O/f'{n}_raw.png').exists(): w.paste(Image.open(O/f'{n}_raw.png').convert('RGB').resize((600,600)),(i*600,600))
    w.save(S/'z.png')
