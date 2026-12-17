#!/usr/bin/env python3
"""
420x90mm 1-layer aluminium RGBW MCPCB - Gerber generator + DRC checker.
Topology: White 7Sx4P 39R | G 6Sx4P 91R | B 6Sx4P 91R | R 8Sx3P 120R, common +24V feed.
RGB 5050 assumed isolated-die pinout (pin1 NW): W:1=R+,2=G+,3=B+  E(S->N):4=B-,5=G-,6=R-
MUST verify against sample part before reflow (see README).
"""
import csv, os, sys
from shapely.geometry import LineString, box
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output"); os.makedirs(OUT, exist_ok=True)

segments = []  # dict(net,x1,y1,x2,y2,w)
pads = []      # dict(net,x,y,w,h,ref,pin)
components = []
silk_lines = []
silk_flashes = []

def seg(net,x1,y1,x2,y2,w=0.8):
    assert abs(x1-x2)<1e-9 or abs(y1-y2)<1e-9, (net,x1,y1,x2,y2)
    if abs(x1-x2)<1e-9 and abs(y1-y2)<1e-9: return
    segments.append(dict(net=net,x1=float(x1),y1=float(y1),x2=float(x2),y2=float(y2),w=float(w)))
def track(net,pts,w=0.8):
    for a,b in zip(pts,pts[1:]): seg(net,a[0],a[1],b[0],b[1],w)
def pad(net,x,y,w,h,ref="",pin=""):
    pads.append(dict(net=net,x=float(x),y=float(y),w=float(w),h=float(h),ref=ref,pin=str(pin)))
def comp(ref,value,fp,x,y,rot=0):
    components.append(dict(ref=ref,value=value,fp=fp,x=float(x),y=float(y),rot=int(rot),layer="top"))
def silk_outline(cx,cy,w,h,lw=0.18):
    x1,y1,x2,y2=cx-w/2,cy-h/2,cx+w/2,cy+h/2
    silk_lines.extend([(x1,y1,x2,y1,lw),(x2,y1,x2,y2,lw),(x2,y2,x1,y2,lw),(x1,y2,x1,y1,lw)])

# ---------- footprints ----------
def white_led(ref,x,y,na,nk):
    pad(na,x-1.15,y,1.3,2.0,ref,1); pad(nk,x+1.15,y,1.3,2.0,ref,2)
    comp(ref,"2835 WHITE 6500K 0.5W","LED2835",x,y,0)
    silk_outline(x,y,3.9,3.2)
    silk_lines.extend([(x-3.1,y+2.3,x-1.9,y+2.3,0.18),(x-2.5,y+1.7,x-2.5,y+2.9,0.18)])
def rgb_led(ref,x,y):
    # placeholder nets patched later; pins: 1 R+A(W,N) 2 G+A(W) 3 B+A(W,S) 4 B-K(E,S) 5 G-K(E) 6 R-K(E,N)
    pad(f"NC{ref}_1",x-1.9,y+1.8,1.2,1.3,ref,1); pad(f"NC{ref}_2",x-1.9,y,1.2,1.3,ref,2); pad(f"NC{ref}_3",x-1.9,y-1.8,1.2,1.3,ref,3)
    pad(f"NC{ref}_4",x+1.9,y-1.8,1.2,1.3,ref,4); pad(f"NC{ref}_5",x+1.9,y,1.2,1.3,ref,5); pad(f"NC{ref}_6",x+1.9,y+1.8,1.2,1.3,ref,6)
    comp(ref,"5050 RGB 6PIN ISO","LED5050-6",x,y,0)
    silk_outline(x,y,5.4,5.4); silk_flashes.append((x-2.7,y+2.7,0.9))
def resistor(ref,x,y,value,net1,net2):
    pad(net1,x-2.15,y,2.5,3.1,ref,1); pad(net2,x+2.15,y,2.5,3.1,ref,2)
    comp(ref,value,"R2512",x,y,0); silk_outline(x,y,6.8,3.6)
    silk_lines.append((x-3.4,y+1.8,x-1.5,y+1.8,0.18))  # value tick (text added separately for some)
def jumper_pads(cx,cy,rot,net):
    if rot==0:
        pad(net,cx-2.2,cy,1.6,1.2); pad(net,cx+2.2,cy,1.6,1.2)
    else:
        pad(net,cx,cy-2.2,1.2,1.6); pad(net,cx,cy+2.2,1.2,1.6)

# ---------- layout ----------
WU_Y,WL_Y,RU_Y,RL_Y = 74.0,16.0,54.0,36.0
WX=[28+27*i for i in range(14)]; RX=[40+30*i for i in range(12)]
HOLES=[(10,5.5),(210,5.5),(410,5.5),(10,84.5),(210,84.5),(410,84.5)]
INPADS={"+24":65.0,"R":55.0,"G":45.0,"B":35.0,"W":25.0}
for net,yy in INPADS.items():
    pad(net,413,yy,10,5,"J_IN",net); comp(f"IN_{net}",net,"PAD10x5",413,yy,0)

def set_pad_net(ref,pin,net):
    for p in pads:
        if p["ref"]==ref and p["pin"]==str(pin): p["net"]=net; return
    raise KeyError((ref,pin))

# ---------- white strings ----------
def white_string(name,leds,resref,resx,resy,feed,post):
    y=leds[0][1]
    for i,(x,yy,r) in enumerate(leds):
        na="+24" if i==0 else f"{name}_L{i-1}"
        nk=f"{name}_L{i}" if i<len(leds)-1 else f"{name}_EXIT"
        white_led(r,x,yy,na,nk)
    for i in range(len(leds)-1):
        seg(f"{name}_L{i}",leds[i][0]+1.8,y,leds[i+1][0]-1.8,y,0.9)
    resistor(resref,resx,resy,"39R",f"{name}_EXIT","W")
    track(f"{name}_EXIT",[(leds[-1][0]+1.15,y),(resx-2.15,resy)],0.9)
    track("+24",feed,1.2); track("W",post,1.2)

wt=[(WX[i],WU_Y,f"DW{i+1}") for i in range(14)]
wb=[(WX[i],WL_Y,f"DW{15+i}") for i in range(14)]
white_string("W1",wt[0:7],"RW1",203.5,WU_Y,[(20,WU_Y),(26.85,WU_Y)],[(205.65,WU_Y),(211,WU_Y),(211,80),(403,80)])
white_string("W2",wt[7:14],"RW2",388,WU_Y,[(213,65),(213,WU_Y),(215.85,WU_Y)],[(390.15,WU_Y),(398,WU_Y),(398,80),(403,80)])
white_string("W3",wb[0:7],"RW3",203.5,WL_Y,[(20,WL_Y),(26.85,WL_Y)],[(205.65,WL_Y),(208,WL_Y),(208,10.2),(395,10.2),(395,25),(408,25)])
white_string("W4",wb[7:14],"RW4",388,WL_Y,[(213,12),(213,WL_Y),(215.85,WL_Y)],[(390.15,WL_Y),(398,WL_Y),(398,10.2),(395,10.2)])

# ---------- RGB leds ----------
ru=[(RX[i],RU_Y,f"DRGB{i+1}") for i in range(12)]
rl=[(RX[i],RL_Y,f"DRGB{13+i}") for i in range(12)]
for x,y,r in ru+rl: rgb_led(r,x,y)
PIN_A={"R":1,"G":2,"B":3}; PIN_K={"R":6,"G":5,"B":4}; OFF={"R":1.8,"G":0.0,"B":-1.8}

def rgb_string(name,colour,leds,resref,resval,resx,resy,feed,exitp,post,special_link=None,exit_w=1.0,post_w=1.2):
    """special_link: optional (index_after_which, pts) overriding straight link track."""
    pa,pk=PIN_A[colour],PIN_K[colour]; off=OFF[colour]
    for i,(x,y,r) in enumerate(leds):
        set_pad_net(r,pa, "+24" if i==0 else f"{name}_L{i-1}")
        set_pad_net(r,pk, f"{name}_L{i}" if i<len(leds)-1 else f"{name}_EXIT")
    for i in range(len(leds)-1):
        if special_link and special_link[0]==i:
            track(f"{name}_L{i}",special_link[1],1.0)
        else:
            (x1,y1,_),(x2,y2,_)=leds[i],leds[i+1]
            seg(f"{name}_L{i}",x1+2.5,y1+off,x2-2.5,y2+off,0.9)
    resistor(resref,resx,resy,resval,f"{name}_EXIT",colour)
    track(f"{name}_EXIT",exitp,exit_w)
    if feed: track("+24",feed,1.2)
    track(colour,post,post_w)

# feeds
F_GU1=[(20,54),(38.1,54)]; F_BU1=[(20,52.2),(38.1,52.2)]; F_RU1=[(20,55.8),(38.1,55.8)]
F_GL1=[(20,36),(38.1,36)]; F_BL1=[(20,34.2),(38.1,34.2)]; F_RL1=[(20,37.8),(38.1,37.8)]
F_GU2=[(214,65),(214,54),(218.1,54)]; F_BU2=[(214,52.2),(218.1,52.2)]
F_GL2=[(214,42),(214,36),(218.1,36)]; F_BL2=[(214,34.2),(218.1,34.2)]
F_RCROSS=[(272,65),(272,55.8),(278.1,55.8)]

rgb_string("GU1","G",ru[0:6],"RG1","91R",375,40,F_GU1,
    [(191.9,54),(207,54),(207,45),(368,45),(368,40),(372.85,40)],
    [(377.15,40),(395,40),(395,46),(408,46)],exit_w=0.8)
rgb_string("BU1","B",ru[0:6],"RB1","91R",395,50.5,F_BU1,
    [(191.9,52.2),(211,52.2),(211,50.5),(392.85,50.5)],
    [(397.15,50.5),(399,50.5),(399,35),(408,35)])
rgb_string("GU2","G",ru[6:12],"RG2","91R",360,49,F_GU2,
    [(371.9,54),(395,54),(395,53),(387,53),(387,44),(357.85,44),(357.85,49)],
    [(362.15,49),(365,49),(365,57),(407,57),(407,47),(408,47)],exit_w=0.8,post_w=1.2)
rgb_string("BU2","B",ru[6:12],"RB2","91R",396,61.5,F_BU2,
    [(371.9,52.2),(385,52.2),(385,61.5),(393.85,61.5)],
    [(398.15,61.5),(405,61.5),(405,35),(408,35)])
rgb_string("RU1","R",ru[0:8],"RR1","120R",375,60,F_RU1,
    [(251.9,55.8),(265,55.8),(265,62),(320,62),(320,60),(372.85,60)],
    [(377.15,60),(380,60),(380,62.5),(389,62.5),(389,55),(408,55)])
rgb_string("RCROSS","R",ru[8:12]+rl[8:12],"RR2","120R",395,45,F_RCROSS,
    [(371.9,37.8),(383,37.8),(383,45),(392.85,45)],
    [(397.15,45),(401,45),(401,55),(408,55)],
    special_link=(3,[(371.9,55.8),(386,55.8),(386,46.5),(275,46.5),(275,37.8),(278.1,37.8)]))
rgb_string("RL1","R",rl[0:8],"RR3","120R",350,42.5,F_RL1,
    [(251.9,37.8),(265,37.8),(265,42.5),(347.85,42.5)],
    [(352.15,42.5),(389,42.5),(389,55),(408,55)],post_w=0.8)
rgb_string("GL1","G",rl[0:6],"RG3","91R",378,22,F_GL1,
    [(191.9,36),(210,36),(210,29),(350,29),(350,22),(375.85,22)],
    [(380.15,22),(407,22),(407,45),(408,45)])
rgb_string("BL1","B",rl[0:6],"RB3","91R",370,19.5,F_BL1,
    [(191.9,34.2),(207,34.2),(207,25),(340,25),(340,19.5),(367.85,19.5)],
    [(372.15,19.5),(397.5,19.5),(397.5,35),(408,35)])
rgb_string("GL2","G",rl[6:12],"RG4","91R",393,31,F_GL2,
    [(371.9,36),(380,36),(380,31),(390.85,31)],
    [(395.15,31),(407,31),(407,45),(408,45)],exit_w=0.8)
rgb_string("BL2","B",rl[6:12],"RB4","91R",390,27,F_BL2,
    [(371.9,34.2),(385,34.2),(385,27),(387.85,27)],
    [(392.15,27),(397,27),(397,35),(408,35)])

# ---------- +24 spines & channel finals ----------
track("+24",[(20,65),(408,65)],2.0)          # main east-west
track("+24",[(20,12),(20,74)],1.5)           # west spine
track("+24",[(20,12),(213,12)],1.5)          # bottom spine
track("+24",[(20,42),(214,42)],1.5)          # lower north spine (G/B feeds)
track("W",[(403,80),(403,25)],1.5)           # W east vertical (crosses finals -> jumpers)

# ---------- manual wide jumper: BU1 corridor (y=50) crosses x=382,385,386 clustered ----------
manual_jumpers=[]
for _idx,_s in enumerate(list(segments)):
    if _s["net"]=="BU1_EXIT" and abs(_s["y1"]-50.5)<1e-9 and abs(_s["y2"]-50.5)<1e-9 and abs(min(_s["x1"],_s["x2"])-211)<1e-9:
        _w=_s["w"]; del segments[_idx]
        seg("BU1_EXIT",211,50.5,379.8,50.5,_w); seg("BU1_EXIT",387.7,50.5,392.85,50.5,_w)
        break
pad("BU1_EXIT",379.8,50.5,2.2,1.6); pad("BU1_EXIT",387.7,50.5,2.2,1.6)
comp("J1","0R 2512 (wide bridge)","R2512_J",384,50.5,0)
manual_jumpers.append(dict(ref="J1",x=384.0,y=50.5,rot=0,net="BU1_EXIT",over="GU2stub382/GU2jog385/RCROSS386",fp="R2512_J"))
silk_outline(384,50.5,8.2,4.0)
for _idx,_s in enumerate(list(segments)):
    if _s["net"]=="GU2_EXIT" and abs(_s["x1"]-387)<1e-9 and abs(_s["x2"]-387)<1e-9 and abs(min(_s["y1"],_s["y2"])-44)<1e-9:
        _w=_s["w"]; del segments[_idx]
        seg("GU2_EXIT",387,44,387,45,_w); seg("GU2_EXIT",387,52.5,387,53,_w)
        break
pad("GU2_EXIT",387,45,1.2,2.4); pad("GU2_EXIT",387,52.5,1.2,2.4)
comp("J2","0R 2512 (wide bridge)","R2512_J",387,49,90)
manual_jumpers.append(dict(ref="J2",x=387.0,y=49.0,rot=90,net="GU2_EXIT",over="post47.5/BU1c50.5 cluster",fp="R2512_J"))
silk_outline(387,49,2.6,7.6)
for _idx,_s in enumerate(list(segments)):
    if _s["net"]=="GU2_EXIT" and abs(_s["y1"]-54)<1e-9 and abs(_s["y2"]-54)<1e-9 and abs(min(_s["x1"],_s["x2"])-371.9)<1e-9:
        _w=_s["w"]; del segments[_idx]
        seg("GU2_EXIT",371.9,54,382.3,54,_w); seg("GU2_EXIT",387.7,54,395,54,_w)
        break
pad("GU2_EXIT",382.3,54,2.0,1.2); pad("GU2_EXIT",387.7,54,2.0,1.2)
comp("J3","0R 1206 (wide bridge)","R1206_JW",385,54,0)
manual_jumpers.append(dict(ref="J3",x=385.0,y=54.0,rot=0,net="GU2_EXIT",over="BU2stub385/RCROSS386 cluster",fp="R1206_JW"))
silk_outline(385,54,7.6,2.6)

# ---------- DRC + auto jumpers ----------
def merge_collinear():
    """Merge overlapping/touching collinear same-net segments (finals/corridors)."""
    groups={}
    for s in segments:
        horiz=abs(s["y1"]-s["y2"])<1e-9
        key=(s["net"],"H" if horiz else "V", s["y1"] if horiz else s["x1"])
        a,b=(min(s["x1"],s["x2"]),max(s["x1"],s["x2"])) if horiz else (min(s["y1"],s["y2"]),max(s["y1"],s["y2"]))
        groups.setdefault(key,[]).append([a,b,s["w"]])
    segments.clear()
    for (net,ov,lc),iv in groups.items():
        iv.sort()
        cur=None
        for a,b,w in iv:
            if cur and a<=cur[1]+0.01:
                cur[1]=max(cur[1],b); cur[2]=max(cur[2],w)
            else:
                if cur: _emit(net,ov,lc,cur)
                cur=[a,b,w]
        if cur: _emit(net,ov,lc,cur)
def _emit(net,ov,lc,iv):
    a,b,w=iv
    if b-a<1e-9: return
    if ov=="H": segments.append(dict(net=net,x1=a,y1=lc,x2=b,y2=lc,w=w))
    else: segments.append(dict(net=net,x1=lc,y1=a,x2=lc,y2=b,w=w))
merge_collinear()

def seg_geom(s): return LineString([(s["x1"],s["y1"]),(s["x2"],s["y2"])]).buffer(s["w"]/2,cap_style=2,join_style=2)
def pad_geom(p): return box(p["x"]-p["w"]/2,p["y"]-p["h"]/2,p["x"]+p["w"]/2,p["y"]+p["h"]/2)

def find_crossings():
    items=[]
    for i,s in enumerate(segments): items.append((f"S{i}",s["net"],seg_geom(s),LineString([(s["x1"],s["y1"]),(s["x2"],s["y2"])])))
    tree=STRtree([g for _,_,g,_ in items]); out=[]
    for i,(idi,ni,gi,li) in enumerate(items):
        for j in tree.query(gi):
            if j<=i: continue
            idj,nj,gj,lj=items[j]
            if ni==nj: continue
            if gi.intersects(gj):
                inter=li.intersection(lj)
                if inter.is_empty: continue
                # centreline crossing point(s)
                pts=[]
                if inter.geom_type=="Point": pts=[(inter.x,inter.y)]
                elif hasattr(inter,"geoms"): pts=[(g.x,g.y) for g in inter.geoms if g.geom_type=="Point"]
                for (px,py) in pts: out.append((i,j,px,py))
    return out,items

def dist_along(s,px,py):
    if abs(s["y1"]-s["y2"])<1e-9: return abs(px-s["x1"]),abs(px-s["x2"])
    return abs(py-s["y1"]),abs(py-s["y2"])

jumpers=list(manual_jumpers)
for iteration in range(60):
    crossings,items=find_crossings()
    # filter to true interior-interior crossings (both segs at least 3.2mm from endpoints for bridged candidate)
    acted=False
    for (i,j,px,py) in crossings:
        si,sj=segments[i],segments[j]
        di=dist_along(si,px,py); dj=dist_along(sj,px,py)
        # try bridged = horizontal segment first, then vertical
        cands=[(si,sj,di),(sj,si,dj)]
        cands.sort(key=lambda t: 0 if abs(t[0]["y1"]-t[0]["y2"])<1e-9 else 1)
        for cand,other,dcand in cands:
            if min(dcand)<0.9: continue
            horiz = abs(cand["y1"]-cand["y2"])<1e-9
            rot = 0 if horiz else 90
            # trial jumper pads
            trial=[]
            if rot==0: trial=[box(px-2.2-0.8,py-0.6,px-2.2+0.8,py+0.6),box(px+2.2-0.8,py-0.6,px+2.2+0.8,py+0.6)]
            else: trial=[box(px-0.6,py-2.2-0.8,px+0.6,py-2.2+0.8),box(px-0.6,py+2.2-0.8,px+0.6,py+2.2+0.8)]
            bad=False
            candx = segments.index(cand)
            for t in trial:
                for qi,q in enumerate(segments):
                    if qi==candx or q["net"]==cand["net"]: continue
                    if t.intersects(seg_geom(q)) and t.intersection(seg_geom(q)).area>0.002:
                        # allow touching the crossing track only in the gap (pads shouldn't touch it)
                        bad=True; break
                if bad: break
                for p in pads:
                    if p["net"]==cand["net"]: continue
                    if t.intersects(pad_geom(p)) and t.intersection(pad_geom(p)).area>0.002: bad=True; break
                if bad: break
            if bad: continue
            # split cand segment at px,py +-2.6 along its axis
            if horiz:
                a=(min(cand["x1"],cand["x2"]),cand["y1"]); b=(max(cand["x1"],cand["x2"]),cand["y1"])
                p1,p2=(px-2.2,py),(px+2.2,py)
            else:
                a=(cand["x1"],min(cand["y1"],cand["y2"])); b=(cand["x1"],max(cand["y1"],cand["y2"]))
                p1,p2=(px,py-2.2),(px,py+2.2)
            # replace cand with two pieces (keep orientation a->p1 , p2->b ; direction irrelevant for copper)
            del segments[candx]
            seg(cand["net"],a[0],a[1],p1[0],p1[1],cand["w"])
            seg(cand["net"],p2[0],p2[1],b[0],b[1],cand["w"])
            jumper_pads(px,py,rot,cand["net"])
            ref=f"J{len(jumpers)+1}"
            comp(ref,"0R 1206 (bridge)", "R1206_J", px,py,rot)
            jumpers.append(dict(ref=ref,x=px,y=py,rot=rot,net=cand["net"],over=other["net"]))
            silk_outline(px,py, 7.6 if rot==0 else 2.6, 2.6 if rot==0 else 7.6)
            acted=True; break
        if acted: break
    if not acted: break

# final DRC report
def drc():
    issues=[]
    items=[]
    for i,s in enumerate(segments): items.append((f"S{i}:{s['net']}",seg_geom(s)))
    for i,p in enumerate(pads): items.append((f"P{i}:{p['net']}:{p['ref']}{p['pin']}",pad_geom(p)))
    tree=STRtree([g for _,g in items])
    nets_items=[]
    for i,s in enumerate(segments): nets_items.append(s["net"])
    for p in pads: nets_items.append(p["net"])
    for i,(idi,gi) in enumerate(items):
        for j in tree.query(gi):
            if j<=i: continue
            if nets_items[i]==nets_items[j]: continue
            inter=gi.intersection(items[j][1])
            if inter.area>0.005: issues.append((idi,items[j][0],round(inter.area,3)))
    return issues

issues=drc()
print(f"segments={len(segments)} pads={len(pads)} jumpers={len(jumpers)}")
for ju in jumpers: print(" ",ju)
print(f"DRC issues: {len(issues)}")
for it in issues[:40]: print(" ",it)

# hole keepout check (copper within 3.5mm of hole centres, excluding drill itself)
ko=[]
for hx,hy in HOLES:
    for s in segments:
        g=seg_geom(s)
        if g.distance(box(hx-0.01,hy-0.01,hx+0.01,hy+0.01))<3.5: ko.append((s["net"],hx,hy))
    for p in pads:
        if pad_geom(p).distance(box(hx-0.01,hy-0.01,hx+0.01,hy+0.01))<3.5: ko.append((p["net"],hx,hy,"pad"))
print("keepout(3.5mm) copper near holes:",ko)

# save state for gerber writer stage
import pickle
with open(os.path.join(HERE,"_state.pkl"),"wb") as f:
    pickle.dump(dict(segments=segments,pads=pads,components=components,silk_lines=silk_lines,silk_flashes=silk_flashes,jumpers=jumpers,issues=issues),f)
print("state saved")
