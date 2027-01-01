"""20x15x10 mm channel heatsink (Makers Electronics): TO-220 sits in the channel, fins behind. KiCad model axes, y up.
Outer size is the store's; wall/fin thicknesses are estimated from its photos. Locating pin is clipped off."""
import cadquery as cq, os
box=lambda w,d,x,y:cq.Workplane('XY').box(w,d,20,centered=(True,False,False)).translate((x,y,0))
b=box(15,1.7,0,3.8)
for x in (-7,7): b=b.union(box(1,10,x,0))
for x in (-4.6,-2.4,2.4,4.6): b=b.union(box(.9,4.5,x,5.5))
b=b.cut(cq.Workplane('XZ').center(0,15.6).circle(1.5).extrude(-12))
b=b.translate((2.54,-.5,2))
a=cq.Assembly(); a.add(b,color=cq.Color(.12,.12,.13),name='heatsink')
a.export(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'3d','Heatsink_TO-220_15x10x20mm.step'))
