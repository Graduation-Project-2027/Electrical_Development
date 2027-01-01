"""ngspice check of the latch. Run with kicad-python (uses KiCad's bundled libngspice). Args: output-csv-prefix
Add "kill" as the only argument to check how long KILL must be held with light loads.
Generic device models, MOSFETs set to the SUP75P05-08 (8 mOhm, 8.5 nF, typical threshold 2 V); converter inputs modelled as 470 uF plus a resistor. Schmitt thresholds are the CD40106B typicals at 10 V."""
import ctypes as C,glob,os,sys
def find():
    m=open('/proc/self/maps').read(); roots={l.split()[-1].split('/shared/')[0] for l in m.splitlines() if '/shared/' in l}|set(glob.glob('/tmp/.mount_kicad*'))
    return [p for r in roots for p in glob.glob(r+'/shared/lib/libngspice.so.0')][0]
ng=C.CDLL(find()); log=[]
SC=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int,C.c_void_p); EX=C.CFUNCTYPE(C.c_int,C.c_int,C.c_bool,C.c_bool,C.c_int,C.c_void_p)
cb=SC(lambda s,i,u:(log.append(s.decode()),0)[1]); ex=EX(lambda *a:0); ng.ngSpice_Init(cb,cb,ex,None,None,None,None)
class CX(C.Structure): _fields_=[('r',C.c_double),('i',C.c_double)]
class VI(C.Structure): _fields_=[('name',C.c_char_p),('type',C.c_int),('flags',C.c_short),('re',C.POINTER(C.c_double)),('cx',C.POINTER(CX)),('n',C.c_int)]
ng.ngGet_Vec_Info.restype=C.POINTER(VI)
def vec(n): v=ng.ngGet_Vec_Info(n.encode())[0]; return [v.re[i] for i in range(v.n)]
def sw(bat,out,g,n,q,rl): return f"""
R1{q} {bat} {n} 470k
R2{q} {n} drv 470k
D2{q} {g} {n} d4148
Q3{q} {bat} {n} {g} q3904
D3{q} {g} {bat} z11
C2{q} {bat} {g} 1.01u
C3{q} {g} {out} 23.5n
M1{q} {out} {g} {bat} {bat} pm
Cg{q} {bat} {g} 8.5n
CL{q} {out} 0 470u
RL{q} {out} 0 {rl}
"""
def run(vb,vp=5.9,vn=3.9,tmax=27,hold=(4,16),rl=30,kill=(23,.1)):
    vt,vh=(vp+vn)/2,(vp-vn)/2
    inv=lambda k,i,o:f"SL{k} {o} 0 {i} 0 lo\nSH{k} vstb {o} vstb {i} hi\nCO{k} {o} 0 2n\n"
    net=f"""* latch
Vb batt 0 PWL(0 0 1m {vb})
VL batt batl 0
VM batt batm 0
{sw('batl','swl','g1','n1','a',rl)}{sw('batm','swm','g2','n2','b',1000)}
D6 gx swl z15
R5 gx gdrv 220k
D10 set gy d4148
R13 gy gdrv 100k
R6 gdrv 0 1meg
C6 gdrv 0 330n
D7 0 gdrv z11
M5 drv gdrv 0 0 nm
M6 gdrv killg 0 0 nb
M7 gdrv force 0 0 nm
R7 kill killg 1k
R8 killg 0 100k
R9 batl vstb 33k
D8 0 vstb z10
C7 vstb 0 4.7u
R10 vstb swn 100k
C9 vstb swn 330n
R11 swn btn 1k
S1 btn 0 ctl 0 pb
{inv('A','swn','press')}{inv('B','tmr','fb')}{inv('C','fb','force')}
C10 press set 2.2u
R12 set 0 470k
D9 0 set d4148
R14 press tmr 1meg
D11 tmr press d4148
C11 tmr 0 9.4u
Vc ctl 0 PWL(0 0 1 0 1.001 1 1.15 1 1.151 0 {hold[0]} 0 {hold[0]+.001} 1 {hold[1]} 1 {hold[1]+.001} 0 19 0 19.001 1 19.15 1 19.151 0)
Vk kill 0 PWL(0 0 {kill[0]} 0 {kill[0]+.001} 3.3 {kill[0]+kill[1]} 3.3 {kill[0]+kill[1]+.001} 0)
.model d4148 D(Is=2.5n N=1.75 Rs=.6 Cjo=4p BV=100)
.model z10 D(Is=1n N=1.5 Rs=10 BV=10 IBV=100u)
.model z11 D(Is=1n N=1.5 Rs=10 BV=11 IBV=100u)
.model z15 D(Is=1n N=1.5 Rs=10 BV=15 IBV=100u)
.model q3904 NPN(Is=6.7f Bf=200 Vaf=74 Ikf=66m Rb=10 Cje=4.5p Cjc=3.6p Tf=300p)
.model pm PMOS(Level=1 Vto=-2 Kp=90 Rd=.007)
.model nm NMOS(Level=1 Vto=1.8 Kp=.25 Rd=2)
.model nb NMOS(Level=1 Vto=1.1 Kp=.3 Rd=2)
.model pb SW(Vt=.5 Vh=0 Ron=.1 Roff=1G)
.model lo SW(Vt={vt} Vh={vh} Ron=400 Roff=1G)
.model hi SW(Vt={10.0-vt} Vh={vh} Ron=400 Roff=1G)
.options reltol=3e-3 abstol=10n vntol=100u
.tran 2m {tmax} 0 4m uic
.end""".split('\n')
    a=(C.c_char_p*(len(net)+1))(*[l.encode() for l in net],None); ng.ngSpice_Circ(a); ng.ngSpice_Command(b'run')
    t=vec('time'); d={k:vec(k) for k in('swl','swm','vstb','gdrv','press','tmr','ctl','kill','g1','batl')}; d['iq']=[-x for x in vec('vb#branch')]; d['il']=vec('vl#branch'); return t,d
def cross(t,y,lv,up,t0,t1):
    for i in range(1,len(t)):
        if t0<=t[i]<=t1 and ((y[i-1]<lv<=y[i]) if up else (y[i-1]>=lv>y[i])): return t[i]
at=lambda t,y,x:min(zip(t,y),key=lambda p:abs(p[0]-x))[1]
if sys.argv[1:2]==['kill']:   # one process per case: ngspice is single-threaded
    import subprocess
    if len(sys.argv)<4:
        ps=[(rl,ms,subprocess.Popen([sys.executable,__file__,'kill',str(rl),str(ms)],stdout=subprocess.PIPE,text=True)) for rl in(25,360,1e6) for ms in(2,30,100,500)]
        for rl,ms,p in ps: print(f'{36/rl:5.2f} A load, KILL {ms:3} ms:',p.communicate()[0].strip().splitlines()[-1])
    else:
        rl,ms=float(sys.argv[2]),float(sys.argv[3]); t,d=run(36,tmax=4,hold=(8,9),rl=rl,kill=(2,ms/1e3)); print('off' if at(t,d['gdrv'],3.9)<1 else 'TURNS BACK ON')
    sys.exit()
for vb,vp,vn,hold in((30,5.9,3.9,(4,16)),(36,5.9,3.9,(4,16)),(42,5.9,3.9,(4,16)),(36,4.6,2.5,(4,16)),(36,7.1,5.2,(4,17))):
    t,d=run(vb,vp,vn,hold=hold); s=d['swl']
    if len(t)<100: print('\n'.join(log[-15:])); sys.exit(1)
    if os.environ.get('DBG'): print(len(t),t[-1],[(x,*(round(at(t,d[k],x),2) for k in('swl','g1','vstb','gdrv','press','tmr'))) for x in(.5,.9,1.05,1.2,2,4.1,8,11,13,15,17,19.2,20,23.05,24)],log[-6:])
    on=cross(t,s,.9*vb,1,1,3); st=cross(t,s,.1*vb,1,1,3); off=cross(t,s,.9*vb,0,hold[0],hold[1]+.5); on2=cross(t,s,.9*vb,1,19,22); k=cross(t,s,.9*vb,0,22.9,25)
    pk=max(i for x,i in zip(t,d['il']) if x<3)
    f=lambda x:'none' if x is None else f'{x:.3f}'
    print(f"{vb} V, VT+ {vp}: before tap SW_L={at(t,s,.9):.2f} VSTB={at(t,d['vstb'],.9):.2f} standby {1e3*at(t,d['iq'],.9):.2f} mA | tap: ramp 10-90% {f(on and st and on-st)} s, on {f(on and on-1)} s after press, peak input {pk:.2f} A, settled {at(t,s,3.5):.2f} V | hold: off after {f(off and off-hold[0])} s, at release+1s {at(t,s,hold[1]+1):.2f} V | tap2 on at {f(on2)} | KILL off after {f(k and k-23)} s, at 26.5 s {at(t,s,26.5):.2f} V")
    if vp==5.9 and vb==36 and len(sys.argv)>1:
        for nm,lo,hi,dt in(('full',0,27,.05),('ramp',.99,1.25,.0005)):
            with open(f'{sys.argv[1]}_{nm}.csv','w') as o:
                o.write('t,swl,swm,btn,tmr,gdrv,kill,il,vsg\n'); nx=lo
                for i,x in enumerate(t):
                    if lo<=x<=hi and x>=nx: o.write(','.join(f'{z:.4f}' for z in(x,s[i],d['swm'][i],d['ctl'][i],d['tmr'][i],d['gdrv'][i],d['kill'][i],d['il'][i],d['batl'][i]-d['g1'][i]))+'\n'); nx=x+dt
