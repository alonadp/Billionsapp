"""Каркас гаража и промпт раскраски. Контур как у комнат, масштаб 100 точек на метр."""
import math
from PIL import Image,ImageDraw,ImageFilter
M=100; SL=264/434; AX=math.sqrt(.5); AY=AX*SL; AZ=math.sqrt(1-SL*SL); C=(540,928)
N=434/(AX*M); H=3.7
P=lambda u,v,z=0:(C[0]+(u-v)*AX*M,C[1]+(u+v)*AY*M-z*AZ*M)
def guide():
    im=Image.new('RGB',(1080,1920),(34,52,74)); d=ImageDraw.Draw(im); q=lambda pts,c,o=(40,34,30):(d.polygon(pts,fill=c),d.line(pts+[pts[0]],fill=o,width=3))
    t=.18; b=-.42
    q([P(N+t,-t,b),P(N+t,N+t,b),P(N+t,N+t,0),P(N+t,-t,0)],(92,90,88)); q([P(-t,N+t,b),P(N+t,N+t,b),P(N+t,N+t,0),P(-t,N+t,0)],(112,110,106))
    q([P(-t,-t,0),P(N+t,-t,0),P(N+t,N+t,0),P(-t,N+t,0)],(150,146,138)); q([P(0,0),P(N,0),P(N,N),P(0,N)],(164,160,150))
    for k in range(1,4): d.line([P(N*k/4,0),P(N*k/4,N)],fill=(120,116,108),width=2); d.line([P(0,N*k/4),P(N,N*k/4)],fill=(120,116,108),width=2)
    q([P(0,0),P(0,N),P(0,N,H),P(0,0,H)],(190,152,108)); q([P(0,0),P(N,0),P(N,0,H),P(0,0,H)],(158,154,146))
    q([P(0,0,H),P(0,N,H),P(-t,N+t,H),P(-t,-t,H)],(176,172,164)); q([P(0,0,H),P(N,0,H),P(N+t,-t,H),P(-t,-t,H)],(176,172,164))
    q([P(0,N,0),P(-t,N+t,0),P(-t,N+t,H),P(0,N,H)],(132,128,122)); q([P(N,0,0),P(N+t,-t,0),P(N+t,-t,H),P(N,0,H)],(132,128,122))
    a,z=[.75,3.05],2.6; q([P(a[0],0,0),P(a[1],0,0),P(a[1],0,z),P(a[0],0,z)],(122,132,140))
    for k in range(1,14): d.line([P(a[0],0,z*k/14),P(a[1],0,z*k/14)],fill=(88,96,104),width=2)
    w,l,h=[1.2,2.2],1.75,2.75; q([P(0,w[0],l),P(0,w[1],l),P(0,w[1],h),P(0,w[0],h)],(176,214,228))
    d.line([P(0,1.7,l),P(0,1.7,h)],fill=(240,236,226),width=5); d.line([P(0,w[0],2.25),P(0,w[1],2.25)],fill=(240,236,226),width=5)
    return im
PROMPT="""Image 1 is a flat color block-out of an EMPTY isometric garage. Image 2 is the style and mood reference. Repaint image 1 as a finished hand-painted 2D game illustration in the style, colors and lighting of image 2: thin dark ink outlines of uneven thickness, visible brush texture, muted dusty colors, soft warm light.
Keep EXACTLY the geometry of image 1: camera, outline, both walls, wall height, floor corners, position and size of the roller shutter gate on the right wall and of the small window on the left wall, plain dark blue background around the room.
Left wall: worn ochre plaster with a few patches of exposed red brick near the far left edge and thin cracks. Right wall: worn grey concrete with a small patch of exposed brick. Roller gate: grey metal slats with a metal frame. Window: daylight, white frame with four panes. Floor: light grey concrete slabs with thin joints, small cracks and a few faint oil stains.
The room is completely EMPTY: no car, no furniture, no tools, no lamps, no beams, no cables, no boxes, no platforms, no people, no text, no labels, no icons, no arrows. Clean readable light walls."""
