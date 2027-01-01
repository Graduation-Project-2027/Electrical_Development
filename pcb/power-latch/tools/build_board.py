"""Build power_latch.kicad_pcb from netlist + layout result. Run with kicad-python. Args: netlist layout W H"""
import re,sys,os,math,pcbnew
from pcbnew import VECTOR2I,FromMM,F_Cu,B_Cu
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB=os.path.expanduser('~/.apps/kicad-mcp/libs/footprints')
net,lay,W,H=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); OX,OY=100,60
P=lambda x,y:VECTOR2I(FromMM(OX+float(x)),FromMM(OY+float(y)))
t=open(net).read(); comps={}
for c in re.split(r'\n\t\t\(comp\b',t[:t.index('(libparts')])[1:]:
    g=lambda k:re.search(r'\(%s "([^"]*)"'%k,c)[1]
    fl=dict(re.findall(r'\(field\s*\(name "([^"]+)"\)\s*"([^"]*)"',c))
    comps[g('ref')]=(g('footprint'),g('value'),re.findall(r'\(tstamps "([^"]*)"',c)[-1],fl)
b=pcbnew.CreateEmptyBoard(); b.SetCopperLayerCount(2); ds=b.GetDesignSettings(); ds.SetAuxOrigin(P(0,H)); ds.SetBoardThickness(FromMM(1.57))
NI={}; pn={}
for n in re.split(r'\n\t\t\(net\b',t[t.index('(nets'):])[1:]:
    nm=re.search(r'\(name "([^"]*)"',n)[1]; NI[nm]=pcbnew.NETINFO_ITEM(b,nm); b.Add(NI[nm])
    for a,q in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',n): pn[a,q]=nm
exec(open(ROOT+'/tools/floorplan.py').read()); _,Z,V=floorplan(W,H)
us={k.replace(' ','_'):k for k in NI}
def via(n,x,y):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetDrill(FromMM(.9)); v.SetWidth(FromMM(1.8)); v.SetNet(NI[us[n]]); b.Add(v)
TW=.5
for l in open(lay):
    f=l.split()
    if f[0]=='RESULT': TW=float(f[4])
    elif f[0]=='PART' and f[1][0]!='V':
        r,x,y,rot=f[1:5]; fp,val,ts,fl=comps[r]; lib,n=fp.split(':')
        m=pcbnew.FootprintLoad(f'{ROOT}/{lib}.pretty' if lib=='power_latch' else f'{LIB}/{lib}.pretty',n)
        m.SetFPID(pcbnew.LIB_ID(lib,n)); m.SetReference(r); m.SetValue(val); m.SetPath(pcbnew.KIID_PATH('/'+ts)); m.SetPosition(P(x,y)); m.SetOrientationDegrees(float(rot))
        for p in m.Pads():
            if (r,p.GetNumber()) in pn: p.SetNet(NI[pn[r,p.GetNumber()]])
        for k,v in fl.items():
            if k not in('Footprint','Datasheet','Description'): m.SetField(k,v); m.GetField(k).SetVisible(False)
        b.Add(m)
    elif f[0]=='VIA': via(*f[1:4])
    elif f[0]=='SEG':
        s=pcbnew.PCB_TRACK(b); s.SetStart(P(*f[3:5])); s.SetEnd(P(*f[5:7])); s.SetLayer(B_Cu if f[2]=='1' else F_Cu); s.SetWidth(FromMM(TW)); s.SetNet(NI[us[f[1]]]); b.Add(s)
ends=[(t.GetNetname().replace(' ','_'),t.GetLayer(),e) for t in b.GetTracks() if t.GetClass()!='PCB_VIA' for e in(t.GetStart(),t.GetEnd())]
for n,x,y in V:   # reserved vias: keep those joining both layers; bottom-only ones become plain track
    near=[(l,e) for m,l,e in ends if m==n and math.hypot(e.x-P(x,y).x,e.y-P(x,y).y)<FromMM(.9)]
    if any(l==F_Cu for l,e in near): via(n,x,y)
    elif len(near)>1:
        for l,e in near:
            if e!=P(x,y): k=pcbnew.PCB_TRACK(b); k.SetStart(e); k.SetEnd(P(x,y)); k.SetLayer(l); k.SetWidth(FromMM(TW)); k.SetNet(NI[us[n]]); b.Add(k)
have=set()
for s in list(b.GetTracks()):   # tie bottom tracks to the lead itself (pad centre)
    if s.GetClass()=='PCB_VIA' or s.GetLayer()!=B_Cu: continue
    for e in (s.GetStart(),s.GetEnd()):
        for m in b.GetFootprints():
            for p in m.Pads():
                if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH and p.GetNetCode()==s.GetNetCode() and p.HitTest(e) and p.GetPosition()!=e and (e.x,e.y) not in have:
                    have.add((e.x,e.y)); k=pcbnew.PCB_TRACK(b); k.SetStart(e); k.SetEnd(p.GetPosition()); k.SetLayer(B_Cu); k.SetWidth(s.GetWidth()); k.SetNet(s.GetNet()); b.Add(k)
def zone(n,layer,pts,pr,clr,solid=True,name=''):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(NI[n]); o=z.Outline(); o.NewOutline()
    for x,y in pts: o.Append(P(x,y))
    z.SetAssignedPriority(pr); z.SetLocalClearance(FromMM(clr)); z.SetMinThickness(FromMM(.5)); z.SetZoneName(name or n.strip('/'))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(FromMM(.5)); z.SetThermalReliefSpokeWidth(FromMM(.8))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z); return z
for n,p in Z: zone(n,B_Cu,p,10,.5)   # 1 mm to other nets comes from the .kicad_dru rules
e=1.05; full=[(e,e),(W-e,e),(W-e,H-e),(e,H-e)]
zone('GND',B_Cu,full,0,.5,False,'GND_B'); zone('GND',F_Cu,full,0,.5,False,'GND_F')
import math
for m in b.GetFootprints():   # leads are not soldered on top: keep the top pour off every lead hole
    for p in m.Pads():
        if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH:
            k=pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetLayer(F_Cu); k.SetDoNotAllowZoneFills(True)
            for f in (k.SetDoNotAllowTracks,k.SetDoNotAllowVias,k.SetDoNotAllowPads,k.SetDoNotAllowFootprints): f(False)
            bat=p.GetNetname() in('/BAT_L','/BAT_M','/SW_L','/SW_M'); R=pcbnew.ToMM(p.GetDrillSize().x)/2+(1.05 if bat else .55); c=p.GetPosition(); o=k.Outline(); o.NewOutline()
            for i in range(24): o.Append(VECTOR2I(c.x+FromMM(R*math.cos(i*math.pi/12)),c.y+FromMM(R*math.sin(i*math.pi/12))))
            k.SetZoneName('lead_'+m.GetReference()); b.Add(k)
r=1.0
def edge(s): s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(.1)); b.Add(s)
for a,c in [((r,0),(W-r,0)),((W,r),(W,H-r)),((W-r,H),(r,H)),((0,H-r),(0,r))]:
    s=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*c)); edge(s)
k=r*(1-2**-.5)
for a,m,c in [((0,r),(k,k),(r,0)),((W-r,0),(W-k,k),(W,r)),((W,H-r),(W-k,H-k),(W-r,H)),((r,H),(k,H-k),(0,H-r))]:
    s=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*a),P(*m),P(*c)); edge(s)
# ---- silkscreen: references beside parts where free, otherwise under the body; pin names at connectors
mm=pcbnew.ToMM
def box(bb,g=0): return (mm(bb.GetLeft())-OX-g,mm(bb.GetTop())-OY-g,mm(bb.GetRight())-OX+g,mm(bb.GetBottom())-OY+g)
hit=lambda a,c:a[0]<c[2] and c[0]<a[2] and a[1]<c[3] and c[1]<a[3]
top=[];bot=[]; body={}
for m in b.GetFootprints():
    for p in m.Pads():
        bx=box(p.GetBoundingBox(),.15)
        if p.GetDrillSize().x: bot.append(bx)
        else: top.append(bx)
        if p.GetDrillSize().x: d=mm(p.GetDrillSize().x)/2+.2; c=p.GetPosition(); x,y=mm(c.x)-OX,mm(c.y)-OY; top.append((x-d,y-d,x+d,y+d))
    c=m.GetCourtyard(F_Cu) if 0 else None
    xs=[box(g.GetBoundingBox(),.1) for g in m.GraphicalItems() if g.GetClass()!='PCB_TEXT' and g.GetLayer() in(pcbnew.F_SilkS,pcbnew.F_Fab)]
    if xs: body[m.GetReference()]=(min(a[0] for a in xs),min(a[1] for a in xs),max(a[2] for a in xs),max(a[3] for a in xs))
    for g in m.GraphicalItems():
        if g.GetClass()=='PCB_TEXT' and g.GetLayer()==pcbnew.F_SilkS: top.append(box(g.GetBoundingBox(),.1))
for v in b.GetTracks():
    if v.GetClass()=='PCB_VIA': x,y=mm(v.GetPosition().x)-OX,mm(v.GetPosition().y)-OY; top.append((x-1,y-1,x+1,y+1)); bot.append((x-1,y-1,x+1,y+1))
def style(t,sz): t.SetTextSize(VECTOR2I(FromMM(sz),FromMM(sz))); t.SetTextThickness(FromMM(.15))
inside=lambda a:a[0]>.4 and a[1]>.4 and a[2]<W-.4 and a[3]<H-.4
def label(txt,cands,layer,sz=.9):
    t=pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(layer); style(t,sz); obs=top+list(body.values()) if layer==pcbnew.F_SilkS else bot
    if layer==pcbnew.B_SilkS: t.SetMirrored(True)
    for x,y,a in cands:
        t.SetPosition(P(x,y)); t.SetTextAngleDegrees(a); bx=box(t.GetBoundingBox(),.05)
        if inside(bx) and not any(hit(bx,o) for o in obs): (top if layer==pcbnew.F_SilkS else bot).append(bx); b.Add(t); return True
    print('no room for label',txt); return False
pinname={'J1':{'1':'BAT_M+','2':'BAT_L+','3':'GND'},'J2':{'1':'+12V','2':'SW_L','3':'SW_M'},'J3':{'1':'NO','2':'R+','3':'C','4':'R-'},'J4':{'1':'BTN','2':'KILL','3':'GND'}}
for r,d in pinname.items():
    m=b.FindFootprintByReference(r)
    if r=='J4':
        c=m.FindPadByNumber('2').GetPosition(); x,y=mm(c.x)-OX,mm(c.y)-OY; cs=[(x+dx/4,y-dy/4,0) for dy in range(8,50) for dx in sorted(range(-10,11),key=abs)]
        label('GND KILL BTN',cs,pcbnew.B_SilkS,.8); label('BTN KILL GND',cs,pcbnew.F_SilkS,.8); continue
    for p in m.Pads():
        c=p.GetPosition(); x,y=mm(c.x)-OX,mm(c.y)-OY; n=d[p.GetNumber()]
        label(n,[(x+dx,y+dy,a) for a in((90,) if r in('J3','J4') else (0,90)) for dy in((-2.35,-2.6) if r in('J1','J2') else (2.3,2.6,3,3.4,3.8,-2.3,-2.6,-3,-3.4,-3.8)) for dx in(0,.3,-.3)],pcbnew.B_SilkS,.9 if r!='J3' else .8)
        if r=='J4': label(n,[(x+dx,y-dy,90) for dy in(3.2,3.5,3.8,4.2,4.6) for dx in(0,.3,-.3,.6,-.6)],pcbnew.F_SilkS,.8)
for m in sorted(b.GetFootprints(),key=lambda m:-len(list(m.Pads()))):
    r=m.GetReference(); t=m.Reference(); style(t,.8); t.SetKeepUpright(True)
    if r[0]=='H': t.SetLayer(pcbnew.F_Fab); continue
    x0,y0,x1,y1=body[r]; cx,cy=(x0+x1)/2,(y0+y1)/2; ok=False; n=len(r)*.36+.25
    oth=[v for k,v in body.items() if k!=r]
    c=[]
    for o in(0,.2,.5,.9,1.4):
        for sh in(0,.5,-.5,1,-1,1.6,-1.6)+((4,-4,6,-6,8,-8,10,-10) if r in('J1','J2') else ()): c+=[(cx+sh,y0-.65-o,0),(cx+sh,y1+.65+o,0),(x0-.65-o,cy+sh,90),(x1+.65+o,cy+sh,90),(x0-n-o,cy+sh,0),(x1+n+o,cy+sh,0)]
    for o in(0,.5,.9,1.4):
        for sh in(2.3,-2.3,3,-3): c+=[(cx+sh,y0-.65-o,0),(cx+sh,y1+.65+o,0),(x0-.65-o,cy+sh,90),(x1+.65+o,cy+sh,90)]
    for x,y,a in c:
        t.SetPosition(P(x,y)); t.SetTextAngleDegrees(a); bx=box(t.GetBoundingBox(),.02)
        if inside(bx) and not any(hit(bx,o) for o in top+oth): top.append(bx); ok=True; break
    if not ok: t.SetPosition(P(cx,cy)); t.SetTextAngleDegrees(0); print('ref under body:',r)
label('POWER LATCH r1',[(x/2,y/2,0) for y in range(int(2*H)-4,40,-1) for x in range(16,int(2*W)-16)],pcbnew.B_SilkS,1.0)
out=ROOT+'/power_latch.kicad_pcb'; pcbnew.SaveBoard(out,b)
import subprocess,tempfile   # pcbnew's filler ignores .kicad_dru, kicad-cli applies it
subprocess.run([os.path.expanduser('~/.apps/kicad-mcp/bin/kicad-cli'),'pcb','drc','--refill-zones','--save-board','-o',os.path.join(tempfile.gettempdir(),'power_latch_fill.rpt'),out],check=True,stdout=subprocess.DEVNULL)
b=pcbnew.LoadBoard(out)
for z in b.Zones():   # bare power copper: solder a 1.5 mm2 wire along it (see README)
    if z.GetIsRuleArea() or z.GetNetname() not in('/BAT_L','/BAT_M','/SW_L','/SW_M'): continue
    f=pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(B_Cu)); f.Deflate(FromMM(.4),pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,FromMM(.01))
    for t in b.GetDrawings():   # keep mask under the pin names
        if t.GetClass()=='PCB_TEXT' and t.GetLayer()==pcbnew.B_SilkS:
            x0,y0,x1,y1=box(t.GetBoundingBox(),.25); h=pcbnew.SHAPE_POLY_SET(); h.NewOutline()
            for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1)): h.Append(P(x,y))
            f.BooleanSubtract(h)
    f.Fracture()
    for i in range(f.OutlineCount()):
        q=pcbnew.SHAPE_POLY_SET(f.Outline(i)); g=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_POLY); g.SetPolyShape(q); g.SetFilled(True); g.SetWidth(0); g.SetLayer(pcbnew.B_Mask); b.Add(g)
pcbnew.SaveBoard(out,b); print('tracks',len(b.GetTracks()),'zones',len(b.Zones()))
