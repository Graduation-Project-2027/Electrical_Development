"""Project footprints: through-hole pads on bottom copper only (board has no plated holes)."""
import re,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L=os.path.expanduser('~/.apps/kicad-mcp/libs/footprints/'); O=ROOT+'/power_latch.pretty'; os.makedirs(O,exist_ok=True)
def make(src,name,size,drill,extra='',model='',nocrt=False):
    s=open(L+src+'.kicad_mod').read(); old=os.path.basename(src)
    s=s.replace(f'(footprint "{old}"',f'(footprint "{name}"',1)
    def pad(m):
        b=m.group(0)
        b=re.sub(r'\(size [^)]*\)',f'(size {size[0]} {size[1]})',b); b=re.sub(r'\(drill [^)]*\)',f'(drill {drill})',b)
        b=re.sub(r'\n\t\t\(remove_unused_layers \w+\)','',b); b=re.sub(r'\(layers [^)]*\)','(layers "*.Cu" "B.Mask")\n\t\t(remove_unused_layers yes)\n\t\t(keep_end_layers no)',b)
        b=re.sub(r'thru_hole (circle|rect)\b','thru_hole '+('rect' if 'pad "1"' in b else 'oval'),b) if size[0]!=size[1] else b
        return b
    s=re.sub(r'\t\(pad .*?\n\t\)',pad,s,flags=re.S)
    if nocrt: s=re.sub(r'\n\t\(fp_rect(?:(?!\n\t\)).)*?CrtYd.*?\n\t\)','',s,flags=re.S)
    i=s.rindex('\n)'); s=s[:i]+extra+model+s[i:]
    open(f'{O}/{name}.kicad_mod','w').write(s)
def block(name,pads,size,drill,body,model,desc):
    x0,y0,x1,y1=body; f=[f'(footprint "{name}" (version 20241229) (generator "gen_fp") (layer "F.Cu") (descr "{desc}") (attr through_hole)',
     f'(property "Reference" "REF**" (at {(x0+x1)/2} {y0-1} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',f'(property "Value" "{name}" (at {(x0+x1)/2} {y1+1} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for l,w,g in(('F.SilkS',.12,.1),('F.Fab',.1,0),('F.CrtYd',.05,.2)): f.append(f'(fp_rect (start {x0-g} {y0-g}) (end {x1+g} {y1+g}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))')
    for i,x in enumerate(pads): f.append(f'(pad "{i+1}" thru_hole {"rect" if not i else "circle" if size[0]==size[1] else "oval"} (at {x} 0) (size {size[0]} {size[1]}) (drill {drill}) (layers "*.Cu" "B.Mask") (remove_unused_layers yes) (keep_end_layers no))')
    for m,x in model: f.append(f'(model "${{KIPRJMOD}}/3d/{m}.step" (offset (xyz {x} 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    open(f'{O}/{name}.kicad_mod','w').write('\n\t'.join(f)+'\n)\n')
block('TerminalBlock_KF128-7.5-3P',(0,7.5,15),(3,3),1.5,(-4.05,-5.3,18.75,5.3),[('KF128-7.5-3P',7.5)],'Cixi Kefa KF128-7.5-3P, 16 A, 7.5 mm pitch')
block('TerminalBlock_2xKF128-2.54-2P',(0,2.54,5.08,7.62),(1.8,2.8),1.2,(-1.27,-3.15,8.89,3.15),[('KF128-2.54-2P',1.27),('KF128-2.54-2P',6.35)],'Two Cixi Kefa KF128-2.54-2P side by side')
make('Package_DIP.pretty/DIP-14_W7.62mm_Socket','DIP-14_W7.62mm_Socket',(2.6,1.6),.9,model='\n\t(model "${KICAD10_3DMODEL_DIR}/Package_DIP.3dshapes/DIP-14_W7.62mm.step" (offset (xyz 0 0 3.4)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
make('Diode_THT.pretty/D_DO-15_P5.08mm_Vertical_CathodeUp','D_DO-15_P5.08mm_Vertical_CathodeUp',(2.6,2.6),1.2)
make('Connector_PinHeader_2.54mm.pretty/PinHeader_1x03_P2.54mm_Vertical','PinHeader_1x03_P2.54mm',(2.5,1.7),1.0)   # 2.5: keeps J4 1 mm from the board edge, which KiCad's DRC does not check for pads
T='Package_TO_SOT_THT.pretty/TO-220-3_Vertical'
make(T,'TO-220-3_Vertical',(1.8,3),1.1)
r=lambda l,w,a,b,c,d:f'\n\t(fp_rect (start {a} {b}) (end {c} {d}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))'
crt='\n\t(fp_poly (pts '+' '.join(f'(xy {a} {b})' for a,b in [(-5.21,-9.75),(10.29,-9.75),(10.29,.75),(7.79,.75),(7.79,1.5),(-2.71,1.5),(-2.71,.75),(-5.21,.75)])+') (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))'
make(T,'TO-220-3_Vertical_Heatsink',(1.8,3),1.1,r('F.SilkS',.12,-4.96,-9.6,10.04,.6)+crt+r('F.Fab',.1,-4.96,-9.5,10.04,.5),'\n\t(model "${KIPRJMOD}/3d/Heatsink_TO-220_15x10x20mm.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))',True)
open(f'{O}/MountingHole_3.2mm_M3.kicad_mod','w').write('''(footprint "MountingHole_3.2mm_M3" (version 20241229) (generator "gen_fp") (layer "F.Cu") (attr exclude_from_pos_files)
	(property "Reference" "REF**" (at 0 -4.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
	(property "Value" "M3" (at 0 4.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
	(fp_circle (center 0 0) (end 3.2 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
	(fp_circle (center 0 0) (end 3.2 0) (stroke (width 0.05) (type solid)) (fill no) (layer "B.CrtYd"))
	(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (clearance 1.6))
)
''')
open(ROOT+'/fp-lib-table','w').write('(fp_lib_table\n\t(version 7)\n\t(lib (name "power_latch") (type "KiCad") (uri "${KIPRJMOD}/power_latch.pretty") (options "") (descr "Non-plated, bottom-soldered footprints"))\n)\n')
