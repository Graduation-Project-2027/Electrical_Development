"""Netlist + footprints -> layout.cpp input. Run with kicad-python. Args: netlist out W H"""
import re,sys,os,pcbnew
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB=os.path.expanduser('~/.apps/kicad-mcp/libs/footprints')
net,out,W,H=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
t=open(net).read(); comps={}
for c in re.split(r'\n\t\t\(comp\b',t[:t.index('(libparts')])[1:]:
    comps[re.search(r'\(ref "([^"]+)"',c)[1]]=re.search(r'\(footprint "([^"]+)"',c)[1]
pn={}
for n in re.split(r'\n\t\t\(net\b',t[t.index('(nets'):])[1:]:
    nm=re.search(r'\(name "([^"]*)"',n)[1]
    for a,b in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',n): pn[a,b]=nm
exec(open(ROOT+'/tools/floorplan.py').read())
F,Z,V=floorplan(W,H); mm=pcbnew.ToMM
with open(out,'w') as o:
    o.write(f'BOARD {W} {H}\n')
    for r,fp in comps.items():
        l,n=fp.split(':'); f=pcbnew.FootprintLoad(f'{ROOT}/{l}.pretty' if l=='power_latch' else f'{LIB}/{l}.pretty',n)
        x,y,rot=F.get(r,(0,0,0)); f.BuildCourtyardCaches() if hasattr(f,'BuildCourtyardCaches') else None
        if n.endswith('_Heatsink'): cr=[(-2.71,-3.4,7.79,1.5),(-5.21,-9.75,10.29,.75)]
        elif n.startswith('Mounting'): cr=[(-3.2,-3.2,3.2,3.2)]
        else:
            b=f.GetCourtyard(pcbnew.F_CrtYd).BBox(); cr=[(mm(b.GetLeft()),mm(b.GetTop()),mm(b.GetRight()),mm(b.GetBottom()))]
        o.write(f'PART {r} {int(r in F)} {x} {y} {rot} {len(cr)} '+' '.join('%.3f'%v for c in cr for v in c)+f' {len(list(f.Pads()))}\n')
        for p in f.Pads():
            q=p.GetPosition(); s=p.GetSize(); d=mm(p.GetDrillSize().x); np=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
            w,h=(6.4,6.4) if np else (mm(s.x),mm(s.y)); w,h=(h,w) if round(p.GetOrientationDegrees())%180 else (w,h)
            o.write(f' {p.GetNumber() or "0"} {(pn.get((r,p.GetNumber())) or "-").replace(" ","_")} {2 if np else 1 if d else 0} {mm(q.x):.4f} {mm(q.y):.4f} {w:.3f} {h:.3f} {d}\n')
    for i,(n,x,y) in enumerate(V): o.write(f'PART V{i} 1 {x} {y} 0 1 -1 -1 1 1 2\n 1 {n} 0 0 0 2 2 0\n 1 {n} 1 0 0 2 2 0.9\n')
    a,b,c,d=TOPGND; o.write(f'PART Z0 1 {(a+c)/2} {(b+d)/2} 0 1 {(a-c)/2} {(b-d)/2} {(c-a)/2} {(d-b)/2} 1\n 1 GND 0 0 0 {c-a} {d-b} 0\n')
    for n,p in Z: o.write(f'ZONE {n} {len(p)} '+' '.join(f'{a} {b}' for a,b in p)+'\n')
