#!/bin/bash
# Regenerate the schematic PDF, BOM, STEP, renders and the dated fabrication zip.
cd "$(dirname "$0")/.." || exit 1
K=${KICAD_CLI:-~/.apps/kicad-mcp/bin/kicad-cli}; B=power_latch.kicad_pcb; C=power_latch.kicad_sch; G=$(mktemp -d); I=report/img
$K pcb export gerbers -o $G/ -l F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,F.Paste,B.SilkS,Edge.Cuts --no-protel-ext $B >/dev/null &
$K pcb export drill -o $G/ --format excellon --generate-map --map-format pdf $B >/dev/null &
$K pcb export step -o power_latch.step --subst-models --force $B >/dev/null &
$K sch export pdf -o power_latch_schematic.pdf $C >/dev/null &
$K sch export bom -o power_latch_bom.csv --fields 'Reference,Value,Footprint,Rating,PDF_Ref,${QUANTITY},Store' --labels 'Refs,Value,Footprint,Rating,PDF ref,Qty,Makers Electronics link' --group-by 'Value,Footprint' --exclude-dnp $C >/dev/null &
$K pcb render --side top -w 1600 --height 1400 --background opaque -o $I/top.png $B >/dev/null &
$K pcb render --side bottom -w 1600 --height 1400 --background opaque -o $I/bottom.png $B >/dev/null &
$K pcb render --rotate "-50,0,20" -w 1600 --height 1200 --background opaque -o $I/3d_front.png $B >/dev/null &
$K pcb render --rotate "-50,0,200" -w 1600 --height 1200 --background opaque -o $I/3d_connectors.png $B >/dev/null &
wait
# Nothing on this board is plated: correct KiCad's drill tags
sed -i 's/Plated,PTH/NonPlated,NPTH/; s/MixedPlating,1,2/NonPlated,1,2,NPTH/' $G/power_latch.drl
# Parts without their own schematic symbol
cat >> power_latch_bom.csv <<X
"Q2 heatsink","Heatsink 20x15x10 mm TO-220","","","for Q2","1","https://makerselectronics.com/product/aluminium-heatsink-20x15x10mm/"
"U1 socket","DIP-14 IC socket","","","for U1","1","https://makerselectronics.com/product/ic-socket-77-base-14-pin/"
"S1","16 mm momentary button, 12 V DC white ring","","","S1, off-board","1","https://makerselectronics.com/product/metal-momentary-push-switch-on-off/"
"F1","Fuse 10x38 mm, 5 A, gPV","","1000 V DC","F1, off-board","1 + 2 spares","solar shop"
"F2","Fuse 10x38 mm, 10 A, gPV","","1000 V DC","F2, off-board","1 + 2 spares","solar shop"
"Fuse holders","RT18-32X","","for 10x38 mm","for F1 and F2, off-board","2","https://makerselectronics.com/product/rt18-32x-fuse-holders-500v32a-10x38/"
"Heatsink and board screws","M3 screws, nuts and standoffs","","","1 for Q2, 3 for the board","4",""
"J3 (second block)","KF128-2.54-2P","","8 A","J3","1","https://makerselectronics.com/product/terminal-block-2-pin-kf128-2-54mm/"
X
printf 'Power latch board, 59 x 56 mm, 2 layers, 1.6 mm, 1 oz copper (2 oz optional).\nNO PLATED HOLES: every hole is non-plated (NPTH).\n' > $G/READ_ME_FIRST.txt
${KICAD_PY:-~/.apps/kicad-mcp/bin/kicad-python} tools/check_fab.py $G || { echo "fab files not packed"; exit 1; }
rm -f fab/power_latch_$(date +%F).zip; (cd $G && zip -q -X - *) > fab/power_latch_$(date +%F).zip
