"""Explicit geometry translations. Source semantics still need golden comparison.

No polygon bbox approximation is used for WITH WIDTH or electrical potential.
Those checks remain unported. Distances below are in micrometres.
"""
PORTS = {}

def add(name, kind, layers, value=None):
    if name in PORTS:
        raise ValueError('duplicate geometry port: '+name)
    PORTS[name] = {'kind': kind, 'layers': layers.split(), 'value': value}

# These are the source BODY's names, including OFFGRID_FVTN -> FVTP.
GRID_LAYERS = '''CHIPBOUNDARY KEY NWELL PWELL HNWELL HPWELL DWELL DNWELL DPWELL
ACT POLY1 POLY2 NSD PSD FVTN VTN VTP NHRI NPI PPI NDRIFT PDRIFT TGOX JISO TISO
ESD ESDI CONT MET1 VIA1 MET2 VIA2 MET3 PAD RES CAP HVMS HVMA BJT DIODE ESDD LVSD'''.split()
for layer in GRID_LAYERS:
    add('OFFGRID_'+layer, 'grid', 'FVTP' if layer == 'FVTN' else layer, 0.01)

for name, layers, value in [
    ('1.NWL.W', 'NWELL', 2.5), ('1.NWL.R', 'RESNW', 5),
    ('2.ACT.W1', 'NMOS PMOS', 1.6), ('2.ACT.W3', 'NTAP PTAP', .7),
    ('3.PL1.W1', 'POLY1_ON_ACT', .5), ('3.PL1.W3', 'POLY1_NOT_ACT', .5),
    ('4.PL2.W', 'POLY2', .6), ('5.NSD.W', 'NSD', .75), ('6.PSD.W', 'PSD', .75),
    ('8.MET1.W', 'MET1', .8), ('10.MET2.W', 'MET2', 1), ('12.MET3.W', 'MET3', 1.2),
    ('13.PAD.A', 'PAD', 80), ('15.CAP.W1', 'POLY1_CAP', 4.6),
    ('19.IO.W3', 'IO_GATE_POLY', .7)]:
    add(name, 'width', layers, value)
for name, layer, value in [
    ('2.ACT.S', 'ACT', 1), ('4.PL2.S1', 'POLY2', .75),
    ('5.NSD.S1', 'NSD', .75), ('6.PSD.S1', 'PSD', .75),
    ('7.CONT.S1', 'CONT', .6), ('9.VIA1.S1', 'VIA1', .8),
    ('11.VIA2.S1', 'VIA2', .8), ('13.PAD.S', 'PAD', 40)]:
    add(name, 'space', layer, value)
for name, layers, value in [
    ('4.PL2.S2', 'POLY2 POLY1', .75), ('4.PL2.S3', 'POLY2 ACT', .5),
    ('7.CONT.S2', 'POLY1_ON_CONT ACT', 1), ('7.CONT.S5', 'POLY2_ON_CONT ACT', 1)]:
    add(name, 'separation', layers, value)
for name, layers in [('9.VIA1.S', 'VIA1 CONT'), ('11.VIA2.S', 'VIA2 VIA1')]:
    add(name, 'separation_no_stack', layers, .6)
for name, layers, value in [
    ('2.ACT.E2', 'PMOS NWELL', 1.4), ('2.ACT.E3', 'NTAP NWELL', .5),
    ('7.CONT.E1', 'CONT ACT', .5), ('7.CONT.E2', 'CONT POLY1', .5),
    ('7.CONT.E3', 'CONT MET1', .6), ('13.PAD.E', 'PAD MET1 MET2 MET3', 2.5)]:
    add(name, 'enclosure', layers, value)
for name, layers in [
    ('1.NWL.bad1', 'NWELL CONTACTED_NTAP'), ('2.ACT.bad4', 'ACT CONT'),
    ('3.PL1.bad1', 'POLY1_NOT_POLY2 CONT'), ('4.PL2.bad1', 'POLY2 CONT'),
    ('8.MET1.bad1', 'MET1 CONT_OR_VIA1'), ('10.MET2.bad1', 'MET2 VIA1_OR_VIA2'),
    ('11.VIA2.bad1', 'VIA2 MET2_AND_MET3'), ('12.MET3.bad1', 'MET3 VIA2')]:
    add(name, 'not_interacting', layers)
for name, layers in [('5.NSD.O', 'NSD PSD'), ('6.PSD.O', 'PSD NSD'),
                      ('7.CONT.bad3', 'CONT ALLGATE')]:
    add(name, 'overlap', layers)
for name in ['3.PL1.bad3', '4.PL2.bad2']:
    add(name, 'overlap_except', 'POLY1 POLY2 CAP')
for name, layers in [('7.CONT.bad1', 'CONT MET1'), ('9.VIA1.bad1', 'VIA1 MET1_AND_MET2')]:
    add(name, 'uncovered', layers)
add('7.CONT.bad2', 'not_interacting', 'CONT ACTIVE_OR_POLY')

# Batch 1 (SPEC 0021): metal/via/pad rules on the deck's width classes MET*UN10/UP10 (WITH WIDTH,
# drc_geometry.py), the via-array layers *_ARRAY and the pad-pitch fill.
for name, layer, value in [
    ('8.MET1.S1', 'MET1UN10', .8), ('10.MET2.S1', 'MET2UN10', 1), ('12.MET3.S1', 'MET3UN10', 1),
    ('9.VIA1.S2', 'VIA1_ARRAY', .8), ('11.VIA2.S2', 'VIA2_ARRAY', .8)]:
    add(name, 'space', layer, value)
for name, layers, value in [
    ('8.MET1.S2', 'MET1UP10 MET1', 1), ('10.MET2.S2', 'MET2UP10 MET2', 1.2),
    ('12.MET3.S2', 'MET3UP10 MET3', 1.2)]:
    add(name, 'separation_unshielded', layers, value)
for name, layers in [
    ('9.VIA1.E1', 'VIA1 MET1UN10'), ('9.VIA1.E2', 'VIA1 MET1UP10'),
    ('9.VIA1.E3', 'VIA1 MET2UN10'), ('9.VIA1.E4', 'VIA1 MET2UP10'),
    ('11.VIA2.E1', 'VIA2 MET2UN10'), ('11.VIA2.E2', 'VIA2 MET2UP10'),
    ('11.VIA2.E3', 'VIA2 MET3UN10'), ('11.VIA2.E4', 'VIA2 MET3UP10')]:
    add(name, 'enclosure', layers, .6)
add('13.PAD.P', 'interacting', 'PAD PAD_PITCH_FILL')
add('7.CONT.W', 'cut_size', 'CONT', [[.6, .6], [.6, 1.2]])
add('9.VIA1.W', 'cut_size', 'VIA1', [[.8, .8]])
add('11.VIA2.W', 'cut_size', 'VIA2', [[.8, .8]])

# Batch 4 (SPEC 0023): POLY2 resistor rules on the deck's resistor layers (PPRES, POLY2_RES, PRES_DEF, ...;
# drc_geometry.py) and DRAWN SKEW. Rules whose deck body is several outputs, or WITH WIDTH, or edges, are
# computed there as the deck's output layers (`derived`); `edge_width` is INT on edges.
# Layers Calibre reads (summary report, ORIGINAL LAYER STATISTICS): every deck LAYER except FVTN, which no
# rule uses (OFFGRID_FVTN checks FVTP). DRAWN SKEW and the global input flags look at the drawn shapes.
DRAWN_LAYERS = [layer for layer in GRID_LAYERS if layer != 'FVTN']+['FVTP', 'PHRI', 'NODRC']
add('SKEW', 'skew', ' '.join(DRAWN_LAYERS))
add('14.PL2PR.W', 'derived', 'PPRES_UN2')
add('14.PL2PR.L', 'edge_width', 'PPRES_LVSD_EDGES', 4)
add('14.PL2PR.S1', 'space', 'PL2PR_CONT', .6)
add('14.PL2PR.S2', 'derived', 'PL2PR_CONT_IN_LVSD PL2PR_CONT_OFF_LVSD')
add('14.PL2PR.E1', 'enclosure', 'PL2PR_HRI PHRI', 1)
add('14.PL2PR.E2', 'enclosure', 'CONT POLY2_RES_DEF', .5)
add('14.PL2PR.bad1', 'derived', 'PL2PR_OUT_RES PL2PR_OUT_HRI')
add('14.PL2PR.bad2', 'overlap', 'POLY1 RES_DEVICE', None)
add('14.PL2PR.bad3', 'overlap', 'ACT RES_DEVICE', None)
add('14.PL2PR.bad4', 'overlap', 'NSD_OR_PSD RES', None)
# Batch 3 (SPEC 0021): front-end edge rules on the deck's gate, contact and implant layers
# (drc_geometry.py). 2.ACT.E4/E5 are in batch 2 below (PWELL enclosure up to the substrate EXTENT).
add('2.ACT.W2', 'edge_length_over', 'PN_ACT_NOT_GATE', 100)
add('2.ACT.E1', 'edge_enclosure', 'NGATE_W PGATE_W ACT', .85)
add('2.ACT.bad1', 'uncovered', 'ACT PNACT')
for name, layers in [('2.ACT.bad2', 'NMOS NWELL'), ('2.ACT.bad3', 'PMOS PWELL')]:
    add(name, 'overlap', layers)
add('3.PL1.W2', 'gate_length_over', 'POLY1 ACT ALLGATE', 100)
add('3.PL1.S1', 'space_region_not_interacting', 'POLY1 ACT', .6)
add('3.PL1.S2', 'space', 'NGATE PGATE', .6)
for name, layers, value in [
    ('3.PL1.S3', 'ACT POLY1', .5), ('3.PL1.S4', 'POLY1_TR TR_POLY1', .5),
    ('7.CONT.S4', 'POLY1_FIELD ACT_ON_CONT', .75),
    ('7.CONT.S6', 'POLY2 ACT_ON_CONT', 1), ('7.CONT.S7', 'POLY1_ON_CONT POLY2_RES', 1.25),
    ('7.CONT.S8', 'CONT_ON_PL2_ONLY POLY1', 1.25)]:
    add(name, 'separation_outside', layers, value)
add('7.CONT.S3', 'separation_outside', 'NGATE PGATE ACT_ON_CONT', .75)
add('3.PL1.O', 'endcap', 'POLY1_ON_ACT ACT', .5)
for name, layers in [('5.NSD.E', 'NSD ACT'), ('6.PSD.E', 'PSD ACT')]:
    add(name, 'edge_band_overlap', layers, .5)
for name, layers in [('5.NSD.bad1', 'NSD NSD_HOLDER'), ('6.PSD.bad1', 'PSD PSD_HOLDER')]:
    add(name, 'not_interacting_strict', layers)
add('7.CONT.E4', 'enclosure', 'CONT_NOT_PL1_PL2 POLY2_NOT_RES', .5)
# Batch 2 (SPEC 0021, batch 2): well, tap and poly-antenna rules on the deck's PWELL (substrate up to the
# EXTENT of the read layers), its tap layers and its CONNECT nets (drc_geometry.py).
add('1.NWL.bad2', 'overlap', 'NWELL PACT_BARE_NO_DEVICE')
add('1.PWL.bad2', 'overlap', 'PWELL_NO_DEVICE NACT_BARE')
add('1.PWL.bad1', 'not_interacting_apart', 'PWELL_TAP_AREA PTAP_CONTACTED')
add('2.ACT.E4', 'enclosure_overlapping', 'NMOS_DECK PWELL', 1.4)
add('2.ACT.E5', 'enclosure_overlapping', 'PTAP_DECK PWELL', .5)
add('1.NWL.S.1', 'nwell_space_same_net', 'NWELL', 1.25)
add('1.NWL.S.2', 'nwell_space_other_net', 'NWELL RESNW', 4)
add('3.PL1.ANT', 'net_area_ratio', 'PAREA PGATE NAREA NGATE', 200)
# 2.ACT.T1/T2 (SPEC 0021, batch 2, C15): the tap distance by the deck's stepped, bevelled growth (tap_reach).
add('2.ACT.T1', 'tap_distance', 'NTAP_A NWELL SD_PMOS')
add('2.ACT.T2', 'tap_distance', 'PTAP_A PWELL SD_NMOS')
