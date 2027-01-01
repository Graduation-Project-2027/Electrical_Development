"""Generate power_latch.kicad_sch from the circuit in power_latch.pdf."""
import re, math, uuid, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB=os.path.expanduser('~/.apps/kicad-mcp/libs/symbols')
NS=uuid.UUID('5b1f0c52-7d0e-4c55-9a53-0d6f1c1e7a10'); _n=[0]
def uid():
    _n[0]+=1; return str(uuid.uuid5(NS,str(_n[0])))
ROOT_UUID=str(uuid.uuid5(NS,'root'))
TOK=re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')
def parse(t):
    st=[[]]
    for m in TOK.finditer(t):
        k=m.group()
        if k=='(': st.append([])
        elif k==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(k)
    return st[0][0]
def dump(x,d=1):
    if isinstance(x,str): return x
    if any(isinstance(i,list) for i in x) and len(x)>3:
        return '('+' '.join(i for i in x if isinstance(i,str))+''.join('\n'+'\t'*(d+1)+dump(i,d+1) for i in x if isinstance(i,list))+'\n'+'\t'*d+')'
    return '('+' '.join(dump(i,d+1) for i in x)+')'
q=lambda s:'"'+str(s).replace('"','\\"')+'"'
libs={}; pins={}
def load(lid):
    if lid in libs: return
    l,n=lid.split(':')
    def sym(name):
        r=parse(open(f'{LIB}/{l}.kicad_symdir/{name}.kicad_sym').read())
        return [i for i in r if isinstance(i,list) and i[0]=='symbol'][0]
    s=sym(n); ext=[i for i in s if isinstance(i,list) and i[0]=='extends']
    if ext:
        pn=ext[0][1].strip('"'); par=sym(pn); props={i[1]:i for i in s if isinstance(i,list) and i[0]=='property'}
        out=[]
        for i in par:
            if isinstance(i,list) and i[0]=='property' and i[1] in props: i=props.pop(i[1])
            elif isinstance(i,list) and i[0]=='symbol': i=[i[0],i[1].replace(pn,n,1)]+i[2:]
            out.append(i)
        s=out[:2]+list(props.values())+out[2:]
    s[1]=q(lid); libs[lid]=s; pins[lid]={}
    for sub in s:
        if isinstance(sub,list) and sub[0]=='symbol':
            unit=int(sub[1].strip('"').rsplit('_',2)[1]); body=int(sub[1].strip('"').rsplit('_',1)[1])
            if body>1: continue
            for p in sub:
                if isinstance(p,list) and p[0]=='pin':
                    at=[i for i in p if isinstance(i,list) and i[0]=='at'][0]; num=[i for i in p if isinstance(i,list) and i[0]=='number'][0][1].strip('"')
                    pins[lid][num]=(unit,float(at[1]),float(at[2]))
body=[]; wires=[]; pinpts=[]; pwr=[0,0]
g=lambda v:round(round(v/1.27)*1.27,4)
class Part:
    def __init__(s,lid,ref,val,x,y,rot=0,mir='',fp='',unit=1,rp=None,vp=None,extra=None,hide_val=False):
        load(lid); x,y=g(x),g(y); s.x,s.y=x,y; s.p={}
        a=math.radians(rot)
        for n,(u,px,py) in pins[lid].items():
            if u not in (0,unit): continue
            X,Y=px,-py; X,Y=X*math.cos(a)+Y*math.sin(a),-X*math.sin(a)+Y*math.cos(a)
            if mir=='x': Y=-Y
            if mir=='y': X=-X
            s.p[n]=(round(x+X,4),round(y+Y,4)); pinpts.append(s.p[n])
        power=lid.startswith('power:'); ta=90 if rot in(90,270) else 0
        rp=rp or (2.54,-1.27); vp=vp or (2.54,1.27)
        def prop(n,v,dx,dy,hide=False,just='left'):
            j=f' (justify {just})' if just else ''
            return f'(property {q(n)} {q(v)} (at {g(x+dx)} {g(y+dy)} {ta}){" (hide yes)" if hide else ""} (effects (font (size 1.27 1.27)){j}))'
        jr='left' if rp[0]>0 else None; jv='left' if vp[0]>0 else None
        t=f'(symbol (lib_id {q(lid)}) (at {x} {y} {rot}){f" (mirror {mir})" if mir else ""} (unit {unit}) (exclude_from_sim no) (in_bom {"no" if power else "yes"}) (on_board yes) (dnp no) (uuid "{uid()}")\n\t\t'
        t+=prop('Reference',ref,*rp,hide=power,just=jr)+prop('Value',val,*vp,hide=hide_val,just=jv)+prop('Footprint',fp,0,0,True,None)
        if val in STORE: extra=dict(extra or {},Store=M+STORE[val])
        for k,v in (extra or {}).items(): t+=prop(k,v,0,0,True,None)
        for n in pins[lid]: t+=f'(pin {q(n)} (uuid "{uid()}"))'
        t+=f'(instances (project "power_latch" (path "/{ROOT_UUID}" (reference {q(ref)}) (unit {unit})))))'
        body.append(t)
    def __getitem__(s,n): return s.p[str(n)]
def W(*pts):
    pts=[(round(a,4),round(b,4)) for a,b in pts]
    for a,b in zip(pts,pts[1:]):
        if a==b: continue
        if a[0]!=b[0] and a[1]!=b[1]:
            c=(b[0],a[1]); W(a,c); W(c,b); continue
        wires.append((a,b))
def L(t,p,rot=0):
    body.append(f'(label {q(t)} (at {p[0]} {p[1]} {rot}) (effects (font (size 1.27 1.27)) (justify {"right" if rot in(180,270) else "left"} bottom)) (uuid "{uid()}"))')
def GND(p):
    pwr[0]+=1; Part('power:GND',f'#PWR{pwr[0]:02}','GND',p[0],p[1],rp=(0,6.35),vp=(0,3.81))
def P12(p):
    pwr[0]+=1; Part('power:+12V',f'#PWR{pwr[0]:02}','+12V',p[0],p[1],rp=(0,-3.81),vp=(0,-3.81))
def FLAG(p):
    pwr[1]+=1; Part('power:PWR_FLAG',f'#FLG{pwr[1]:02}','PWR_FLAG',p[0],p[1],rp=(0,-5.08),vp=(0,-3.81),hide_val=True)
def NC(p): body.append(f'(no_connect (at {p[0]} {p[1]}) (uuid "{uid()}"))')
def T(t,x,y,s=1.27,b=False):
    body.append(f'(text {q(t)} (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {s} {s}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{uid()}"))')
R1206='Resistor_SMD:R_1206_3216Metric'; C1206='Capacitor_SMD:C_1206_3216Metric'; SOD='Diode_SMD:D_SOD-123'; SOT='Package_TO_SOT_SMD:SOT-23'; SO14='power_latch:DIP-14_W7.62mm_Socket'
M='https://makerselectronics.com/product/'
STORE={'SUP75P05-08':'sup75p05-08-p-ch-mosfet-transistor-55v-75a/','MMBT3904':'mmbt3904lt1g-40v-400-1ma1-0v-225mw-200ma-npn-sot-23-bipolar-transistor-smd/','2N7002':'2n7002k-7002-n-channel-mosfet-smd-60v-340ma-0-35w-1-7%cf%894-5v-sot-23/','BSS138':'bss138-smd-mosfet-transistor-50v-220ma-1-7%cf%8910v220ma-350mw-n-channel-sot-23/','CD40106B':'40106-ic-cmos-hex-schmitt-triggers/','P6KE51A':'esd-suppressors-tvs-diodes-600w-51v-uni-directional-p6ke51a-e3-73/','1N4148W':'goodwork-1n4148w-t4-smd-switching-diode-sod-123/','11V':'mm1z11v-wg-zener-diode-smd-single-10-4v11-6v-500mw-11v-sod-123/','15V':'mm1z15-wj-zener-diode-smd-single-13-8v15-6v-500mw-15v-sod-123/','10V':'mm1z10-wf-zener-diode-smd-single-9-4v10-6v-500mw-10v-sod-123/','470k':'chip-resistor-smd-470k%cf%89-%c2%b11-250mw-1206/','220k':'chip-resistor-smd-220k%cf%89-%c2%b11-250mw-1206/','33k':'chip-resistor-smd-33k%cf%89-%c2%b11-250mw-1206/','1M':'chip-resistor-smd-1m%cf%89-%c2%b11-250mw-1206/','100k':'chip-resistor-smd-100k%cf%89-%c2%b11-250mw-1206/','1k':'chip-resistor-smd-1k%cf%89-%c2%b11-0-25w-%c2%b1100ppm-%e2%84%83-1206/','47n 1kV':'multilayer-ceramic-capacitors-mlcc-smd-smt-47nf-%c2%b110-x7r-1kv-1206/','680n':'multilayer-ceramic-capacitors-mlcc-smd-smt-680nf-%c2%b110-50v-1206/','330n':'multilayer-ceramic-capacitors-mlcc-smd-smt-330nf-%c2%b110-50v-1206/','2.2u':'multilayer-ceramic-capacitors-mlcc-smd-smt-2-2uf-%c2%b110-50v-1206/','4.7u':'multilayer-ceramic-capacitors-mlcc-smd-smt-4-7uf-%c2%b110-50v-1206/','47n':'multilayer-ceramic-capacitors-mlcc-smd-smt-47nf-%c2%b110-x7r-50v-1206/','0.1A 30V':'resettable-fuses-ptc-30v-100ma-wt-1206-010-smd/','BATTERY':'terminal-block-3-pin-kf128-7-5mm-300v-16a-7-5mm/','CONVERTERS':'terminal-block-3-pin-kf128-7-5mm-300v-16a-7-5mm/','BUTTON':'terminal-block-2-pin-kf128-2-54mm/','STM32':'pin-headers-male-2-54mm-3pin-straight-black-11mm/'}
def pdf(r,**k): return dict({'PDF_Ref':r},**k)
def R(ref,v,x,y,h=False): return Part('Device:R',ref,v,x,y,90 if h else 0,fp=R1206,rp=(0,-2.54) if h else None,vp=(0,2.54) if h else None,extra=pdf(ref,Rating='1% 200V'))
def C(ref,v,x,y,h=False,pr=None,rt='50V X7R'): return Part('Device:C',ref,v,x,y,90 if h else 0,fp=C1206,rp=(0,-3.81) if h else None,vp=(0,3.81) if h else None,extra=pdf(pr or ref,Rating=rt))
def D(ref,v,x,y,k='up',z=False,fp=SOD): 
    rot={'up':270,'left':0,'right':180}[k]; h=k!='up'
    return Part('Device:D_Zener' if z else 'Device:D',ref,v,x,y,rot,fp=fp,rp=(0,-2.54) if h else None,vp=(0,2.54) if h else None,extra=pdf(ref))
def switch(ox,oy,n,title):
    o=lambda x,y:(g(ox+x),g(oy+y))
    T(title,g(ox),g(oy-17.78),2,True)
    r1,r2,q3,d2,d3,c2a,c2b,c3a,c3b,q1,bat,N,G,SW=n
    def col(part,top,y): W(part[1] if 1 else 0,(part[1][0],o(0,y)[1]))
    W(o(0,0),o(93.98,0)); L(bat,o(0,0))
    x=12.7
    if bat=='BAT_L':
        c1=C('C1','47n 1kV',*o(5.08,10.16),rt='1kV X7R'); W(c1[1],o(5.08,0)); GND(c1[2])
        d1=D('D1','P6KE51A',*o(15.24,10.16),z=True,fp='power_latch:D_DO-15_P5.08mm_Vertical_CathodeUp'); W(d1[1],o(15.24,0)); GND(d1[2])
        f=o(0,0); FLAG(f)
    else:
        d=D('D12','P6KE51A',*o(15.24,10.16),z=True,fp='power_latch:D_DO-15_P5.08mm_Vertical_CathodeUp'); W(d[1],o(15.24,0)); GND(d[2]); FLAG(o(0,0))
    a=R(r1,'470k',*o(27.94,7.62)); W(a[1],o(27.94,0)); b=R(r2,'470k',*o(27.94,22.86)); W(a[2],b[1]); W(b[2],o(27.94,33.02)); L('DRV',o(27.94,33.02),270)
    Q=Part('Transistor_BJT:MMBT3904',q3,'MMBT3904',*o(45.72,15.24),fp=SOT,rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf(q3))
    W(o(27.94,15.24),Q[1]); L(N,o(29.21,15.24)); W(Q[3],o(48.26,0)); W(Q[2],o(48.26,30.48))
    d=D(d2,'1N4148W',*o(38.1,22.86)); W(d[1],o(38.1,15.24)); W(d[2],o(38.1,30.48),); 
    z=D(d3,'11V',*o(63.5,15.24),z=True); W(z[1],o(63.5,0)); W(z[2],o(63.5,30.48))
    u=C(c2a[0],'680n',*o(72.39,15.24),pr=c2a[1]); W(u[1],o(72.39,0)); W(u[2],o(72.39,30.48))
    u=C(c2b[0],'330n',*o(81.28,15.24),pr=c2b[1]); W(u[1],o(81.28,0)); W(u[2],o(81.28,30.48))
    m=Part('Transistor_FET:Q_PMOS_GDS',q1,'SUP75P05-08',*o(91.44,30.48),mir='x',fp='power_latch:TO-220-3_Vertical'+('_Heatsink' if q1=='Q2' else ''),rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf(q1,Rating='-55V 8mR P-MOSFET TO-220'))
    W(o(38.1,30.48),m[1]); L(G,o(50.8,30.48)); W(m[3],o(93.98,0))
    e=C(c3a[0],'47n 1kV',*o(81.28,36.83),pr=c3a[1],rt='1kV X7R'); W(e[1],o(81.28,30.48)); f=C(c3b[0],'47n 1kV',*o(81.28,46.99),pr=c3b[1],rt='1kV X7R'); W(e[2],f[1]); W(f[2],o(81.28,53.34),o(106.68,53.34)); W(m[2],o(93.98,53.34)); L(SW,o(106.68,53.34))
switch(20.32,40.64,('R1','R2','Q3','D2','D3',('C2','C2a'),('C12','C2b'),('C3','C3a'),('C13','C3b'),'Q1','BAT_L','N1','G1','SW_L'),'1a. Logic converter switch (fuse F1 5A off-board)')
switch(20.32,127,('R3','R4','Q4','D4','D5',('C4','C4a'),('C14','C4b'),('C5','C5a'),('C15','C5b'),'Q2','BAT_M','N2','G2','SW_M'),'1b. Lift converter switch (fuse F2 10A off-board)')
# ---- latch
ox,oy=160.02,40.64; o=lambda x,y:(g(ox+x),g(oy+y))
T('2. Latch',g(ox),g(oy-17.78),2,True)
W(o(5.08,0),o(106.68,0)); d6=D('D6','15V',*o(13.97,0),k='left',z=True); 
wires.pop(); L('SW_L',o(0,0)); W(o(0,0),d6[1]); r5=R('R5','220k',*o(26.67,0),h=True); W(d6[2],r5[1]); W(r5[2],o(109.22,0)); L('GDRV',o(66.04,0))
d10=D('D10','1N4148W',*o(13.97,15.24),k='right'); L('SET',o(0,15.24)); W(o(0,15.24),d10[2]); r13=R('R13','100k',*o(26.67,15.24),h=True); W(d10[1],r13[1]); W(r13[2],o(35.56,15.24),o(35.56,0))
for p in (R('R6','1M',*o(41.91,7.62)),C('C6','330n',*o(50.8,7.62)),D('D7','11V',*o(60.96,7.62),z=True)): W(p[1],(p[1][0],o(0,0)[1])); GND(p[2])
q6=Part('Transistor_FET:BSS138','Q6','BSS138',*o(76.2,10.16),fp=SOT,rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf('Q6')); W(q6[3],o(78.74,0)); GND(q6[2])
r7=R('R7','1k',*o(58.42,27.94),h=True); L('KILL',o(46.99,27.94)); W(o(46.99,27.94),r7[1]); W(r7[2],o(71.12,27.94),q6[1]); L('KILL_G',o(63.5,27.94)); r8=R('R8','100k',*o(71.12,34.29)); W(r8[1],o(71.12,27.94)); GND(r8[2])
q7=Part('Transistor_FET:2N7002','Q7','2N7002',*o(97.79,10.16),fp=SOT,rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf('Q7')); W(q7[3],o(100.33,0)); GND(q7[2]); W(q7[1],o(92.71,20.32)); L('FORCE',o(92.71,20.32),270)
q5=Part('Transistor_FET:2N7002','Q5','2N7002',*o(114.3,0),fp=SOT,rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf('Q5')); W(o(109.22,0),q5[1]); W(q5[3],o(116.84,-10.16)); L('DRV',o(116.84,-10.16)); GND(q5[2])
# ---- timer
ox,oy=160.02,111.76
T('3. Button and hold timer',g(ox),g(oy-15.24),2,True)
r9=R('R9','33k',*o(13.97,0),h=True); L('BAT_L',o(0,0)); W(o(0,0),r9[1]); W(r9[2],o(63.5,0)); L('VSTB',o(54.61,0)); FLAG(o(63.5,0))
for p in (D('D8','10V',*o(24.13,7.62),z=True),C('C7','4.7u',*o(34.29,7.62))): W(p[1],(p[1][0],o(0,0)[1])); GND(p[2])
r10=R('R10','100k',*o(43.18,7.62)); W(r10[1],o(43.18,0)); c9=C('C9','330n',*o(52.07,7.62)); W(c9[1],o(52.07,0))
r11=R('R11','1k',*o(43.18,22.86)); W(r10[2],r11[1]); W(r11[2],o(43.18,33.02)); L('BTN_NO',o(43.18,33.02),270)
U=lambda u,x,y:Part('4xxx:40106','U1','CD40106B',*o(x,y),unit=u,fp=SO14,rp=(-1.27,-6.35),vp=(-1.27,6.35),extra=pdf('U1'))
ua=U(1,71.12,15.24); W(o(43.18,15.24),ua[1]); W(c9[2],o(52.07,15.24)); L('SW_N',o(54.61,15.24))
W(ua[2],o(86.36,15.24)); L('PRESS',o(79.375,15.24)); W(o(86.36,2.54),o(86.36,38.1))
c10=C('C10','2.2u',*o(95.25,2.54),h=True); W(o(86.36,2.54),c10[1]); W(c10[2],o(127,2.54)); L('SET',o(127,2.54))
r12=R('R12','470k',*o(105.41,10.16)); d9=D('D9','1N4148W',*o(115.57,10.16))
for p in (r12,d9): W(p[1],(p[1][0],o(0,2.54)[1])); GND(p[2])
r14=R('R14','1M',*o(95.25,30.48),h=True); W(o(86.36,30.48),r14[1]); d11=D('D11','1N4148W',*o(95.25,38.1),k='left'); W(o(86.36,38.1),d11[1]); W(d11[2],o(102.87,38.1),o(102.87,30.48))
ub=U(2,133.35,30.48); W(r14[2],ub[3]); L('TMR',o(103.505,30.48))
for p in (C('C11','4.7u',*o(110.49,38.1),pr='C11a'),C('C16','4.7u',*o(119.38,38.1),pr='C11b')): W(p[1],(p[1][0],o(0,30.48)[1])); GND(p[2])
uc=U(3,154.94,30.48); W(ub[4],uc[5]); W(uc[6],o(170.18,30.48)); L('FORCE',o(170.18,30.48))
q8=Part('Transistor_FET:BSS138','Q8','BSS138',*o(68.58,40.64),fp=SOT,rp=(5.08,-1.27),vp=(5.08,1.27),extra=pdf('Q8')); W(o(55.88,40.64),q8[1]); L('PRESS',o(55.88,40.64)); GND(q8[2]); W(q8[3],o(71.12,30.48)); L('BTN_N',o(71.12,30.48))
# spare gates + supply
ox,oy=160.02,182.88
T('U1 supply and spare gates',g(ox),g(oy-10.16),2,True)
for i,u in enumerate((4,5,6)):
    s=U(u,17.78+i*33.02,5.08); a,b=sorted(s.p.values()); W(a,(a[0]-2.54,a[1]),(a[0]-2.54,a[1]+5.08)); GND((round(a[0]-2.54,4),round(a[1]+5.08,4))); NC(b)
up=Part('4xxx:40106','U1','CD40106B',*o(124.46,12.7),unit=7,fp=SO14,rp=(6.35,-1.27),vp=(6.35,1.27),extra=pdf('U1'))
c8=C('C8','47n',*o(111.76,12.7)); W(up[14],o(124.46,-2.54),o(109.22,-2.54)); W(c8[1],o(111.76,-2.54)); L('VSTB',o(109.22,-2.54)); W(c8[2],o(111.76,27.94),o(124.46,27.94),up[7]); GND(o(124.46,27.94))
# ---- connectors
ox,oy=20.32,213.36
T('4. Connectors',g(ox),g(oy-12.7),2,True)
def conn(lid,ref,val,x,y,fp,nets,note):
    p=Part(lid,ref,val,*o(x,y),mir='',fp=fp,rp=(0,-7.62),vp=(0,-5.08),extra=pdf(ref))
    for n,t in nets.items():
        a=p[n]; b=(round(a[0]-10.16,4),a[1])
        W(a,b)
        if t=='GND': GND(b) if list(nets)[-1]==n else None
        if t!='GND' : L(t,b) if t!='+12V' else P12(b)
    return p
MK='power_latch:TerminalBlock_KF128-7.5-3P'
conn('Connector:Screw_Terminal_01x03','J1','BATTERY',20.32,7.62,MK,{1:'BAT_M',2:'BAT_L',3:'GND'},'')
conn('Connector:Screw_Terminal_01x03','J2','CONVERTERS',53.34,7.62,MK,{1:'+12V',2:'SW_L',3:'SW_M'},'')
conn('Connector:Screw_Terminal_01x04','J3','BUTTON',86.36,7.62,'power_latch:TerminalBlock_2xKF128-2.54-2P',{1:'BTN_NO',2:'GND_',3:'RING+',4:'GND'},'') if 0 else None
p=Part('Connector:Screw_Terminal_01x04','J3','BUTTON',*o(86.36,7.62),fp='power_latch:TerminalBlock_2xKF128-2.54-2P',rp=(0,-7.62),vp=(0,-5.08),extra=pdf('J3'))
W(p[1],(round(p[1][0]-10.16,4),p[1][1])); L('BTN_NO',(round(p[1][0]-10.16,4),p[1][1])); W(p[2],(round(p[2][0]-10.16,4),p[2][1])); L('RING+',(round(p[2][0]-10.16,4),p[2][1]))
W(p[3],(round(p[3][0]-2.54,4),p[3][1]),(round(p[4][0]-2.54,4),p[4][1]+2.54)); W(p[4],(round(p[4][0]-2.54,4),p[4][1])); GND((round(p[4][0]-2.54,4),round(p[4][1]+2.54,4)))
conn('Connector_Generic:Conn_01x03','J4','STM32',119.38,7.62,'power_latch:PinHeader_1x03_P2.54mm',{1:'BTN_N',2:'KILL',3:'GND'},'')
f3=Part('Device:Polyfuse','F3','0.1A 30V',*o(12.7,33.02),90,fp='Fuse:Fuse_1206_3216Metric',rp=(0,-3.81),vp=(0,3.81),extra=pdf('F3')); W(f3[1],o(2.54,33.02)); P12(o(2.54,33.02)); FLAG(o(5.08,33.02)); W(f3[2],o(25.4,33.02)); L('RING+',o(25.4,33.02))
GND(o(40.64,35.56)); FLAG(o(40.64,35.56))
for i in range(3): Part('Mechanical:MountingHole',f'H{i+1}','M3',*o(55.88+i*15.24,33.02),fp='power_latch:MountingHole_3.2mm_M3')
T('J1: 1 BAT_M (from F2), 2 BAT_L (from F1), 3 GND (thin wire to main ground point)\\nJ2: 1 +12V (from logic converter output), 2 SW_L (logic converter IN+), 3 SW_M (lift converter IN+)\\nJ3: 1 button NO, 2 ring +, 3 button C, 4 ring -\\nJ4: 1 BTN_N (low = pressed, STM pull-up), 2 KILL (high = power off), 3 GND\\nConverter negatives go straight to the main ground point, not through this board.',160.02,218.44)
# junctions
pts={}
ends=[p for w in wires for p in w]
junc=set()
for p in set(ends)|set(pinpts):
    thru=sum(1 for a,b in wires if p not in(a,b) and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]))
    n=ends.count(p)+2*thru+pinpts.count(p)
    if n>=3: junc.add(p)
out=f'(kicad_sch\n\t(version 20250114)\n\t(generator "gen_sch")\n\t(generator_version "1.0")\n\t(uuid "{ROOT_UUID}")\n\t(paper "A3")\n\t(title_block (title "Power latch board") (date "2027-01-01") (rev "2") (comment 1 "Momentary button: tap = on, hold 5-12 s = off. KILL from STM32 = off."))\n\t(lib_symbols\n\t\t'
out+='\n\t\t'.join(dump(s,2) for s in libs.values())+'\n\t)\n'
for p in sorted(junc): out+=f'\t(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))\n'
for a,b in wires: out+=f'\t(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
out+=''.join('\t'+b+'\n' for b in body)+'\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n'
open(ROOT+'/power_latch.kicad_sch','w').write(out); print(len(wires),'wires',len(junc),'junctions')
