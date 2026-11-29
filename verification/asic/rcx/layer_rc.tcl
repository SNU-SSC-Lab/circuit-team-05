# Layer and via RC for estimate_parasitics, typical corner (SPEC 0026). Units: kohm/um, pF/um, kohm per via.
# Source: kit Calibre/PEX/MIPT/typical.mipt (sha256 19aaf1d6...6207). R = r_sheet / default width
# (MET1 0.08/1.0, MET2 0.08/1.0, MET3 0.05/1.2 ohm/sq / um). C = scripts/asic/rcx_rules.py 2-D solve of a default-width
# wire with same-layer neighbours at the routing pitch (MET1 3.0, MET2 3.2, MET3 3.0 um) on both sides, substrate below,
# no other metal: total C of the middle wire (ground + both couplings) 0.14304 / 0.11092 / 0.12066 fF/um.
# Via R per cut: the MIPT gives via1 2 ohm and via2 1.5 ohm for its minimum cut (min_width 0.6 um); the LEF cut is
# 0.8 x 0.8 um, so R = MIPT value x (0.6/0.8)^2 = 1.125 and 0.84375 ohm (same resistivity, larger area).
set_layer_rc -layer MET1 -resistance 8.0e-05 -capacitance 1.4304e-04
set_layer_rc -layer MET2 -resistance 8.0e-05 -capacitance 1.1092e-04
set_layer_rc -layer MET3 -resistance 4.1667e-05 -capacitance 1.2066e-04
set_layer_rc -via VIA1 -resistance 1.125e-03
set_layer_rc -via VIA2 -resistance 8.4375e-04
# For OpenRCX (core_flow.tcl stage asic-pex, extract_parasitics -lef_res): sheet resistance of the routing layers
# (ohm/sq, MIPT r_sheet) and the via resistance per cut above (ohm).
set layer_ohm {MET1 0.08 MET2 0.08 MET3 0.05 VIA1 1.125 VIA2 0.84375}
