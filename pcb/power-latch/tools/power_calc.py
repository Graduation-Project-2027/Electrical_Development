"""Current check of the FILLED bottom copper in power_latch.kicad_pcb: narrowest neck (widest-path), DC resistance (sheet solve), IPC-2221 rise.
uv run --no-project --with numpy,scipy python tools/power_calc.py"""
import os,math,heapq,numpy as np
from scipy.ndimage import distance_transform_edt as edt
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'floorplan.py')).read())
F,_,_=floorplan(59,56); g=.1; NX,NY=600,300
import re
t=open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'power_latch.kicad_pcb')).read(); Z={}
for z in re.split(r'\n\t\(zone\b',t)[1:]:
    n=re.search(r'\(net (?:\d+ )?"([^"]*)"',z); n=n or re.search(r'\(net_name "([^"]*)"',z)
    for f in z.split('(filled_polygon')[1:]: Z.setdefault(n[1],[]).append([(float(a)-100,float(b)-60) for a,b in re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',f)])
X,Y=np.meshgrid((np.arange(NX)+.5)*g,(np.arange(NY)+.5)*g)
def poly(p):
    c=np.zeros_like(X,bool); j=len(p)-1
    for i in range(len(p)):
        (xi,yi),(xj,yj)=p[i],p[j]
        if yi!=yj: c^=((yi>Y)!=(yj>Y))&(X<(xj-xi)*(Y-yi)/(yj-yi)+xi)
        j=i
    return c
def pin(r,i): x,y,_=F[r]; return x-(7.5 if r[0]=='J' else 2.54)*(i-1),y      # all rotated 180
circ=lambda x,y,r:np.hypot(X-x,Y-y)<r
capsule=lambda x,y:np.hypot(X-x,np.maximum(0,abs(Y-y)-.6))<.9
PATH={'/BAT_L':(('J1',2),('Q1',3)),'/SW_L':(('Q1',2),('J2',2)),'/BAT_M':(('J1',1),('Q2',3)),'/SW_M':(('Q2',2),('J2',3))}
rise=lambda I,w,t:(I/(.048*((w/.0254)*(t/.0254))**.725))**(1/.44)
need=lambda I,dT,t:((I/(.048*dT**.44))**(1/.725))*.0254/(t/.0254)
RHO=1.72e-5*1.2  # ohm mm, copper at ~70 C
print('Net     neck mm  R mOhm(1oz) | rise above ambient, C (1 oz / 2 oz)            | drop mV, loss W at 6.7 A')
# Converter input current for its full 12 V, 15 A output: 12/Vbat*15
print('Converter input at full output: '+', '.join(f'{v} V: {12/v*15:.1f} A ideal, {12/v*15/.9:.1f} A at 90 % efficiency' for v in(42,36,30)))
for n,(a,b) in PATH.items():
    c=np.any([poly(p) for p in Z[n]],axis=0); pa,pb=pin(*a),pin(*b)
    for r,p in((a,pa),(b,pb)): c|=circ(*p,1.5) if r[0][0]=='J' else capsule(*p)
    d=edt(c)*g; ix=lambda p:(int(p[1]/g),int(p[0]/g)); src=circ(*pa,1.0)&c; dst=circ(*pb,1.0)&c
    best=np.zeros_like(d); q=[]
    for y,x in zip(*np.where(src)): best[y,x]=9; heapq.heappush(q,(-9,y,x))
    while q:
        w,y,x=heapq.heappop(q); w=-w
        if dst[y,x]: break
        if w<best[y,x]: continue
        for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
            u,v=y+dy,x+dx
            if 0<=u<NY and 0<=v<NX and c[u,v]:
                # inside the solder fillet around a lead the joint itself carries the current
                near=min(math.hypot((v+.5)*g-p[0],(u+.5)*g-p[1]) for p in(pa,pb))<1.6
                k=min(w,9 if near else d[u,v])
                if k>best[u,v]: best[u,v]=k; heapq.heappush(q,(-k,u,v))
    neck=2*w
    la=circ(*pa,.75)&c; lb=circ(*pb,.75 if b[0][0]=='J' else .5)&c; la=la if a[0][0]=='J' else circ(*pa,.5)&c
    idx=-np.ones(c.shape,int); free=c&~la&~lb; idx[free]=np.arange(free.sum()); N=free.sum(); R=[];C=[];D=[];B=np.zeros(N); diag=np.zeros(N)
    for ax,sh in((0,1),(0,-1),(1,1),(1,-1)):
        nb=np.roll(c,sh,ax); ni=np.roll(idx,sh,ax); na=np.roll(la,sh,ax)
        m=free&nb; i=idx[m]; np.add.at(diag,i,1); j=ni[m]; k=j>=0; R+=list(i[k]);C+=list(j[k]);D+=[-1]*k.sum(); np.add.at(B,i[na[m]],1)
    U=np.zeros(c.shape); U[la]=1; U[free]=spsolve(coo_matrix((D+list(diag),(R+list(range(N)),C+list(range(N)))),shape=(N,N)).tocsr(),B)
    I=sum((1-U[free&np.roll(la,sh,ax)]).sum() for ax,sh in((0,1),(0,-1),(1,1),(1,-1))); sq=1/I; r=RHO/.035*sq
    amps=(4.3,5,6.7,10); print(f'{n[1:]:6} {neck:6.1f}   {r*1e3:6.2f}      | '+'  '.join(f'{A}A: {rise(A,neck,.035):5.1f}/{rise(A,neck,.07):4.1f}' for A in amps)+f' | {6.7*r*1e3:5.1f} mV {6.7**2*r:5.2f} W')
print('IPC-2221 external width for 20 C rise, 1 oz: '+', '.join(f'{A} A -> {need(A,20,.035):.1f} mm' for A in(4.3,5,6.7,10)))
for w in(.5,): print(f'Signal track {w} mm, 1 oz: {.048*10**.44*((w/.0254)*(.035/.0254))**.725:.1f} A for 10 C rise')
print('\nMOSFET SUP75P05-08: 8 mOhm max at 25 C, 14 mOhm max at 125 C (used here); rise without heatsink at 62.5 C/W'); 
for A in(1.5,4.3,5,6.7,10): print(f'  {A:4} A: {A*A*.014:5.2f} W, {A*A*.014*62.5:4.0f} C')
