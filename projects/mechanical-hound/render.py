"""Text-free orthographic fictional hexapod assembly animation.
Original procedural geometry, not CAD or a mechanical simulation.
Run: python projects/mechanical-hound/render.py renders/hound.mp4
"""
import argparse, math, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W,H=1120,720
FPS=20
DURATION=7
SS=1.5
SCALE=82*SS
V=np.array([.52,-.78,.62]); V/=np.linalg.norm(V)
U=np.array([-V[1],V[0],0]); U/=np.linalg.norm(U)
T=np.cross(V,U)
CENTER=np.array([0.,0.,1.25])
BG=(5,20,36); EDGE=(129,181,216); BRIGHT=(190,218,234)
faces=[]; guides=[]
servitor = False

def vec(v):return np.asarray(v,dtype=float)
def unit(v):return v/np.linalg.norm(v)
def mix(a,b,t):return a+(b-a)*t
def ease(t):t=max(0,min(1,t));return t*t*(3-2*t)
def project(p):
    q=vec(p)-CENTER
    return (W*SS/2+np.dot(q,U)*SCALE,H*SS/2-np.dot(q,T)*SCALE)
def face(v,col,edge=EDGE):faces.append((np.asarray(v),col,edge))
def polyline(points,col,width=1):guides.append((points,col,width))
def mesh(verts, fs, color, edge=EDGE):
    for inds in fs:face([verts[i] for i in inds],color,edge)
def box(c,dims,color=(36,68,94),axes=None):
    c=vec(c); a=np.eye(3) if axes is None else np.asarray(axes)
    dx,dy,dz=vec(dims)/2
    v=[c+a[0]*x+a[1]*y+a[2]*z for x,y,z in [(-dx,-dy,-dz),(dx,-dy,-dz),(dx,dy,-dz),(-dx,dy,-dz),(-dx,-dy,dz),(dx,-dy,dz),(dx,dy,dz),(-dx,dy,dz)]]
    mesh(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],color)
def cyl(a,b,r1,r2=None,n=12,col=(42,73,97)):
    a,b=vec(a),vec(b); r2=r1 if r2 is None else r2; z=unit(b-a)
    trial=np.array([0.,0.,1.]) if abs(z[2])<.85 else np.array([1.,0.,0.]); x=unit(np.cross(z,trial));y=np.cross(z,x)
    v=[c+r*(math.cos(i*2*math.pi/n)*x+math.sin(i*2*math.pi/n)*y) for c,r in [(a,r1),(b,r2)] for i in range(n)]
    mesh(v,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],col)
def link(a,b,w,h,col=(46,80,107)):
    a,b=vec(a),vec(b); z=unit(b-a); x=unit(np.cross(z,[0,0,1])) if abs(z[2])<.99 else np.array([1.,0.,0.]);y=np.cross(z,x)
    box((a+b)/2,(w,h,np.linalg.norm(b-a)),col,[x,y,z])
def hull(rings,col):
    # rings: x, halfwidth, lower, upper. Chamfered cross-section.
    v=[]
    for x,w,z0,z1 in rings:
        d=(z1-z0)*.24
        v.extend([(x,y,z) for y,z in [(-w*.67,z0),(w*.67,z0),(w,z0+d),(w,z1-d),(w*.67,z1),(-w*.67,z1),(-w,z1-d),(-w,z0+d)]])
    m=len(rings); fs=[tuple(range(7,-1,-1)),tuple(range((m-1)*8,m*8))]
    fs += [(j*8+i,j*8+(i+1)%8,(j+1)*8+(i+1)%8,(j+1)*8+i) for j in range(m-1) for i in range(8)]
    mesh(v,fs,col)
def joint(c,axis,r=.22):
    c=vec(c); axis=unit(vec(axis))
    cyl(c-axis*.15,c+axis*.15,r,n=14,col=(35,60,83))
    cyl(c+axis*.15,c+axis*.19,r*.83,n=14,col=(77,112,139))
    cyl(c+axis*.19,c+axis*.21,r*.44,n=10,col=(26,48,70))
    cyl(c-axis*.19,c-axis*.15,r*.83,n=14,col=(62,98,125))
def feet(p,side):
    p=vec(p)
    box(p+[0,0,.08],(.37,.31,.16),(50,81,103))
    for i in [-1,1]:
        a=p+vec([i*.10,0,.055]); b=a+vec([i*.09,side*.23,-.025]); cyl(a,b,.083,.035,n=6,col=(61,94,117))
def leg(idx,side,e):
    x=[-1.45,0,1.42][idx]; out=vec([[-.55,-.03,.64][idx],side*1.0,0.]); out=unit(out)
    if servitor:
        root = vec([x, side*.66, 1.16])
        knee = vec([x+[-.83,-.12,.76][idx], side*1.91, 2.25])
        ankle = vec([x+[-1.08,.07,1.05][idx], side*2.65, .22])
        foot = ankle + vec([0,0,-.18])
    else:
        root=vec([x,side*.66,1.30]); knee=vec([x+[-.78,-.05,.67][idx],side*1.77,1.98]); ankle=vec([x+[-1.04,.07,.98][idx],side*2.57,.22]); foot=ankle+vec([0,0,-.18]);
    # exploded whole leg moves out; nested segments separate along axis
    rshift=out*.51*e; ushift=out*.88*e+vec([0,0,.12*e]); lshift=out*1.34*e+vec([0,0,-.08*e]); fshift=out*1.67*e+vec([0,0,-.12*e]);
    axis=vec([1.,0.,0.]); joint(root+rshift,axis,.23)
    a=root+ushift; b=knee+ushift
    link(a,b,.34,.24); link(mix(a,b,.14)+[0,0,.16],mix(a,b,.85)+[0,0,.16],.25,.10,(77,107,131));
    # geometric decorative actuator, not a functional engineering plan
    cyl(mix(a,b,.12)+[0,0,-.13],mix(a,b,.55)+[0,0,-.13],.10,col=(65,102,129));cyl(mix(a,b,.55)+[0,0,-.13],mix(a,b,.91)+[0,0,-.13],.043,col=(108,148,173));
    joint(knee+ushift,axis,.24)
    a=knee+lshift; b=ankle+lshift
    link(a,b,.27,.18,(45,78,105));link(mix(a,b,.20)+[0,0,.07],mix(a,b,.80)+[0,0,.07],.14,.11,(78,111,140));
    joint(ankle+lshift,axis,.15); feet(foot+fshift,side)
    if servitor:
        for fraction in (.25, .49, .73):
            collar = mix(a,b,fraction)
            cyl(collar-[.09,0,0],collar+[.09,0,0],.17,n=8,col=(102,72,45))
        toe = foot+fshift
        for offset in (-.10,.10):
            base = toe+vec([offset,side*.10,.14])
            bend = toe+vec([offset*1.7,side*.32,.12])
            tip = toe+vec([offset*1.7,side*.43,.03])
            cyl(base,bend,.079,.065,n=6,col=(79,72,61))
            cyl(bend,tip,.065,.014,n=6,col=(79,72,61))
    if e>.03:
        for p,q in [(root,root+rshift),(root+rshift,root+ushift),(knee+ushift,knee+lshift),(ankle+lshift,foot+fshift)]:polyline([p,q],(53,112,147),1)

def body(e):
    # Central spine and three paired hips.
    hull([(-2.03,.40,1.05,1.57),(-1.55,.72,.96,1.64),(1.32,.72,.96,1.64),(1.86,.46,1.12,1.52)],(30,56,78))
    for x in [-1.45,0,1.42]:
        cyl([x,-.73,1.3],[x,.73,1.3],.18,n=12,col=(51,86,111))
        box([x,0,1.35],(.34,1.47,.33),(42,76,102))
    # Three lifted armor plates: deliberately distinct from chassis.
    for i,(x,w) in enumerate([(-1.53,.91),(0,.99),(1.34,.85)]):
        shift=np.array([(-.35 if i==0 else .35 if i==2 else 0)*e,0,(.91+.15*(i==1))*e]);
        z=1.64+shift[2]; xx=x+shift[0]
        hull([(xx-.60,w*.72,z,z+.16),(xx-.43,w,z,z+.32),(xx+.43,w,z,z+.32),(xx+.60,w*.72,z,z+.16)],(62,92,118))
        for j in range(4):box([xx-.29+j*.19,0,z+.335],(.075,.72,.025),(24,50,73))
        if servitor:
            hull([(xx-.48,w*.67,z+.19,z+.25),(xx-.26,w*.63,z+.22,z+.49),
                  (xx+.14,w*.53,z+.22,z+.59),(xx+.47,w*.61,z+.18,z+.28)],(78,70,56))
            for y in (-.63,.63):
                for offset in (-.29,.06,.32):
                    cyl([xx+offset,y,z+.24],[xx+offset,y,z+.30],.047,n=8,col=(132,93,52))
        if e>.03:polyline([[x,0,1.65],[xx,0,z]],(62,119,152),1)
    # Flanking casings and recessed internal modules.
    for s in [-1,1]:
        for i,x in enumerate([-1.42,.05,1.35]):
            box([x,s*(.79+.50*e),1.28],(.68,.18,.39),(58,91,116))
            for j in range(3):box([x-.19+j*.19,s*(.90+.50*e),1.28],(.075,.04,.21),(31,62,88))
    # Power capsule extends above the body in exploded view.
    cyl([-.54,0,1.34+.48*e],[.57,0,1.34+.48*e],.22,n=16,col=(80,117,142))
    for x in [-.52,-.37,.39,.55]:cyl([x-.028,0,1.34+.48*e],[x+.028,0,1.34+.48*e],.25,n=16,col=(110,144,165))
    # Low faceted sensor pod, no weapon/injector.
    dx=.83*e
    cyl([1.67,0,1.31],[2.03+dx*.45,0,1.31],.20,n=10,col=(54,88,117))
    hull([(1.92+dx,.39,1.12,1.55),(2.18+dx,.58,1.04,1.63),(2.67+dx,.44,1.07,1.43),(2.85+dx,.25,1.12,1.36)],(59,92,117))
    for y in ([] if servitor else [-.20,0,.20]):
        cyl([2.81+dx,y,1.25],[2.92+dx,y,1.25],.091,n=12,col=(23,56,82));cyl([2.92+dx,y,1.25],[2.94+dx,y,1.25],.059,n=12,col=(137,212,231))
    if servitor:
        hull([(2.04+dx,.47,.98,1.44),(2.49+dx,.48,.91,1.57),
              (2.83+dx,.34,1.01,1.46),(3.01+dx,.17,1.13,1.34)],(106,94,75))
        for side in (-1,1):
            cyl([2.88+dx,side*.22,1.34],[2.99+dx,side*.22,1.34],.076,n=10,col=(28,23,20))
            cyl([2.99+dx,side*.22,1.34],[3.02+dx,side*.22,1.34],.045,n=10,col=(211,49,30))
        for y in (-.16,-.08,0,.08,.16):
            box([2.96+dx,y,1.14],(.12,.042,.11),(45,38,31))
    if e>.03:polyline([[1.85,0,1.32],[1.92+dx,0,1.32]],(62,119,152),1)

def render(t):
    faces.clear();guides.clear();
    e=ease((t-.7)/2.0)*(1-ease((t-4.0)/2.1))
    body(e)
    for i in range(3):
        for s in [1,-1]:leg(i,s,e)
    background = (20,19,17) if servitor else BG
    fine_grid = (27,25,22) if servitor else (11,32,51)
    coarse_grid = (36,32,27) if servitor else (17,45,65)
    border = (78,65,50) if servitor else (43,80,103)
    im=Image.new('RGB',(round(W*SS),round(H*SS)),background);d=ImageDraw.Draw(im)
    # fine drawing-grid with quiet border; no marks or letters
    for x in range(0,im.width,round(16*SS)):d.line((x,0,x,im.height),fill=fine_grid,width=1)
    for y in range(0,im.height,round(16*SS)):d.line((0,y,im.width,y),fill=fine_grid,width=1)
    for x in range(0,im.width,round(80*SS)):d.line((x,0,x,im.height),fill=coarse_grid,width=1)
    for y in range(0,im.height,round(80*SS)):d.line((0,y,im.width,y),fill=coarse_grid,width=1)
    d.rectangle((20,20,im.width-21,im.height-21),outline=border,width=1)
    for pts,c,w in guides:
        a,b=map(project,pts); a=vec(a);b=vec(b); dist=np.linalg.norm(b-a);n=max(1,int(dist/12))
        for j in range(n):d.line([tuple(mix(a,b,j/n)),tuple(mix(a,b,min(1,(j+.53)/n)))],fill=border if servitor else c,width=1)
    for verts,col,edge in sorted(faces,key=lambda f:np.mean(f[0]@V)):
        normal=np.cross(verts[1]-verts[0],verts[2]-verts[0]); ln=np.linalg.norm(normal)
        if ln<1e-8:continue
        normal/=ln
        if np.dot(normal,V)<-.005:continue
        light=.73+.32*max(0,np.dot(normal,unit(vec([-.3,-.5,.8]))))
        if servitor:
            edge = (136,116,90)
            if col[2] > col[0]:
                value = round(sum(col)/3*.74)
                col = (value+8,value+3,value-3)
        shade=tuple(round(c*light) for c in col)
        p=[project(v) for v in verts];d.polygon(p,fill=shade);d.line(p+[p[0]],fill=edge,width=1,joint='curve')
    return im.resize((W,H),Image.Resampling.LANCZOS)

def main():
    global servitor
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Output MP4 path")
    parser.add_argument("--preview", action="store_true", help="Render only two PNG stills")
    parser.add_argument("--style", choices=("servitor", "blueprint"), default="servitor")
    args = parser.parse_args()
    servitor = args.style == "servitor"
    out = args.output
    out.parent.mkdir(exist_ok=True, parents=True)
    render(0).save(out.with_name(f"{out.stem}-assembled.png"))
    render(3.3).save(out.with_name(f"{out.stem}-exploded.png"))
    if args.preview:
        return
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pixel_format", "rgb24", "-video_size", f"{W}x{H}", "-framerate", str(FPS),
        "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(FPS * DURATION):
            encoder.stdin.write(render(frame / FPS).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit(f"FFmpeg failed while writing {out}")

if __name__ == "__main__":
    main()
