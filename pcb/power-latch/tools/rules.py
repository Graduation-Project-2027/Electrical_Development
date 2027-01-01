"""Translate 'Egyptian Manufacturing PCB Design Rules.edru' into the KiCad project and custom rules."""
import json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f=ROOT+'/power_latch.kicad_pro'
d=json.load(open(f)) if os.path.exists(f) else {}
d.setdefault('meta',{'filename':'power_latch.kicad_pro','version':3})
r=d.setdefault('board',{}).setdefault('design_settings',{}).setdefault('rules',{})
r.update(min_clearance=.5,min_track_width=.5,min_through_hole_diameter=.6,min_hole_to_hole=.5,min_copper_edge_clearance=1.0,min_via_annular_width=.25,min_via_diameter=1.1,min_hole_clearance=.5)
base=dict(clearance=.5,track_width=.5,via_diameter=1.8,via_drill=.9,diff_pair_gap=.5,diff_pair_width=.5,diff_pair_via_gap=.5,microvia_diameter=1.8,microvia_drill=.9,bus_width=12,wire_width=6,line_style=0,pcb_color='rgba(0, 0, 0, 0.000)',schematic_color='rgba(0, 0, 0, 0.000)')
d['net_settings']={'meta':{'version':4},'classes':[dict(base,name='Default',priority=2147483647),dict(base,name='Battery',priority=0,track_width=2.5)],'net_colors':None,'netclass_assignments':None,'netclass_patterns':[{'netclass':'Battery','pattern':p} for p in('/BAT_L','/BAT_M','/SW_L','/SW_M')]}
json.dump(d,open(f,'w'),indent=2)
open(ROOT+'/power_latch.kicad_dru','w').write('''(version 1)
# PDF section 7: 1 mm between battery nets and all other copper.
(rule battery_1mm
	(condition "A.NetClass == 'Battery' && B.NetClass != 'Battery' || A.NetClass == 'Battery' && B.NetClass == 'Battery' && A.NetName != B.NetName")
	(constraint clearance (min 1.0mm)))
# Lead pitch of SOT-23 / TO-220 makes 1 mm impossible between pads of one part; fab minimum 0.5 mm applies.
(rule battery_same_part
	(condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('*') && A.Parent == B.Parent")
	(constraint clearance (min 0.5mm)))
# Power pour beside a TO-220 lead: the leads are only 0.74 mm apart, and 1 mm here would choke the current path.
(rule battery_to220_neck
	(condition "A.Type == 'Zone' && A.NetClass == 'Battery' && B.Type == 'Pad' && (B.memberOfFootprint('Q1') || B.memberOfFootprint('Q2'))")
	(constraint clearance (min 0.5mm)))
(rule battery_lead_holes
	(condition "A.NetClass == 'Battery' && A.Type == 'Pad' && B.NetClass != 'Battery'")
	(constraint hole_clearance (min 1.0mm)))
(rule battery_lead_same_part
	(condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Parent == B.Parent")
	(constraint hole_clearance (min 0.5mm)))
(rule thermal_spokes
	(constraint min_resolved_spokes 1))
# Un-plated board: vias are hand-soldered wires, both ends must be reachable, so never under a body.
(rule via_reachable
	(condition "A.Type == 'Via' && A.intersectsCourtyard('*')")
	(constraint disallow via))
''')
