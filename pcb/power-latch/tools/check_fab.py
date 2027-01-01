"""Check the exported fabrication files themselves, not the KiCad board. Args: gerber folder, or a fab zip.
Run with kicad-python (reads the board for pad and via positions). Exits 1 on any failure."""
import json,os,re,sys,tempfile,zipfile,pcbnew
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D=sys.argv[1]
if D.endswith('.zip'): z=zipfile.ZipFile(D); D=tempfile.mkdtemp(); z.extractall(D)
mm=pcbnew.ToMM; b=pcbnew.LoadBoard(ROOT+'/power_latch.kicad_pcb'); bad=[]
def ok(c,t): print('ok  ' if c else 'FAIL',t); c or bad.append(t)
def layer(n):   # flashes, and dark/clear regions in file order
    t=open(f'{D}/power_latch-{n}.gbr').read(); k=10**int(re.search(r'%FSLAX\d(\d)',t)[1]); x=y=0; fl=[]; reg=[]; cur=None; dark=True
    for l in t.splitlines():
        if l.startswith('%LP'): dark=l[3]=='D'
        elif l=='G36*': cur=[]
        elif l=='G37*': reg.append((dark,cur)); cur=None
        m=re.match(r'(?:G0[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:[IJ]-?\d+)*D0([123])\*',l)
        if not m: continue
        x=int(m[1])/k if m[1] else x; y=int(m[2])/k if m[2] else y
        if cur is not None:
            if m[3]=='2' and cur: reg.append((dark,cur)); cur=[]
            cur.append((x,-y))
        elif m[3]=='3': fl.append((x,-y))
    return fl,reg
at=lambda fl,p:any(abs(p[0]-x)<.01 and abs(p[1]-y)<.01 for x,y in fl)
L={n:layer(n)[0] for n in('F_Cu','B_Cu','F_Mask','B_Mask')}
xy=lambda o:(mm(o.GetPosition().x),mm(o.GetPosition().y))
V=[xy(v) for v in b.GetTracks() if v.GetClass()=='PCB_VIA']
for n in L: ok(all(at(L[n],p) for p in V),f'{len(V)} wire-vias bare or copper on {n}')
T=[(f.GetReference()+'.'+p.GetNumber(),xy(p)) for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH]
S=[(f.GetReference()+'.'+p.GetNumber(),xy(p)) for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD]
for n in('F_Cu','F_Mask'): m=[r for r,p in S if not at(L[n],p)]; ok(not m,f'{len(S)} SMD pads present on {n} {m}')
for n in('B_Cu','B_Mask'): m=[r for r,p in T if not at(L[n],p)]; ok(not m,f'{len(T)} leads have a pad on {n} {m}')
for n in('F_Cu','F_Mask'): m=[r for r,p in T if at(L[n],p)]; ok(not m,f'no lead has a pad on {n} {m}')
e=b.GetBoardEdgesBoundingBox(); E=[mm(v) for v in(e.GetLeft(),e.GetTop(),e.GetRight(),e.GetBottom())]; E=[E[0]+.05,E[1]+.05,E[2]-.05,E[3]-.05]   # minus half the outline width
m=[]   # KiCad's DRC skips through-hole pads in its copper-to-edge test
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH:
            q=p.GetBoundingBox(); g=min(mm(q.GetLeft())-E[0],mm(q.GetTop())-E[1],E[2]-mm(q.GetRight()),E[3]-mm(q.GetBottom()))
            if g<.999: m.append(f'{f.GetReference()}.{p.GetNumber()} {g:.2f}')
ok(not m,f'every pad is at least 1 mm from the board edge {m}')
d=open(f'{D}/power_latch.drl').read(); holes=[tuple(float(v) for v in h) for h in re.findall(r'^X(-?[\d.]+)Y(-?[\d.]+)',d,re.M)]
nh=len(V)+len(T)+sum(1 for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH)
ok(len(holes)==nh,f'{len(holes)} holes drilled, {nh} expected'); ok(not re.search(r'(?<!Non)Plated|,PTH',d),'no hole marked plated')
p=json.load(open(ROOT+'/power_latch.kicad_pro')); r=p['board']['design_settings']['rules']
ok(r['min_clearance']==.5 and r['min_track_width']==.5 and r['min_through_hole_diameter']==.6 and r['min_copper_edge_clearance']==1,'fab limits are in the KiCad project')
ok(any(c['name']=='Battery' for c in p['net_settings']['classes']) and len(p['net_settings']['netclass_patterns'])==4,'Battery net class is in the KiCad project')
sys.exit(bool(bad))
