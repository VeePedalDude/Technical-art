"""Render a fictional six-legged servitor as a looping diagnostic plate."""
import argparse
import math
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS, SECONDS = 1280, 720, 24, 9
CYAN = "#78ded9"
DIM = "#355e62"
GOLD = "#bd9255"
RED = "#ff6245"
DARK = "#0b1015"


def ease(t):
    t = max(0, min(1, t))
    return t*t*(3-2*t)


def add(a, b):
    return a[0]+b[0], a[1]+b[1]


def mix(a, b, t):
    return a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t


def font(size):
    return ImageFont.truetype("DejaVuSansMono.ttf", size) if FONT.exists() else ImageFont.load_default(size=size)


FONT = Path("DejaVuSansMono.ttf")
SMALL, LABEL, TITLE = font(13), font(16), font(29)


def text(d, point, value, fill=CYAN, face=SMALL):
    d.text(point, value, font=face, fill=fill)


def dash(d, a, b, color=DIM):
    count = max(1, math.ceil(math.dist(a,b)/12))
    for index in range(count):
        d.line([mix(a,b,index/count), mix(a,b,(index+.55)/count)], fill=color)


def plate(d, origin, points, fill, edge=GOLD):
    outline = [add(origin, p) for p in points]
    shadow = [add(p,(5,9)) for p in outline]
    d.polygon(shadow, fill="#090c10", outline="#514134", width=2)
    d.polygon(outline, fill=fill, outline=edge, width=2)
    d.line(outline[:3], fill="#ded3a9", width=2)


def ring(d, center, radius, live=False):
    x,y = center
    for r, fill, edge in [(radius,"#171a1a","#a48051"),(radius*.75,"#494035","#756750"),
                          (radius*.46,"#201a19","#c59c63"),(radius*.19,RED if live else "#656358",None)]:
        d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=edge,width=2)
    for i in range(6):
        angle=i*math.tau/6
        u,v=x+radius*.85*math.cos(angle),y+radius*.85*math.sin(angle)
        d.ellipse((u-1.5,v-1.5,u+1.5,v+1.5),fill="#e1bc78")


def strut(d,a,b,width,color):
    length=math.dist(a,b)
    ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
    nx,ny=-uy,ux
    def offset(p,x,y):
        return p[0]+ux*x+nx*y,p[1]+uy*x+ny*y
    pts=[offset(a,-6,-width*.58),offset(a,14,-width),offset(b,-13,-width*.65),
         offset(b,7,-width*.35),offset(b,4,width*.52),offset(a,13,width*.78)]
    plate(d,(0,0),pts,color)
    d.line([offset(a,8,-width*.3),offset(b,-9,-width*.23)],fill="#987555",width=4)
    for f in (.24,.37,.50,.63,.76):
        p=mix(a,b,f)
        d.line([offset(p,-3,-width*.59),offset(p,2,width*.46)],fill="#211e1b",width=3)
        d.line([offset(p,-2,-width*.59),offset(p,3,width*.4)],fill="#b19369",width=1)


def cable(d,a,b,sag,color):
    pts=[]
    for i in range(25):
        t=i/24
        x,y=mix(a,b,t)
        pts.append((x,y+sag*math.sin(math.pi*t)))
    d.line(pts, fill="#090d10", width=10)
    d.line(pts, fill=color, width=5)
    for p in pts[2::3]:
        d.ellipse((p[0]-2,p[1]-2,p[0]+2,p[1]+2),fill="#bc9470")


def legs(d,amount,front):
    side=1 if front else -1
    for index in range(3):
        x=507+index*112
        root=(x,365+side*45)
        sweep=(-78,-12,70)[index]
        knee=(x+sweep,root[1]+side*(57+index*4))
        heel=(x+sweep*1.9-22,root[1]+side*(120-index*5))
        shift=(sweep*.39*amount,side*46*amount)
        hip=add(root,(shift[0]*.35,shift[1]*.38))
        upper_a, upper_b=add(root,shift),add(knee,shift)
        lower_a, lower_b=add(knee,(shift[0]*1.4,shift[1]*1.52)),add(heel,(shift[0]*1.4,shift[1]*1.52))
        foot=add(heel,(shift[0]*1.68,shift[1]*2.02))
        for a,b in ((root,hip),(hip,upper_a),(upper_b,lower_a),(lower_b,foot)):
            dash(d,a,b)
        if amount>.5:
            dash(d,foot,add(foot,(0,side*30)))
            text(d,add(foot,(-15,side*36-6)),f"{index+1:02d}{'V' if front else 'D'}")
        ring(d,hip,14,True)
        strut(d,upper_a,upper_b,16,"#655343")
        cable(d,upper_a,upper_b,side*14,"#7c3b35")
        ring(d,upper_b,16)
        strut(d,lower_a,lower_b,12,"#3d4a4b")
        ring(d,lower_b,10)
        for off in (-10,0,10):
            fx,fy=add(foot,(off,0))
            plate(d,(fx,fy),[(-6,0),(4,side*-8),(11,side*10),(3,side*23),(-3,side*26),(1,side*12)],"#746655")
        ring(d,foot,8)


def chassis(d,e):
    center=(620,365)
    plate(d,center,[(-191,-37),(-149,-70),(107,-60),(183,-30),(189,24),(125,66),
                    (-138,61),(-194,28)],"#222f32",CYAN)
    for i in range(9):
        x=454+i*33
        d.rectangle((x,337,x+12,392),fill="#333d3d",outline="#747c6a")
        d.line((x+3,342,x+3,386),fill="#919080",width=2)
    for index,x in enumerate((512,613,710)):
        y=365
        q=(x-53*e,y-102*e)
        dash(d,(x,y),q)
        plate(d,q,[(-45,-23),(-25,-44),(19,-39),(50,-14),(47,19),(12,36),
                   (-39,23)],("#564b3e","#695946","#594a41")[index])
        plate(d,q,[(-34,-15),(-18,-34),(10,-29),(36,-11),(33,10),(7,22),(-31,13)],"#343837","#887051")
        for p in [(-35,-17),(-27,17),(31,-12),(29,15)]:
            ring(d,add(q,p),4)
        for v in (-9,0,9):
            d.line([add(q,(-17,v)),add(q,(18,v+5))],fill="#9b825b",width=2)
    for i in range(3):
        x=492+104*i
        p=(x+42*e,391+79*e)
        dash(d,(x,389),p)
        plate(d,p,[(-38,-9),(-30,-23),(23,-21),(39,-7),(35,17),(-25,22)],"#293436")
        for j in range(5):
            u=p[0]-24+j*11
            d.line((u,p[1]-9,u+2,p[1]+12),fill="#9b7752",width=4)
        ring(d,add(p,(27,-2)),6,True)
    core=(621+32*e,368-39*e)
    ring(d,core,29,True)
    for off in (-15,0,15):
        cable(d,(442,366+off),add(core,(-20,off*.5)),11+off,"#724039")
        cable(d,add(core,(20,off*.5)),(770,363+off),-10+off,"#795640")


def skull(d,e,t):
    x,y=826+127*e,365-8*e
    a=(x,y)
    dash(d,(783,365),a)
    plate(d,a,[(-63,-25),(-38,-41),(19,-39),(45,-27),(65,-8),(59,17),(37,22),
               (27,38),(-7,39),(-21,24),(-54,20)],"#776a55")
    plate(d,a,[(-48,-17),(-25,-33),(15,-31),(41,-21),(43,-3),(14,4),(-16,-5),(-35,7)],"#a19375")
    plate(d,a,[(-28,-1),(-9,-9),(29,0),(57,-3),(54,16),(33,20),(8,17),(-16,13)],"#281f1d")
    for off,r in [(4,10),(40,8)]:
        ring(d,add(a,(off,6)),r,True)
    for off in range(-2,4):
        p=add(a,(8+off*6,26-abs(off)))
        plate(d,p,[(-3,-2),(3,-2),(3,7),(-2,8)],"#b1a183","#74624b")
    for i in range(3):
        cable(d,(x-53,y+13+i*5),(x-10,y+26+i*4),16,"#663b35")
    if e>.5:
        target=add(a,(0,-66))
        dash(d,add(a,(0,-39)),target)
        text(d,add(target,(-51,-14)),"OPTIC RELIQUARY")


def background():
    image=Image.new("RGB",(WIDTH,HEIGHT),DARK)
    d=ImageDraw.Draw(image)
    for y in range(93,655,19):
        for x in range(37,1246,19):
            d.point((x,y),fill="#3c5656" if x%5==2 else "#273a40")
    d.rectangle((30,91,1249,651),outline="#376369",width=1)
    for x,y,sx,sy in ((30,91,1,1),(1249,91,-1,1),(30,651,1,-1),(1249,651,-1,-1)):
        d.line([(x,y+sy*23),(x,y),(x+sx*23,y)],fill=CYAN,width=2)
    text(d,(33,27),"MECHANICAL HOUND",face=TITLE)
    text(d,(35,65),"MK VI   /   SERVITOR ASSEMBLY",fill="#96a8a4")
    text(d,(1040,39),"TECHNICAL PLATE  06")
    text(d,(1040,61),"ORTHO SCAN   /   LIVE",fill="#96a8a4")
    for y, label in ((165,"01  CARAPACE"),(207,"02  SPINAL CORE"),(249,"03  LIMB BANK"),(291,"04  OPTIC RELIQUARY")):
        d.line((49,y,211,y),fill=DIM)
        text(d,(51,y+7),label)
    text(d,(52,599),"03 PAIRED LIMBS",fill="#96a8a4")
    text(d,(52,620),"06 ARTICULATED FEET",fill="#96a8a4")
    text(d,(1012,674),"ASSEMBLY TELEMETRY")
    return image


BASE=background()


def render(t):
    explosion=ease((t-.85)/2.3)*(1-ease((t-5.5)/2.55))
    image=BASE.copy()
    d=ImageDraw.Draw(image)
    for radius in (96,178,253):
        d.ellipse((620-radius,365-radius,620+radius,365+radius),outline="#203b40",width=1)
    dash(d,(246,365),(1194,365))
    dash(d,(620,104),(620,625))
    legs(d,explosion,False)
    chassis(d,explosion)
    legs(d,explosion,True)
    skull(d,explosion,t)
    phase="ASSEMBLED" if explosion<.01 else "EXPLODED" if explosion>.99 else "SEPARATING" if t<4 else "REASSEMBLING"
    text(d,(35,671),f"{phase:<14} /  {round(explosion*100):03d}%  /  {t:04.1f}s",face=LABEL)
    d.rectangle((386,680,986,686),outline=DIM)
    d.rectangle((386,681,386+int(599*t/SECONDS),685),fill=CYAN)
    scan=103+int(534*((t*.48)%1))
    d.line((229,scan,1209,scan),fill="#315657",width=1)
    d.line((29,scan,42,scan),fill=CYAN,width=2)
    return image


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    args=parser.parse_args()
    args.video.parent.mkdir(parents=True,exist_ok=True)
    render(4.0).save(args.video.with_suffix(".png"))
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
             "-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",str(FPS),
             "-i","-","-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
             "-movflags","+faststart",str(args.video)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for frame in range(FPS*SECONDS):
            encoder.stdin.write(render(frame/FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit("Video encoding failed")


if __name__=="__main__":
    main()
