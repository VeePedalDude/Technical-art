"""Composite the Hound viewport and encode the schematic review animation."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1440, 810
VIEW = (205, 103, 1234, 737)
MODEL = (226, 144, 986, 555)
BG, PANEL, BORDER = "#0a1219", "#101c26", "#314452"
INK, MUTED, CYAN, AMBER = "#dceaf0", "#92abb9", "#78efec", "#ffc37b"


def font(name, size):
    candidates = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name,
        Path("/usr/share/fonts/truetype/dejavu") /
        ("DejaVuSansMono.ttf" if name.startswith("consol") else "DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


MONO = font("consola.ttf", 13)
SMALL = font("bahnschrift.ttf", 15)
BODY = font("bahnschrift.ttf", 18)
TITLE = font("bahnschrift.ttf", 30)


def label(d, x, y, value, color=INK, face=MONO):
    d.text((x,y),value,font=face,fill=color)


def rule(d,a,b,color=BORDER,width=1):
    d.line([a,b],fill=color,width=width)


def leader(d, number, anchor, target, color):
    a,b=anchor
    x,y=target
    elbow=x + (22 if a>x else -22)
    direction=1 if a>x else -1
    shelf=elbow+direction*min(abs(a-elbow)*0.65,100)
    d.line([(x,y),(elbow,y),(shelf,b),(a,b)],fill="#09141c",width=5)
    d.line([(x,y),(elbow,y),(shelf,b),(a,b)],fill=color,width=1)
    d.ellipse((a-4,b-4,a+4,b+4),fill=BG,outline=color,width=1)
    d.ellipse((a-1,b-1,a+1,b+1),fill=color)
    d.rounded_rectangle((x-11,y-10,x+12,y+10),radius=3,fill=BG,outline=color)
    label(d,x-7,y-7,number,color)


def grid(d):
    x1,y1,x2,y2=VIEW
    d.rectangle(VIEW,fill="#0e1923",outline=BORDER)
    horizon=460
    for idx in range(7):
        y=horizon+int((idx/6)**1.5*248)
        rule(d,(x1+1,y),(x2-1,y),"#1c303b")
    for idx in range(-11,12):
        top=720+idx*20
        bottom=720+idx*72
        t=1
        if bottom<x1:
            t=(x1-top)/(bottom-top)
        if bottom>x2:
            t=(x2-top)/(bottom-top)
        rule(d,(top,horizon),(top+(bottom-top)*t,horizon+248*t),"#1c303b")
    for y in range(142,441,27):
        for x in range(221,1234,27):
            d.point((x,y),fill="#33505c")


def decorate(raw, anchors, fraction, timeline):
    image=Image.new("RGBA",(WIDTH,HEIGHT),BG)
    d=ImageDraw.Draw(image)
    d.rectangle((0,0,WIDTH,90),fill=PANEL)
    rule(d,(0,90),(WIDTH,90))
    label(d,24,15,"MECHANICAL HOUND",INK,TITLE)
    label(d,26,57,"ASSEMBLY  /  MK VI",CYAN)
    for x,name in ((760,"ASSEMBLY"),(877,"EXPLODE"),(997,"INSPECT")):
        active=name=="EXPLODE"
        label(d,x,47,name,CYAN if active else MUTED,SMALL)
        if active:
            rule(d,(x,70),(x+75,70),CYAN,2)
    label(d,1224,26,"ORTHOGRAPHIC",INK,SMALL)
    label(d,1224,55,"MODEL SPACE",MUTED)
    grid(d)
    d.rectangle((9,103,195,737),fill=PANEL,outline=BORDER)
    d.rectangle((1244,103,1430,737),fill=PANEL,outline=BORDER)
    label(d,23,119,"ASSEMBLY TREE",MUTED)
    rule(d,(23,145),(181,145))
    nodes=[("00","HOUND / MK VI"),("01","Carapace"),("02","Spinal chassis"),
           ("03","Leg assemblies"),("04","Optic housing")]
    for i,(number,name) in enumerate(nodes):
        y=161+i*38
        if number=="03":
            d.rectangle((15,y-6,190,y+23),fill="#193941")
            rule(d,(16,y-6),(16,y+23),CYAN,2)
        color=CYAN if number in ("00","03") else MUTED
        label(d,24,y,number,color)
        label(d,51,y-1,name,INK,SMALL)
    rule(d,(23,362),(181,362))
    label(d,23,382,"LEG INSTANCES",MUTED)
    for i in range(3):
        for j,side in enumerate(("L","R")):
            x=24+j*78
            y=415+i*32
            d.rounded_rectangle((x,y,x+66,y+24),radius=3,fill="#132531",outline=BORDER)
            label(d,x+9,y+5,f"{side}-{i+1:02d}",CYAN)
    label(d,1259,119,"INSPECTOR",MUTED)
    rule(d,(1259,145),(1414,145))
    label(d,1259,163,"EXPLODE DISTANCE",MUTED)
    label(d,1259,184,f"{round(fraction*100):03d}%",CYAN,TITLE)
    d.rectangle((1260,230,1414,234),fill=BORDER)
    if fraction:
        d.rectangle((1260,230,1260+round(154*fraction),234),fill=CYAN)
    for y,key,value in ((268,"BODY COUNT","1 chassis"),(323,"LIMB BANK","3 mirrored pairs"),
                        (378,"ARTICULATION","Hip / knee"),(433,"PROJECTION","Orthographic")):
        label(d,1259,y,key,MUTED)
        label(d,1259,y+18,value,INK,SMALL)
    rule(d,(1259,494),(1414,494))
    label(d,1259,512,"AXIS",MUTED)
    o=(1311,642)
    for char,p,color in (("X",(1365,666),"#f98672"),("Y",(1277,672),"#93d9a2"),("Z",(1311,573),CYAN)):
        rule(d,o,p,color,2)
        label(d,p[0]+4,p[1]-12,char,color)
    for y,name in ((114,"ORTHO / 01"),(709,"MK VI  /  EXPLODED ASSEMBLY")):
        label(d,221,y,name,MUTED)
    x0,y0,w,h=MODEL
    image.alpha_composite(raw.resize((w,h),Image.Resampling.LANCZOS),(x0,y0))
    d=ImageDraw.Draw(image)
    for key,number,x,y,title in (
        ("armor","01",464,147,"CARAPACE"),
        ("chassis","02",315,490,"SPINAL CHASSIS"),
        ("actuator","03",325,654,"TELESCOPIC ACTUATOR"),
        ("optic","04",1160,382,"OPTIC HOUSING"),
    ):
        u,v=anchors[key]
        leader(d,number,(round(x0+w*u),round(y0+h*v)),(x,y),AMBER if key=="actuator" else CYAN)
        if key=="optic":
            label(d,x-103,y-29,title)
        else:
            label(d,x+18,y-24,title)
    d.rectangle((0,752,WIDTH,HEIGHT),fill=PANEL)
    rule(d,(0,752),(WIDTH,752))
    phase="ASSEMBLED" if fraction<.01 else "EXPLODED" if fraction>.99 else "SEPARATING" if timeline<2.6 else "REASSEMBLING"
    label(d,24,774,phase,CYAN,SMALL)
    for x,value in ((215,"0:00"),(446,"0:01"),(677,"0:02"),(908,"0:03"),(1139,"0:04")):
        rule(d,(x,767),(x,783),BORDER)
        label(d,x+5,783,value,MUTED)
    rule(d,(215,767),(1208,767),BORDER,2)
    cursor=215+round(231*timeline)
    rule(d,(cursor,763),(cursor,786),CYAN,2)
    label(d,1260,774,f"{timeline:04.2f} s",INK)
    return image.convert("RGB")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    folder=parser.parse_args().directory
    photos={}
    anchors=json.loads((folder/"anchors.json").read_text(encoding="utf-8"))
    for frame in sorted(map(int,anchors)):
        with Image.open(folder/f"raw-{frame:04d}.png") as raw:
            photos[frame]=raw.convert("RGBA")
    sequence=[13]*7 + list(range(13,38,2)) + [37]*12 + list(range(37,12,-2)) + [13]*7
    outfile=folder/"hound-cad-schematic.mp4"
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size",f"{WIDTH}x{HEIGHT}","-framerate","12","-i","-",
             "-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(outfile)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
        for index,frame in enumerate(sequence):
            t=(frame-13)/24
            fraction=t*t*(3-2*t)
            image=decorate(photos[frame],anchors[str(frame)],fraction,index/12)
            if index in (0,24):
                image.save(folder/("hound-assembled.png" if index==0 else "hound-exploded.png"))
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():
            raise SystemExit("FFmpeg encoding failed")


if __name__=="__main__":
    main()
