"""Hand-specified source-rule fixtures, independent of executable PORTS values."""

def cases():
    result = []
    def emit(rule, label, shapes, fail, hierarchy=False, dbu=.001, raises=False):
        result.append(dict(rule=rule, label=label, shapes=shapes, fail=fail,
                           hierarchy=hierarchy, dbu=dbu, raises=raises))
    def rectangle(layer, x1, y1, x2, y2):
        return [layer, [x1, y1, x2, y2]]

    # Source-body layer assignments, not names guessed from the rule ID.
    grids = dict(CHIPBOUNDARY=0, KEY=1, NWELL=2, PWELL=3, HNWELL=4, HPWELL=5,
        DWELL=6, DNWELL=7, DPWELL=8, ACT=11, POLY1=12, POLY2=13, NSD=14,
        PSD=15, FVTN=17, VTN=18, VTP=19, NHRI=20, NPI=22, PPI=23, NDRIFT=24,
        PDRIFT=25, TGOX=27, JISO=28, TISO=29, ESD=52, ESDI=26, CONT=31,
        MET1=32, VIA1=33, MET2=34, VIA2=35, MET3=36, PAD=37, RES=51,
        CAP=53, HVMS=54, HVMA=55, BJT=56, DIODE=57, ESDD=59, LVSD=60)
    for name, layer in grids.items():
        for label, x, fail, hierarchy in [('on-grid', .01, False, False),
             ('positive-half-grid', .005, True, False), ('negative-half-grid', -.005, True, False),
             ('child-rotated', .005, True, True)]:
            emit('OFFGRID_'+name, label, [rectangle(layer, x, 0, 2+x, 2)], fail, hierarchy)
    emit('OFFGRID_FVTN', 'source-does-not-check-layer-16', [rectangle(16, .005, 0, 2.005, 2)], False)
    emit('OFFGRID_MET1', 'finer-dbu', [rectangle(32, .005, 0, 2.005, 2)], True, dbu=.0005)
    emit('OFFGRID_MET1', 'incompatible-dbu', [rectangle(32, 0, 0, 2, 2)], True, dbu=.003, raises=True)
    emit('OFFGRID_ESDI', 'source-marker-is-not-nodrc-masked',
         [rectangle(26, .005, 0, 2.005, 2), rectangle(58, -1, -1, 3, 3)], True)

    widths = [('1.NWL.W', 2, 2.5, ''), ('1.NWL.R', 2, 5, 'res'),
        ('2.ACT.W1', 11, 1.6, 'nmos'), ('2.ACT.W1', 11, 1.6, 'pmos'),
        ('2.ACT.W3', 11, .7, 'ntap'), ('2.ACT.W3', 11, .7, 'ptap'),
        ('3.PL1.W1', 12, .5, 'gatepoly'), ('3.PL1.W3', 12, .5, ''),
        ('4.PL2.W', 13, .6, ''), ('5.NSD.W', 14, .75, ''), ('6.PSD.W', 15, .75, ''),
        ('8.MET1.W', 32, .8, ''), ('10.MET2.W', 34, 1, ''), ('12.MET3.W', 36, 1.2, ''),
        ('13.PAD.A', 37, 80, ''), ('15.CAP.W1', 12, 4.6, 'cap'), ('19.IO.W3', 12, .7, 'esdpoly')]
    for rule, layer, threshold, context in widths:
        for label, delta, fail, hierarchy in [('below', -.01, True, False),
             ('boundary', 0, False, False), ('above', .01, False, False), ('child-rotated', -.01, True, True)]:
            width = round(threshold+delta, 4)
            shapes = [rectangle(layer, 0, 0, width, 200)]
            if context == 'res': shapes += [rectangle(51, 0, 0, width, 200)]
            if context in ['nmos', 'pmos', 'ntap', 'ptap']:
                implant = 14 if context in ['nmos', 'ntap'] else 15
                shapes += [rectangle(implant, 0, 0, width, 200)]
                if context in ['nmos', 'pmos']:
                    shapes += [rectangle(12, -2, 50, width+2, 52)]
                if context in ['pmos', 'ntap']:
                    shapes += [rectangle(2, -20, -20, width+20, 220)]
            if context in ['gatepoly', 'esdpoly']:
                shapes += [rectangle(11, -2, 50, width+2, 52)]
            if context == 'esdpoly': shapes += [rectangle(52, -1, -1, width+1, 201)]
            if context == 'cap': shapes += [rectangle(53, -1, 50, width+1, 52)]
            emit(rule, context+'-'+label, shapes, fail, hierarchy)
    emit('13.PAD.A', 'larger-than-80-is-minimum-rule', [rectangle(37, 0, 0, 90, 100)], False)
    emit('3.PL1.W1', 'whole-interacting-poly-has-narrow-tail', [
        [12, [[0, 0], [2, 0], [2, 4], [1.2, 4], [1.2, 8], [.8, 8], [.8, 4], [0, 4]]],
        rectangle(11, -1, 0, 3, 3)], True)
    emit('8.MET1.W', 'hole-keeps-a-thin-wall', [
        [32, [0, 0, 4, .4]], [32, [0, 3.6, 4, 4]], [32, [0, 0, .4, 4]], [32, [3.6, 0, 4, 4]]], True)
    emit('8.MET1.W', 'source-nodrc-mask', [rectangle(32, 0, 0, .4, 4), rectangle(58, -1, -1, 2, 5)], False)

    for rule, layer, threshold in [('2.ACT.S', 11, 1), ('4.PL2.S1', 13, .75),
         ('5.NSD.S1', 14, .75), ('6.PSD.S1', 15, .75), ('7.CONT.S1', 31, .6),
         ('9.VIA1.S1', 33, .8), ('11.VIA2.S1', 35, .8), ('13.PAD.S', 37, 40)]:
        for label, gap, fail, hierarchy in [('below', threshold-.01, True, False),
             ('boundary', threshold, False, False), ('above', threshold+.01, False, False),
             ('child-rotated', threshold-.01, True, True), ('touch-merges', 0, False, False)]:
            emit(rule, label, [rectangle(layer, 0, 0, 4, 40), rectangle(layer, 4+gap, 0, 8+gap, 40)], fail, hierarchy)

    for rule, first, second, threshold, context in [
         ('4.PL2.S2', 13, 12, .75, ''), ('4.PL2.S3', 13, 11, .5, ''),
         ('7.CONT.S2', 31, 11, 1, 'poly1'), ('7.CONT.S5', 31, 11, 1, 'poly2'),
         ('9.VIA1.S', 33, 31, .6, 'stack'), ('11.VIA2.S', 35, 33, .6, 'stack')]:
        for label, gap, fail, hierarchy in [('below', threshold-.01, True, False),
             ('boundary', threshold, False, False), ('above', threshold+.01, False, False),
             ('child-rotated', threshold-.01, True, True)]:
            shapes = [rectangle(first, 0, 0, 4, 40), rectangle(second, 4+gap, 0, 8+gap, 40)]
            if context in ['poly1', 'poly2']:
                shapes += [rectangle(12 if context == 'poly1' else 13, 0, 0, 4, 40)]
            emit(rule, label, shapes, fail, hierarchy)
        if context == 'stack':
            emit(rule, 'stacked', [rectangle(first, 0, 0, 4, 4), rectangle(second, 0, 0, 4, 4)], True)

    enclosures = [
         ('2.ACT.E2', 11, [2], 1.4, 'pmos'), ('2.ACT.E3', 11, [2], .5, 'ntap'),
         ('7.CONT.E1', 31, [11], .5, ''), ('7.CONT.E2', 31, [12], .5, ''),
         ('7.CONT.E3', 31, [32], .6, ''), ('13.PAD.E', 37, [32, 34, 36], 2.5, '')]
    for rule, first, others, threshold, context in enclosures:
        for label, delta, fail, hierarchy in [('below', -.01, True, False),
             ('boundary', 0, False, False), ('above', .01, False, False), ('child-rotated', -.01, True, True)]:
            margin = round(threshold+delta, 4)
            size = 80 if first == 37 else 2
            shapes = [rectangle(first, 0, 0, size, size)]
            shapes += [rectangle(layer, -margin, -margin, size+margin, size+margin) for layer in others]
            if context == 'pmos':
                shapes += [rectangle(15, 0, 0, size, size), rectangle(12, .5, -1, 1.5, size+1)]
            if context == 'ntap': shapes += [rectangle(14, 0, 0, size, size)]
            emit(rule, label, shapes, fail, hierarchy)
    emit('7.CONT.E2', 'contact-only-on-active-is-not-poly-enclosure',
         [rectangle(31, 0, 0, .6, .6), rectangle(11, -1, -1, 2, 2)], False)

    presence = [('2.ACT.bad4', 11, [31]), ('3.PL1.bad1', 12, [31]),
        ('4.PL2.bad1', 13, [31]), ('8.MET1.bad1', 32, [31]), ('8.MET1.bad1', 32, [33]),
        ('10.MET2.bad1', 34, [33]), ('10.MET2.bad1', 34, [35]),
        ('11.VIA2.bad1', 35, [34, 36]), ('12.MET3.bad1', 36, [35]),
        ('7.CONT.bad2', 31, [11]), ('7.CONT.bad2', 31, [12]), ('7.CONT.bad2', 31, [13])]
    for rule, first, others in presence:
        for label, x, fail, hierarchy in [('interacts', 1, False, False),
             ('absent', 10, True, False), ('child-rotated', 10, True, True), ('edge-touch', 4, False, False)]:
            shapes = [rectangle(first, 0, 0, 4, 4)]+[rectangle(layer, x, 1, x+1, 2) for layer in others]
            emit(rule, str(others)+'-'+label, shapes, fail, hierarchy)
    for label, x, fail in [('contacted', 1, False), ('uncontacted', 10, True)]:
        emit('1.NWL.bad1', label, [rectangle(2, 0, 0, 4, 4), rectangle(11, 1, 1, 2, 2),
             rectangle(14, 1, 1, 2, 2), rectangle(31, x, 1, x+1, 2)], fail)
    emit('3.PL1.bad1', 'poly2-exclusion', [rectangle(12, 0, 0, 2, 2), rectangle(13, 0, 0, 2, 2)], False)

    for rule, first, second in [('5.NSD.O', 14, 15), ('6.PSD.O', 15, 14),
                              ('3.PL1.bad3', 12, 13), ('4.PL2.bad2', 13, 12)]:
        for label, x, fail, hierarchy in [('separate', 3, False, False), ('overlap', 1, True, False),
             ('touch-is-not-area-overlap', 2, False, False), ('child-rotated', 1, True, True)]:
            emit(rule, label, [rectangle(first, 0, 0, 2, 2), rectangle(second, x, 0, x+2, 2)], fail, hierarchy)
        if rule.startswith(('3.', '4.')):
            emit(rule, 'capacitor-exception', [rectangle(first, 0, 0, 2, 2), rectangle(second, 0, 0, 2, 2), rectangle(53, 0, 0, 2, 2)], False)
    for label, x, fail in [('clear', 3, False), ('on-gate', 1, True)]:
        emit('7.CONT.bad3', label, [rectangle(31, 0, 0, 2, 2), rectangle(11, -1, -1, 6, 3),
             rectangle(14, -1, -1, 6, 3), rectangle(12, x, 0, x+2, 2)], fail)
    for rule, first, others in [('7.CONT.bad1', 31, [32]), ('9.VIA1.bad1', 33, [32, 34])]:
        for label, edge, fail in [('covered', 3, False), ('partial-coverage', 1.9, True), ('absent', -.1, True)]:
            emit(rule, label, [rectangle(first, 0, 0, 2, 2)]+[rectangle(layer, -1, -1, edge, 3) for layer in others], fail)
    for rule, layer, good in [('7.CONT.W', 31, .6), ('9.VIA1.W', 33, .8), ('11.VIA2.W', 35, .8)]:
        for label, width, height, fail in [('valid-square', good, good, False),
             ('small', good-.01, good, True), ('large', good+.01, good, True)]:
            emit(rule, label, [rectangle(layer, 0, 0, width, height)], fail)
        emit(rule, 'nonrectangular-bbox-is-insufficient', [[layer, [[0, 0], [good, 0], [good, good], [.1, good], [.1, .1], [0, .1]]]], True)
    emit('7.CONT.W', 'bar-vertical', [rectangle(31, 0, 0, .6, 1.2)], False)
    emit('7.CONT.W', 'bar-horizontal', [rectangle(31, 0, 0, 1.2, .6)], False)
    emit('7.CONT.W', 'bar-wrong-length', [rectangle(31, 0, 0, .6, 1.19)], True)

    # Deck `ENC a b < v ... OVERLAP` (DMACRO Enc_check): an inner shape partly outside the enclosing
    # layer fails; one that does not overlap it is not measured (other rules may fire). For 2.ACT.E3
    # NTAP is clipped to NWELL, so the partial case is an NTAP edge on the NWELL edge. Appended last
    # so earlier fixtures keep their numbered names.
    for rule, first, others, threshold, context in enclosures:
        size = 80 if first == 37 else 2
        margin = threshold+1
        for label, outer, fail in [('partial-overlap', [-margin, -margin, size/2, size+margin], True),
                                   ('outside-no-overlap', [size+5, -margin, 2*size+5, size+margin], False)]:
            shapes = [rectangle(first, 0, 0, size, size)]+[[layer, outer] for layer in others]
            if context == 'pmos':
                shapes += [rectangle(15, 0, 0, size, size), rectangle(12, .5, -1, 1.5, size+1)]
            if context == 'ntap': shapes += [rectangle(14, 0, 0, size, size)]
            emit(rule, label, shapes, fail)

    # Enclosure edge cases (0439-0450). The expected values were first a reading of the deck; the
    # 2026-11-28 Calibre run agreed with all of them (golden/drc-fixtures-20261128b in
    # verification/reliability). outer-inside-inner: the outer shape lies wholly inside
    # the inner one (for 13.PAD.E a hole in each metal under the PAD). No inner edge crosses an outer
    # edge or faces its inside, so ENC ... OVERLAP is read as not firing. Exception 2.ACT.E3: NTAP is
    # NACT AND NWELL, so NTAP equals the NWELL island and every edge coincides, which fired in Calibre
    # for 0429 (coincident edge) -> expected to fire. near-outside: the inner shape is outside the outer
    # one, closer than the rule value; facing outside edges are spacing, not enclosure -> expected not
    # to fire. For 2.ACT.E3 NTAP is empty there (no NACT inside NWELL), so it is vacuous.
    for rule, first, others, threshold, context in enclosures:
        size = 80 if first == 37 else 2
        margin = threshold+1
        if first == 37:
            low, high = -margin, size+margin
            island = [[low, low, high, 30], [low, 50, high, high], [low, 30, 30, 50], [50, 30, high, 50]]
        else:
            island = [[size/4, size/4, size*3/4, size*3/4]]
        gap = round(threshold-.2, 4)
        for label, outers, fail in [('outer-inside-inner', island, context == 'ntap'),
                                    ('near-outside', [[size+gap, -margin, 2*size+gap, size+margin]], False)]:
            shapes = [rectangle(first, 0, 0, size, size)]+[[layer, box] for layer in others for box in outers]
            if context == 'pmos':
                shapes += [rectangle(15, 0, 0, size, size), rectangle(12, .5, -1, 1.5, size+1)]
            if context == 'ntap': shapes += [rectangle(14, 0, 0, size, size)]
            emit(rule, label, shapes, fail)

    # ---- Kit ANT deck (Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal), all 12 RULECHECKs.
    # The 102 fixtures Calibre judged on 2026-11-28 (golden/ant-fixtures-20261128), moved from
    # drc_cases_pending_c1b.py when drc_antenna.py ported the deck. The code is that file's, with names
    # changed for this file's rules (no leading `_`), so every case_sha256 is the one Calibre read.
    # The rationale strings are the deck reading behind each `fail`; Calibre agreed with all but the two
    # ANT_06 equality cases, which are set to Calibre's verdict below (fail=True).
    NWELL, ACT, POLY1, POLY2, NSD, PSD = 2, 11, 12, 13, 14, 15
    CONT, MET1, VIA1, MET2, VIA2, MET3 = 31, 32, 33, 34, 35, 36
    CAP, DIODE = 53, 57

    def snap(v):
        return round(v + 0.0, 4)

    def R(layer, x1, y1, x2, y2):
        return [layer, [snap(x1), snap(y1), snap(x2), snap(y2)]]

    def P(layer, points):
        return [layer, [[snap(x), snap(y)] for x, y in points]]

    def ant(rule, label, shapes, fail, rationale, hierarchy=False, uncertain=False, calc=None):
        emit(rule, label, shapes, fail, hierarchy)

    L_GATE = .5

    def mos(wg, implant=NSD, marker=None, head=True):
        """NMOS-like gate at the origin: ACT x[-1.5,2.0] y[0,wg]; POLY1 x[0,0.5]; Ag = 0.5*wg."""
        s = [R(ACT, -1.5, 0, L_GATE + 1.5, wg)]
        if implant:
            s.append(R(implant, -2, -.5, L_GATE + 2, wg + .5))
        if marker:
            s.append(R(marker, -2, -.5, L_GATE + 2, wg + .5))
        if head:
            s += [R(POLY1, 0, -.6, L_GATE, wg + 2.0), R(POLY1, -.3, wg + 1.6, L_GATE + .3, wg + 2.7),
                  R(CONT, -.05, wg + 1.85, .55, wg + 2.45)]
        return s

    def diode(wg, w=1.0, h=1.0, dy=0.0, implant=NSD, marker=None):
        """Contacted ACT+implant region (ALL_SD) under the M1 pad; area w*h."""
        x1, x2, y1 = 1.5 - w / 2, 1.5 + w / 2, wg + 2.0 + dy
        s = [R(ACT, x1, y1, x2, y1 + h), R(implant, x1 - .1, y1 - .1, x2 + .1, y1 + h + .1),
             R(CONT, 1.2, wg + 2.2 + dy, 1.8, wg + 2.8 + dy)]
        if implant == PSD:
            s.append(R(NWELL, 0.0, y1 - 1, 3.0, y1 + h + 1))
        if marker:
            s.append(R(marker, x1 - .1, y1 - .1, x2 + .1, y1 + h + .1))
        return s

    def m1_wire(wg, H):
        return R(MET1, -.5, wg + 1.5, 2.5, wg + 1.5 + H)        # P = 2(3+H)

    def m1_pad(wg, x2=4.0):
        return [R(MET1, -.5, wg + 1.5, x2, wg + 3.5), R(VIA1, 2.9, wg + 2.1, 3.7, wg + 2.9)]

    def m2_pad(wg):
        return [R(MET2, 2.3, wg + 1.5, 8.0, wg + 3.5), R(VIA2, 6.6, wg + 2.1, 7.4, wg + 2.9)]

    def comb(layer, x0, y0, bus_h, fingers, l):
        """2-wide bus x[x0,x0+2] + `fingers` 2-wide fingers of length l at pitch 4; P = 2(2+bus_h) + 2*fingers*l."""
        pts = [(x0, y0), (x0 + 2, y0)]
        for i in range(fingers):
            yb, yt = y0 + 2 + 4 * i, y0 + 4 + 4 * i
            pts += [(x0 + 2, yb), (x0 + 2 + l, yb), (x0 + 2 + l, yt), (x0 + 2, yt)]
        pts += [(x0 + 2, y0 + bus_h), (x0, y0 + bus_h)]
        assert 4 * fingers + 2 <= bus_h
        return P(layer, pts)

    # ---------------- ANT_01: poly perimeter, no diode exemption
    rule = 'ANT_01'
    base = ('deck: CONNECT GATE POLY; NET AREA RATIO POLY GATE > 200 [PERIMETER(POLY)*0.25/AREA(GATE)]; '
            'GATE = (ACT AND NSD|PSD, NOT CAP|BJT|DIODE) AND (POLY1 OR POLY2). ')
    wg = 2.0
    ag = L_GATE * wg

    def poly_case(H, extra=(), implant=NSD, marker=None):
        s = [R(ACT, -1.5, 0, 2.0, wg)]
        if implant:
            s.append(R(implant, -2, -.5, 2.5, wg + .5))
        if marker:
            s.append(R(marker, -2, -.5, 2.5, wg + .5))
        return s + [R(POLY1, 0, -.6, L_GATE, -.6 + H)] + list(extra)
    for label, H, fail, h in [('below', 399.49, False, False), ('boundary', 399.5, False, False),
                              ('above', 399.51, True, False), ('child-rotated-above', 399.51, True, True),
                              ('far-below', 100, False, False), ('far-above', 800, True, False)]:
        p = 2 * (L_GATE + H)
        ratio = .25 * p / ag
        ant(rule, label, poly_case(H), fail,
             base + 'Ag=%g (0.5x%g); poly 0.5 x %g single rect, P=%g -> ratio %.4f vs 200.' % (ag, wg, H, snap(p), ratio),
             h, calc=dict(Ag=ag, P=snap(p), ratio=ratio, limit=200, perim_layer='POLY'))
    p = 2 * (L_GATE + 490.6)
    ant(rule, 'poly2-extension-counted', poly_case(100, [R(POLY2, 0, 90, L_GATE, 490)]), True,
         base + 'POLY1 100 long + overlapping POLY2 to y=490: POLY = POLY1 OR POLY2 merges, P=%g -> ratio %.4f.'
         % (snap(p), .25 * p / ag), uncertain=True, calc=dict(Ag=ag, P=snap(p), ratio=.25 * p / ag, limit=200))
    p = 2 * (L_GATE + 600)
    ant(rule, 'second-gate-halves-ratio',
         poly_case(600, [R(ACT, -1.5, 300, 2.0, 302), R(NSD, -2, 299.5, 2.5, 302.5)]), False,
         base + 'poly P=%g crosses two 0.5x2 gates: Ag=2 -> ratio %.4f (one gate alone would be %.4f).'
         % (snap(p), .25 * p / 2, .25 * p / ag), calc=dict(Ag=2.0, P=snap(p), ratio=.25 * p / 2, limit=200))
    ant(rule, 'no-implant-no-gate', poly_case(800, implant=None), False,
         base + 'ACT without NSD/PSD is not ACTIVE_ALL -> no GATE -> !!AREA(GATE)=0.')
    ant(rule, 'cap-marker-removes-gate', poly_case(800, marker=CAP), False,
         base + 'CAP over the active removes it from ACTIVE_ALL -> no GATE.')

    # ---------------- ANT_02_1 / ANT_03_1: MET1 perimeter
    rule = 'ANT_02_1'
    base = ('deck: CONNECT MET1 ALL_SD/POLY BY CONT, GATE-POLY; ACTIVE_DIODE1 = NET AREA ALL_SD >= 0.202; '
            'METAL1_WO_DIODE = MET1 on nets without diode; NET AREA RATIO METAL1_WO_DIODE GATE > 400 '
            '[PERIMETER*0.525/AREA(GATE)]. ')
    wg = 2.1
    ag = L_GATE * wg

    def m1_ratio(H):
        p = 2 * (3 + H)
        return snap(p), .525 * p / ag
    for label, H, fail, h in [('below', 396.99, False, False), ('boundary', 397, False, False),
                              ('above', 397.01, True, False), ('child-rotated-above', 397.01, True, True),
                              ('far-below', 200, False, False), ('ratio800-no-diode', 797, True, False)]:
        p, ratio = m1_ratio(H)
        ant(rule, label, mos(wg) + [m1_wire(wg, H)], fail,
             base + 'Ag=%g; M1 3 x %g single rect, P=%g -> ratio %.4f vs 400.' % (ag, H, p, ratio), h,
             calc=dict(Ag=ag, P=p, ratio=ratio, limit=400, perim_layer='MET1'))
    p, ratio = m1_ratio(797)
    dtxt = base + 'M1 P=%g, ratio %.4f (> 400 without diode). ' % (p, ratio)
    for label, d, fail, unc, why in [
            ('ratio800-ndiode-1.0', diode(wg), False, False, 'N+ 1x1 diode on the net -> WITH_DIODE, limit 400*1+2200'),
            ('ratio800-pdiode-1.0', diode(wg, implant=PSD), False, False, 'P+ 1x1 diode in NWELL -> counts too'),
            ('ratio800-diode-marker', diode(wg, marker=DIODE), True, True,
             'DIODE layer over the diode: EXTLAYER removes it from ACTIVE_ALL -> no diode'),
            ('ratio800-diode-0.200', diode(wg, .2, 1.0), True, False, 'diode area 0.200 < 0.202 -> not a diode'),
            ('ratio800-diode-0.202', diode(wg, .2, 1.01), False, True, 'diode area 0.202 >= 0.202 -> diode'),
            ('ratio800-diode-0.204', diode(wg, .2, 1.02), False, False, 'diode area 0.204 -> diode'),
            ('ratio800-two-diodes-0.12-each', diode(wg, .2, .6) + diode(wg, .2, .6, dy=8), False, True,
             'two 0.12 diodes on the net: NET AREA sums per net -> 0.24 >= 0.202')]:
        ant(rule, label, mos(wg) + [m1_wire(wg, 797)] + d, fail, dtxt + why + '.', uncertain=unc,
             calc=dict(Ag=ag, P=p, ratio=ratio, limit=400))
    ant(rule, 'ratio800-own-drain-as-diode',
         mos(wg) + [m1_wire(wg, 797), R(CONT, 1.0, .5, 1.6, 1.1), R(MET1, .9, .4, 2.5, wg + 1.6)], False,
         dtxt + 'M1 also contacts the transistor drain (ALL_SD 1.5x2.1): own S/D counts as diode.')
    jumper = [R(VIA1, 1.5, wg + 5.0, 2.3, wg + 5.8)] + \
        [R(ACT, 10, wg + 2, 11, wg + 3), R(NSD, 9.9, wg + 1.9, 11.1, wg + 3.1), R(CONT, 10.2, wg + 2.2, 10.8, wg + 2.8),
         R(MET1, 9.5, wg + 1.5, 14.5, wg + 6.5), R(VIA1, 12.9, wg + 5.0, 13.7, wg + 5.8),
         R(MET2, 1.0, wg + 4.5, 14.2, wg + 6.3)]
    ant(rule, 'ratio800-diode-only-via-m2', mos(wg) + [m1_wire(wg, 797)] + jumper, True,
         dtxt + 'diode reached only through an M2 jumper: at the M1 step (no MET2 in CONNECT) the gate net '
         'has no diode -> error (partial-net check).')
    ant(rule, 'ratio800-no-implant-no-gate', mos(wg, implant=None) + [m1_wire(wg, 797)], False,
         dtxt + 'no NSD on the transistor -> no GATE.')

    rule = 'ANT_03_1'
    base = ('deck: METAL1_WITH_DIODE; NET AREA RATIO ... > 0 [(PERIMETER(M1)*0.525 - AREA(GATE)*(AREA(DIODE)*400+2200))'
            '*!!AREA(GATE)] -> fail when 0.525*P/Ag > 400*Ad+2200. ')
    wg = .42
    ag = L_GATE * wg
    for label, H, d, ad, fail, h in [
            ('below', 516.99, diode(wg), 1.0, False, False), ('boundary', 517, diode(wg), 1.0, False, False),
            ('above', 517.01, diode(wg), 1.0, True, False), ('child-rotated-above', 517.01, diode(wg), 1.0, True, True),
            ('far-above', 1000, diode(wg), 1.0, True, False),
            ('diode-2.0-raises-limit', 517.01, diode(wg, 1.0, 2.0), 2.0, False, False)]:
        p = 2 * (3 + H)
        lim = 400 * ad + 2200
        ant(rule, label, mos(wg) + [m1_wire(wg, H)] + d, fail,
             base + 'Ag=%g, Ad=%g; M1 P=%g -> ratio %.4f vs limit %g; expr %.5f.'
             % (ag, ad, snap(p), .525 * p / ag, lim, .525 * p - ag * lim), h,
             calc=dict(Ag=ag, Ad=ad, P=snap(p), ratio=.525 * p / ag, limit=lim, perim_layer='MET1'))
    p = 2 * (3 + 517.01)
    ant(rule, 'diode-0.200-falls-to-ANT_02_1', mos(wg) + [m1_wire(wg, 517.01)] + diode(wg, .2, 1.0), False,
         base + 'diode 0.200 < 0.202 -> net is WO_DIODE, ANT_03_1 silent; ANT_02_1 fires (ratio %.4f).' % (.525 * p / ag))

    # ---------------- ANT_02_2 / ANT_03_2: MET2 perimeter
    def m2_case(wg, H, extra=(), via=True):
        s = mos(wg) + [m1_pad(wg)[0]] + ([m1_pad(wg)[1]] if via else [])
        return s + [R(MET2, 2.3, wg + 1.5, 4.3, wg + 1.5 + H)] + list(extra)   # P = 2(2+H)
    rule = 'ANT_02_2'
    base = ('deck: CONNECT MET2-MET1 BY VIA1 (+M1 to ALL_SD/POLY); METAL2_WO_DIODE; NET AREA RATIO METAL2_WO_DIODE GATE > 400 '
            '[PERIMETER*0.525/AREA(GATE)]; only MET2 perimeter counts. ')
    wg = 2.1
    ag = L_GATE * wg
    for label, H, fail, h in [('below', 397.99, False, False), ('boundary', 398, False, False),
                              ('above', 398.01, True, False), ('child-rotated-above', 398.01, True, True),
                              ('ratio800-no-diode', 798, True, False)]:
        p = 2 * (2 + H)
        ant(rule, label, m2_case(wg, H), fail,
             base + 'Ag=%g; M2 2 x %g, P=%g -> ratio %.4f.' % (ag, H, snap(p), .525 * p / ag), h,
             calc=dict(Ag=ag, P=snap(p), ratio=.525 * p / ag, limit=400, perim_layer='MET2'))
    ant(rule, 'ratio800-ndiode-1.0', m2_case(wg, 798, diode(wg)), False,
         base + 'ratio 800 with a 1x1 diode under the M1 pad -> WITH_DIODE (limit 2600).')
    ant(rule, 'ratio800-diode-0.200', m2_case(wg, 798, diode(wg, .2, 1.0)), True,
         base + 'ratio 800, diode area 0.200 -> not a diode.')
    ant(rule, 'ratio800-m2-floating', m2_case(wg, 798, via=False), False,
         base + 'no VIA1: M2 is not on the gate net.')
    cum = mos(wg) + [R(MET1, -.5, wg + 1.5, 4.0, wg + 1.5 + 295.5), R(VIA1, 2.9, wg + 2.1, 3.7, wg + 2.9),
                      R(MET2, 2.3, wg + 1.5, 4.3, wg + 1.5 + 298)]
    ant(rule, 'cumulative-m1-300-m2-300', cum, False,
         base + 'M1 4.5 x 295.5 (P=600, ratio 300) + M2 2 x 298 (P=600, ratio 300): per-layer check, '
         'deck does not sum layers -> neither ANT_02_1 nor ANT_02_2.', uncertain=True,
         calc=dict(Ag=ag, P_M1=600, P_M2=600, ratio_M1=300, ratio_M2=300, limit=400))
    rule = 'ANT_03_2'
    base = ('deck: METAL2_WITH_DIODE; expr (PERIMETER(M2)*0.525 - AREA(GATE)*(AREA(DIODE)*400+2200))*!!AREA(GATE) > 0. ')
    wg = .42
    ag = L_GATE * wg
    for label, H, fail, h in [('below', 517.99, False, False), ('boundary', 518, False, False),
                              ('above', 518.01, True, False), ('child-rotated-above', 518.01, True, True)]:
        p = 2 * (2 + H)
        ant(rule, label, m2_case(wg, H, diode(wg)), fail,
             base + 'Ag=%g, Ad=1; M2 P=%g -> ratio %.4f vs 2600; expr %.5f.'
             % (ag, snap(p), .525 * p / ag, .525 * p - ag * 2600), h,
             calc=dict(Ag=ag, Ad=1.0, P=snap(p), ratio=.525 * p / ag, limit=2600, perim_layer='MET2'))
    ant(rule, 'diode-0.200-falls-to-ANT_02_2', m2_case(wg, 518.01, diode(wg, .2, 1.0)), False,
         base + 'diode 0.200 -> WO_DIODE; ANT_03_2 silent, ANT_02_2 fires.')

    # ---------------- ANT_02_3 / ANT_03_3: MET3 perimeter, thickness 0.870
    def m3_case(wg, m3, extra=(), via2=True):
        s = mos(wg) + m1_pad(wg) + [m2_pad(wg)[0]] + ([m2_pad(wg)[1]] if via2 else [])
        return s + [m3] + list(extra)
    rule = 'ANT_02_3'
    base = ('deck: CONNECT MET3-MET2 BY VIA2, MET2-MET1 BY VIA1; METAL3_WO_DIODE; NET AREA RATIO > 400 '
            '[PERIMETER(M3)*0.870/AREA(GATE)]. ')
    wg = 3.48
    ag = L_GATE * wg
    for label, H, fail, h in [('below', 397.99, False, False), ('boundary', 398, False, False),
                              ('above', 398.01, True, False), ('child-rotated-above', 398.01, True, True),
                              ('ratio800-no-diode', 798, True, False)]:
        p = 2 * (2 + H)
        ant(rule, label, m3_case(wg, R(MET3, 6.0, wg + 1.5, 8.0, wg + 1.5 + H)), fail,
             base + 'Ag=%g; M3 2 x %g, P=%g -> ratio %.4f.' % (ag, H, snap(p), .87 * p / ag), h,
             calc=dict(Ag=ag, P=snap(p), ratio=.87 * p / ag, limit=400, perim_layer='MET3'))
    ant(rule, 'ratio800-ndiode-1.0', m3_case(wg, R(MET3, 6.0, wg + 1.5, 8.0, wg + 799.5), diode(wg)), False,
         base + 'ratio 800 with a 1x1 diode under the M1 pad -> WITH_DIODE.')
    ant(rule, 'ratio800-m3-floating', m3_case(wg, R(MET3, 6.0, wg + 1.5, 8.0, wg + 799.5), via2=False), False,
         base + 'no VIA2: M3 not on the gate net.')
    cum = mos(wg) + [R(MET1, -.5, wg + 1.5, 4.0, wg + 1.5 + 575.5), R(VIA1, 2.9, wg + 2.1, 3.7, wg + 2.9),
                      R(MET2, 2.3, wg + 1.5, 8.0, wg + 1.5 + 574.3), R(VIA2, 6.6, wg + 2.1, 7.4, wg + 2.9),
                      R(MET3, 6.0, wg + 1.5, 8.0, wg + 1.5 + 348)]
    ant(rule, 'cumulative-m1-m2-m3-350-each', cum, False,
         base + 'Ag=1.74; M1 P=1160 (0.525 -> 350), M2 P=1160 (350), M3 P=700 (0.87 -> 350): each layer below 400, '
         'sum 1050; deck is per-layer -> no ANT_02_x.', uncertain=True,
         calc=dict(Ag=ag, P_M1=1160, P_M2=1160, P_M3=700, ratio_each=350, limit=400))
    rule = 'ANT_03_3'
    base = ('deck: METAL3_WITH_DIODE; expr (PERIMETER(M3)*0.870 - AREA(GATE)*(AREA(DIODE)*8000+30000))*!!AREA(GATE) > 0 '
            '(the deck uses the comment\'s "M6 single layer" formula for MET3). M3 is a comb (bus 2x402 + 100 fingers) '
            'so P = 808 + 200*l. ')
    wg = .87
    ag = L_GATE * wg
    for label, l, fail, h in [('below', 90.95, False, False), ('boundary', 90.96, False, False),
                              ('above', 90.97, True, False), ('child-rotated-above', 90.97, True, True)]:
        p = 808 + 200 * l
        ant(rule, label, m3_case(wg, comb(MET3, 6.0, wg + 1.5, 402, 100, l), diode(wg)), fail,
             base + 'Ag=%g, Ad=1 -> limit 38000; l=%g, P=%g -> ratio %.4f; expr %.5f.'
             % (ag, l, snap(p), .87 * p / ag, .87 * p - ag * 38000), h,
             calc=dict(Ag=ag, Ad=1.0, P=snap(p), ratio=.87 * p / ag, limit=38000, perim_layer='MET3'))
    wg2 = 3.48
    ant(rule, 'ratio4000-uses-m6-formula',
         m3_case(wg2, comb(MET3, 6.0, wg2 + 1.5, 402, 100, 35.96), diode(wg2)), False,
         base + 'Ag=1.74, Ad=1, P=8000 -> ratio 4000: above the M1-5 formula (2600) but below the deck\'s 38000.',
         calc=dict(Ag=1.74, Ad=1.0, P=8000, ratio=4000, limit=38000, perim_layer='MET3'))
    ant(rule, 'diode-0.200-falls-to-ANT_02_3', m3_case(wg, comb(MET3, 6.0, wg + 1.5, 402, 100, 90.97),
                                                        diode(wg, .2, 1.0)), False,
         base + 'diode 0.200 -> WO_DIODE; ANT_03_3 silent, ANT_02_3 fires.')

    # ---------------- ANT_04: contact-on-poly area
    rule = 'ANT_04'
    base = ('deck: CONT_ANTENNA = CONT AND POLY; CONNECT CONT_ANTENNA POLY BY CONT, GATE-POLY; '
            'NET AREA RATIO CONT_ANTENNA CONT GATE > 10 [AREA(CONT_ANTENNA)/AREA(GATE)]. ')
    wg = .72
    ag = L_GATE * wg

    def cont_case(n_full, last_h=None, half_off=0):
        n = n_full + (1 if last_h else 0)
        s = [R(ACT, -1.5, 0, 2.0, wg), R(NSD, -2, -.5, 2.5, wg + .5), R(POLY1, 0, -.6, L_GATE, wg + 2.0),
             R(POLY1, -.3, wg + 1.6, .8 + 1.2 * (max(n, half_off) - 1), wg + 3.9)]
        for i in range(n_full):
            s.append(R(CONT, -.05 + 1.2 * i, wg + 1.85, .55 + 1.2 * i, wg + 2.45))
        if last_h:
            i = n_full
            s.append(R(CONT, -.05 + 1.2 * i, wg + 1.85, .55 + 1.2 * i, wg + 1.85 + last_h))
        for i in range(half_off):
            s.append(R(CONT, -.05 + 1.2 * i, wg + 3.6, .55 + 1.2 * i, wg + 4.2))
        return s
    for label, nf, lh, fail, h in [('below', 9, .59, False, False), ('boundary-10', 10, None, False, False),
                                   ('above', 9, .61, True, False), ('child-rotated-above', 9, .61, True, True),
                                   ('far-above-15', 15, None, True, False), ('far-below-3', 3, None, False, False)]:
        area = .36 * nf + (.6 * lh if lh else 0)
        ant(rule, label, cont_case(nf, lh), fail,
             base + 'Ag=%g; %d contacts 0.6x0.6%s on the gate poly: area %.4f -> ratio %.4f vs 10.'
             % (ag, nf, ' + one 0.6x%g' % lh if lh else '', area, area / ag), h,
             calc=dict(Ag=ag, A=snap(area), ratio=area / ag, limit=10))
    ant(rule, 'half-off-poly-counts-overlap-only', cont_case(7, None, 5), False,
         base + '7 full contacts + 5 contacts half over the poly edge: AND area 2.52+0.90=3.42 -> 9.5 '
         '(whole contacts would give 12).', calc=dict(Ag=ag, A=3.42, ratio=9.5, limit=10))

    # ---------------- ANT_05_x / ANT_06_0x: via area
    def via_row(L, x0, wg, n, last_h=None):
        s = [R(L, x0 + 1.6 * i, wg + 2.1, x0 + 1.6 * i + .8, wg + 2.9) for i in range(n)]
        if last_h:
            s.append(R(L, x0 + 1.6 * n, wg + 2.1, x0 + 1.6 * n + .8, wg + 2.1 + last_h))
        return s, x0 + 1.6 * (n if last_h else n - 1) + .8 + .5

    def via_array(L, x0, wg, n_full, odd_h=None, cols=12):
        s = []
        for k in range(n_full):
            i, j = k % cols, k // cols
            s.append(R(L, x0 + 1.6 * i, wg + 2.1 + 1.6 * j, x0 + 1.6 * i + .8, wg + 2.9 + 1.6 * j))
        if odd_h:
            i, j = n_full % cols, n_full // cols
            s.append(R(L, x0 + 1.6 * i, wg + 2.1 + 1.6 * j, x0 + 1.6 * i + .5, wg + 2.1 + 1.6 * j + odd_h))
        rows = (n_full + (1 if odd_h else 0) + cols - 1) // cols
        return s, x0 + 1.6 * (cols - 1) + .8 + .5, wg + 2.1 + 1.6 * (rows - 1) + .8 + .5

    def v1_case(wg, vias, xe, ye=None, extra=()):
        ye = ye if ye is not None else wg + 3.5
        return mos(wg) + [R(MET1, -.5, wg + 1.5, xe, ye), R(MET2, 2.5, wg + 1.5, xe, ye)] + vias + list(extra)

    def v2_case(wg, vias, xe, ye=None, extra=()):
        ye = ye if ye is not None else wg + 3.5
        return mos(wg) + m1_pad(wg) + [R(MET2, 2.3, wg + 1.5, xe, ye), R(MET3, 4.5, wg + 1.5, xe, ye)] + vias + list(extra)

    for vrule, L, x0, mk, nm, conn in [('ANT_05_1', VIA1, 3.0, v1_case, 'VIA1', 'CONNECT VIA1 MET1 (no MET2)'),
                                       ('ANT_05_2', VIA2, 5.0, v2_case, 'VIA2', 'CONNECT VIA2 MET2, MET2-MET1 BY VIA1')]:
        base = ('deck: %s; %s_WO_DIODE; NET AREA RATIO > 20 [!AREA(DIODE)*!!AREA(GATE)*AREA(%s_WO_DIODE)/AREA(GATE)]. '
                % (conn, nm, nm))
        wg = .64
        ag = L_GATE * wg
        for label, nf, lh, d, fail, h in [
                ('below', 9, .79, (), False, False), ('boundary-10', 10, None, (), False, False),
                ('above', 9, .81, (), True, False), ('child-rotated-above', 9, .81, (), True, True),
                ('far-above-15', 15, None, (), True, False), ('far-below-5', 5, None, (), False, False),
                ('15-with-diode-1.0', 15, None, diode(wg), False, False),
                ('15-with-diode-0.200', 15, None, diode(wg, .2, 1.0), True, False),
                ('15-with-diode-0.202', 15, None, diode(wg, .2, 1.01), False, True)]:
            vias, xe = via_row(L, x0, wg, nf, lh)
            area = .64 * nf + (.8 * lh if lh else 0)
            ant(vrule, label, mk(wg, vias, xe, extra=d), fail,
                 base + 'Ag=%g; %d vias 0.8x0.8%s: area %.4f -> ratio %.4f vs 20%s.'
                 % (ag, nf, ' + one 0.8x%g' % lh if lh else '', area, area / ag,
                    '; diode %s' % ('present -> exempt' if d and not fail else 'too small -> not a diode') if d else ''),
                 h, uncertain=('0.202' in label),
                 calc=dict(Ag=ag, A=snap(area), ratio=area / ag, limit=20))

    for vrule, L, x0, mk, nm, fallback in [('ANT_06_01', VIA1, 3.0, v1_case, 'VIA1', 'ANT_05_1'),
                                           ('ANT_06_02', VIA2, 5.0, v2_case, 'VIA2', 'ANT_05_2')]:
        base = ('deck: %s_WITH_DIODE; expr (AREA(%s_WITH_DIODE) - AREA(GATE)*(AREA(DIODE)*83.33+75))*!!AREA(GATE) > 0. '
                % (nm, nm))
        wg = 1.0
        ag = L_GATE * wg
        lim = ag * (83.33 * 1.0 + 75)
        # boundary: exact arithmetic equals the limit, but Calibre fired (124): 83.33 is not binary-exact.
        for label, nf, oh, fail, h in [('below', 123, .88, False, False), ('boundary', 123, .89, True, False),
                                       ('above', 123, .90, True, False), ('child-rotated-above', 123, .90, True, True),
                                       ('far-above-132', 132, None, True, False), ('far-below-50', 50, None, False, False)]:
            vias, xe, ye = via_array(L, x0, wg, nf, oh)
            area = .64 * nf + (.5 * oh if oh else 0)
            ant(vrule, label, mk(wg, vias, xe, ye, diode(wg)), fail,
                 base + 'Ag=0.5, Ad=1 -> allowed via area %.5f; %d vias%s: area %.4f; expr %.5f.'
                 % (lim, nf, ' + one 0.5x%g' % oh if oh else '', area, area - lim), h,
                 calc=dict(Ag=ag, Ad=1.0, A=snap(area), allowed=lim))
        wg = .64
        vias, xe, ye = via_array(L, x0, wg, 50)
        lim2 = .32 * (83.33 * .3 + 75)
        ant(vrule, 'coefficient-83.33-literal-50-vias', mk(wg, vias, xe, ye, diode(wg, .5, .6)), True,
             base + 'Ag=0.32, Ad=0.30 -> allowed %.6f (83.33 literal; 250/3 would give exactly 32); '
             '50 vias = 32.0 -> exceeds by %.5f.' % (lim2, 32 - lim2), uncertain=True,
             calc=dict(Ag=.32, Ad=.3, A=32.0, allowed=lim2))
        wg = 1.0
        vias, xe, ye = via_array(L, x0, wg, 132)
        ant(vrule, 'no-diode-goes-to-%s' % fallback, mk(wg, vias, xe, ye), False,
             base + '132 vias without diode: %s_WITH_DIODE empty -> silent; %s fires.' % (nm, fallback))

    # ---- Batch 1 of the unported DRC deck rules (SPEC 0021): metal spacing by width class, via
    # enclosure by width class, via arrays, pad pitch. The 228 fixtures Calibre judged on 2026-11-28
    # (golden/drc-fixtures-20261128c), moved from drc_cases_pending_c1b.py when drc_ports.py ported the
    # rules. The code is that file's, with names changed for this file's rules (no leading `_`, no import:
    # floor(s / sqrt 2 * 100) is int(s / 2 ** .5 * 100), the same float), so every case_sha256 is the one
    # Calibre read. The rationale strings are the deck reading behind each `fail`; Calibre agreed with all.
    PAD = 37

    def c1b(rule, label, shapes, fail, rationale, hierarchy=False, uncertain=False):
        emit(rule, label, shapes, fail, hierarchy)

    def diag(s):
        """Grid offsets d (dx=dy) just inside / outside Euclidean corner distance s."""
        d_in = int(s / 2 ** .5 * 100) / 100
        d_out = snap(d_in + .01)
        assert d_in * 2 ** .5 < s <= d_out * 2 ** .5
        return snap(d_in), d_out

    def plate_tail(layer):
        """20x20 plate (width >= 10) with a 2-wide, 20-long tail on its right side."""
        return P(layer, [(0, 0), (20, 0), (20, 9), (40, 9), (40, 11), (20, 11), (20, 20), (0, 20)])

    # metal spacing S1 (both narrow) and S2 (one or both wide)
    metals = [('8.MET1', MET1, .8, 1.0, 'MET1'), ('10.MET2', MET2, 1.0, 1.2, 'MET2'),
              ('12.MET3', MET3, 1.0, 1.2, 'MET3')]
    n, length = 2.0, 40
    for prefix, L, s1, s2, name in metals:
        S1, S2 = prefix + '.S1', prefix + '.S2'
        gm = snap((s1 + s2) / 2)
        un = '%sUN10 = WITH WIDTH %s < 10' % (name, name)
        up = '%sUP10 = WITH WIDTH %s >= 10' % (name, name)
        r1 = 'deck: OneSpace_check %sUN10 %g -> EXT %sUN10 < %g ABUT < 90 SINGULAR REGION; %s. ' % (name, s1, name, s1, un)
        r2 = 'deck: TwoSpace_check %sUP10 %s %g -> EXT %sUP10 %s < %g ABUT < 90 SINGULAR REGION; %s. ' % (name, name, s2, name, name, s2, up)

        def pair(w1, w2, g):
            return [R(L, 0, 0, w1, length), R(L, w1 + g, 0, w1 + g + w2, length)]

        # ---- S1: both lines narrow
        for label, g, fail, h in [('below', s1 - .01, True, False), ('boundary', s1, False, False),
                                  ('above', s1 + .01, False, False), ('child-rotated', s1 - .01, True, True),
                                  ('touch-merges', 0, False, False)]:
            c1b(S1, label, pair(n, n, snap(g)), fail,
                 r1 + 'two %g-wide x %g lines, gap %g vs %g.' % (n, length, snap(g), s1), h)
        for w, fail in [(9.99, True), (10.0, False), (10.01, False)]:
            c1b(S1, 'both-width-%.2f-gap-below' % w, pair(w, w, snap(s1 - .01)), fail,
                 r1 + 'both lines %.2f wide at gap %g: %s. (S2 also fires for >=10.)'
                 % (w, snap(s1 - .01), 'both UN10 -> error' if fail else 'both UP10 -> not in S1 layer'),
                 uncertain=(w == 10.0))
        c1b(S1, 'narrow-to-wide-gap-below', pair(20, n, snap(s1 - .01)), False,
             r1 + '20-wide (UP10) next to 2-wide at gap %g: only one UN10 polygon -> no S1 pair (S2 fires).' % snap(s1 - .01))
        for label, g, fail in [('notch-below', snap(s1 - .01), True), ('notch-boundary', s1, False)]:
            pts = [(0, 0), (4 + g, 0), (4 + g, 20), (2 + g, 20), (2 + g, 2), (2, 2), (2, 20), (0, 20)]
            c1b(S1, label, [P(L, pts)], fail,
                 r1 + 'single narrow U polygon, notch %g: single-layer EXT measures notches.' % g)
        d_in, d_out = diag(s1)
        for label, d, fail in [('corner-diagonal-below', d_in, True), ('corner-diagonal-above', d_out, False)]:
            c1b(S1, label, [R(L, 0, 0, n, length), R(L, n + d, length + d, 2 * n + d, 2 * length + d)], fail,
                 r1 + 'corner-to-corner dx=dy=%g -> Euclidean %.4f vs %g.' % (d, d * 2 ** .5, s1))
        c1b(S1, 'corner-touch-singular', [R(L, 0, 0, n, length), R(L, n, length, 2 * n, 2 * length)], True,
             r1 + 'two narrow lines touching at one vertex: SINGULAR keyword.', uncertain=True)
        c1b(S1, 'narrow-tail-of-wide-below', [plate_tail(L), R(L, 25, 11 + s1 - .01, 45, 13 + s1 - .01)], True,
             r1 + 'T: 20x20 plate + 2-wide tail; 2-wide wire parallel to the tail at gap %g, 5 um from plate. '
             'If WITH WIDTH keeps only the >=10 region, the tail is UN10 -> S1 error; '
             'if it selects whole polygons, no S1 error (S2 would fire instead).' % snap(s1 - .01), uncertain=True)

        # ---- S2: one or both lines wide
        def wide_pair(g, w=20, w2=n):
            return [R(L, 0, 0, w, length), R(L, w + g, 0, w + g + w2, length)]
        for label, g, fail, h in [('below', s2 - .01, True, False), ('boundary', s2, False, False),
                                  ('above', s2 + .01, False, False), ('child-rotated', s2 - .01, True, True)]:
            c1b(S2, label, wide_pair(snap(g)), fail,
                 r2 + '20-wide plate and 2-wide line, gap %g vs %g.' % (snap(g), s2), h)
        c1b(S2, 'wide-to-wide-below', wide_pair(snap(s2 - .01), 20, 20), True,
             r2 + 'two 20-wide plates, gap %g.' % snap(s2 - .01))
        for w, fail in [(9.99, False), (10.0, True), (10.01, True)]:
            c1b(S2, 'width-%.2f-gap-mid' % w, wide_pair(gm, w), fail,
                 r2 + '%.2f-wide line + 2-wide line at gap %g (S1 %g passes): %s.'
                 % (w, gm, s1, 'UP10 -> error' if fail else 'UN10 -> S2 not applicable'),
                 uncertain=(w == 10.0))
        c1b(S2, 'facing-short-side-gap-mid',
             [R(L, 0, 0, 40, 10), R(L, 40 + gm, -15, 42 + gm, 25)], True,
             r2 + '40x10 plate (width 10); line faces its 10-long end at gap %g.' % gm, uncertain=True)
        c1b(S2, 'short-parallel-run-gap-mid',
             [R(L, 0, 0, 20, 20), R(L, 20 + gm, 19, 22 + gm, 59)], True,
             r2 + 'parallel run only 1 um at gap %g; deck has no run-length condition.' % gm)
        d_in, d_out = diag(s2)
        for label, d, fail in [('corner-diagonal-below', d_in, True), ('corner-diagonal-above', d_out, False)]:
            c1b(S2, label, [R(L, 0, 0, 20, 20), R(L, 20 + d, 20 + d, 22 + d, 60 + d)], fail,
                 r2 + 'plate corner to line corner dx=dy=%g -> Euclidean %.4f vs %g.' % (d, d * 2 ** .5, s2))
        g = snap(s2 - .01)
        pts = [(0, 0), (20 + g, 0), (20 + g, 40), (10 + g, 40), (10 + g, 10), (10, 10), (10, 40), (0, 40)]
        c1b(S2, 'wide-notch-below', [P(L, pts)], True,
             r2 + 'single U polygon, arms 10 wide, notch %g: two-layer EXT of a polygon against itself '
             '(UP10 edge vs MET edge across the notch).' % g, uncertain=True)
        c1b(S2, 'single-wide-plate', [R(L, 0, 0, 20, length)], False,
             r2 + 'one plate alone: UP10 edges coincide with its own MET edges, nothing faces.')
        c1b(S2, 'tee-alone', [plate_tail(L)], False,
             r2 + 'T alone: checks no spurious result at the UP10/UN10 cut where the tail joins the plate.',
             uncertain=True)
        c1b(S2, 'narrow-tail-of-wide-gap-mid', [plate_tail(L), R(L, 25, 11 + gm, 45, 13 + gm)], False,
             r2 + 'wire parallel to the 2-wide tail at gap %g, 5 um from the plate: region-based WITH WIDTH '
             '-> tail is UN10 -> no S2 (S1 %g passes).' % (gm, s1), uncertain=True)

    # via arrays (9.VIA1.S2, 11.VIA2.S2)
    for rule, L, name in [('9.VIA1.S2', VIA1, 'VIA1'), ('11.VIA2.S2', VIA2, 'VIA2')]:
        base = ('deck: ARRAY_%s = SIZE (SIZE %s BY 0.8) BY 2.4 UNDEROVER; ARRAY%s = %s AND ARRAY_%s; '
                'EXT ARRAY%s < 0.8 ABUT < 90 SINGULAR REGION. Grown block span = 0.8N + s(N-1) + 1.6 '
                'must exceed 4.8 in both directions to survive UNDEROVER. '
                % (name, name, name[-1], name, name, name[-1]))

        def array(nx, ny, s, x0=0, y0=0):
            p = .8 + s
            return [R(L, x0 + i * p, y0 + j * p, x0 + i * p + .8, y0 + j * p + .8)
                    for i in range(nx) for j in range(ny)]

        def span(N, s):
            return .8 * N + s * (N - 1) + 1.6
        for label, nx, ny, s, fail, h, unc in [
                ('3x3-below', 3, 3, .79, True, False, False), ('3x3-boundary', 3, 3, .8, False, False, False),
                ('3x3-above', 3, 3, .81, False, False, False), ('3x3-child-rotated', 3, 3, .79, True, True, False),
                ('2x2-below', 2, 2, .79, False, False, False), ('3x2-below', 3, 2, .79, False, False, False),
                ('1x5-below', 1, 5, .79, False, False, False), ('3x3-s0.41', 3, 3, .41, True, False, False),
                ('3x3-s0.40-degenerate', 3, 3, .40, False, False, True), ('3x3-s0.39', 3, 3, .39, False, False, False),
                ('4x4-s0.30', 4, 4, .30, True, False, False)]:
            sx, sy = span(nx, s), span(ny, s)
            kept = min(sx, sy) > 4.8 + 1e-9
            verdict = ('kept, s < 0.8 -> error' if kept and s < .8 else 'kept, s >= 0.8 -> clean' if kept
                       else 'not kept (span <= 4.8) -> no S2 result')
            c1b(rule, label, array(nx, ny, s), fail,
                 base + '%dx%d at s=%g: grown block %.2f x %.2f, %s. (%s.S1 fires for s<0.8 regardless.)'
                 % (nx, ny, s, sx, sy, verdict, rule.split('.S2')[0]), h, uncertain=unc)
            assert fail == (kept and s < .8), label
        for label, g, fail, unc in [('outlier-0.79-from-3x3', .79, True, True), ('outlier-0.80-from-3x3', .8, False, False)]:
            shapes = array(3, 3, .8) + [R(L, 4.0 + g, 1.6, 4.8 + g, 2.4)]
            c1b(rule, label, shapes, fail,
                 base + '3x3 at s=0.8 (array) + one extra via %g from it: the restored array region reaches 0.8 '
                 'beyond the array vias, so ARRAY keeps a %s sliver of the extra via -> EXT %s.'
                 % (g, '0.01-wide' if fail else 'no', 'error at %g' % g if fail else 'clean'), uncertain=unc)

    # via enclosure by the width class of the metal
    specs = [('9.VIA1.E1', VIA1, MET1, MET2, False), ('9.VIA1.E2', VIA1, MET1, MET2, True),
             ('9.VIA1.E3', VIA1, MET2, MET1, False), ('9.VIA1.E4', VIA1, MET2, MET1, True),
             ('11.VIA2.E1', VIA2, MET2, MET3, False), ('11.VIA2.E2', VIA2, MET2, MET3, True),
             ('11.VIA2.E3', VIA2, MET3, MET2, False), ('11.VIA2.E4', VIA2, MET3, MET2, True)]
    lname = {VIA1: 'VIA1', VIA2: 'VIA2', MET1: 'MET1', MET2: 'MET2', MET3: 'MET3'}
    for rule, V, M, O, wide in specs:
        mset = '%s%s10' % (lname[M], 'UP' if wide else 'UN')
        base = ('deck: Enc_check %s %s 0.6 -> ENC %s %s < 0.6 ABUT < 90 SINGULAR OVERLAP REGION; %s = WITH WIDTH %s %s 10. '
                'Other metal %s encloses the via by 1.0 (narrow) so its own E rule stays clean. '
                % (lname[V], mset, lname[V], mset, mset, lname[M], '>=' if wide else '<', lname[O]))

        def at(x, y, extra):
            return [R(V, x, y, x + .8, y + .8), R(O, x - 1, y - 1, x + 1.8, y + 1.8)] + extra
        for label, e, fail, h in [('below', .59, True, False), ('boundary', .6, False, False),
                                  ('above', .61, False, False), ('child-rotated', .59, True, True)]:
            if wide:
                m = R(M, -e, -e, 20 - e, 20 - e)
                txt = 'via at the corner of a 20x20 plate, enclosure %g on two sides.' % e
            else:
                m = R(M, -e, -e, .8 + e, .8 + e)
                txt = 'metal = via grown by %g (%.2f wide, narrow).' % (e, .8 + 2 * e)
            c1b(rule, label, at(0, 0, [m]), fail, base + txt, h)
        for w in (9.99, 10.0, 10.01):
            fail = (w >= 10) == wide
            c1b(rule, 'width-%.2f-side-below' % w, at(0, 0, [R(M, -.59, -5, -.59 + w, 20)]), fail,
                 base + '%.2f x 25 metal, via 0.59 from its left edge: metal is %s -> %s.'
                 % (w, 'UP10' if w >= 10 else 'UN10', 'error' if fail else 'checked by the other E rule'),
                 uncertain=(w == 10.0))
        if wide:
            c1b(rule, 'center-of-wide', at(0, 0, [R(M, -10, -10, 10.8, 10.8)]), False,
                 base + 'via in the middle of a 20.8 plate.')
            c1b(rule, 'partially-outside', at(0, 0, [R(M, -.6, -19.6, 19.4, .4)]), True,
                 base + 'via crosses the plate top edge (0.4 inside): OVERLAP.')
        else:
            c1b(rule, 'line-end-below', at(0, 0, [R(M, -.6, -.59, 1.4, 20)]), True,
                 base + '2-wide line, via 0.59 from the line end, 0.6 on the sides.')
            c1b(rule, 'partially-outside', at(0, 0, [R(M, -.6, -.6, 1.4, .4)]), True,
                 base + 'via crosses the metal top edge (0.4 inside): OVERLAP.')
        # T-shape: 20x20 plate x[-20,0] + 2-wide tail x[0,20]; the WITH WIDTH cut is x=0, y in [-1,1].
        tee = P(M, [(-20, -10), (0, -10), (0, -1), (20, -1), (20, 1), (0, 1), (0, 10), (-20, 10)])
        tt = 'T: plate x[-20,0] y[-10,10] + tail x[0,20] y[-1,1]; region-based WITH WIDTH cuts at x=0. '
        c1b(rule, 'straddles-wide-narrow-cut', at(-.4, -.4, [tee]), True,
             base + tt + 'via centred on the cut: the %s edge at x=0 runs through the via (OVERLAP).' % mset,
             uncertain=True)
        if wide:
            for label, x, fail in [('plate-0.59-from-cut', -1.39, True), ('plate-0.60-from-cut', -1.4, False)]:
                c1b(rule, label, at(x, -.4, [tee]), fail,
                     base + tt + 'via inside the plate, %g from the cut; real plate edges are >0.8 away (corner).'
                     % snap(-x - .8), uncertain=True)
        else:
            for label, x, fail in [('tail-0.59-from-cut', .59, True), ('tail-0.60-from-cut', .6, False)]:
                c1b(rule, label, at(x, -.4, [tee]), fail,
                     base + tt + 'via inside the tail (0.6 to its sides), %g from the cut edge.' % x,
                     uncertain=True)

    # 13.PAD.P
    rule = '13.PAD.P'
    base = ('deck: PITCHPAD = SIZE PAD BY 19.99 OVERUNDER; A = PITCHPAD NOT PAD; PAD INTERACT A. '
            'Two pads bridge when grown by 19.99 they overlap/abut (gap <= 39.98); this is a space test, '
            'not a centre-pitch test (PDF: pitch >= 120 with 80x80 pads; Assura does not check it). ')

    def pad(x, y, s=80):
        return R(PAD, x, y, x + s, y + s)
    for label, g, fail, h, unc in [('gap-50', 50, False, False, False), ('gap-40-pitch-120', 40, False, False, False),
                                   ('gap-39.99-pitch-119.99', 39.99, False, False, True),
                                   ('gap-39.98-grown-abut', 39.98, True, False, True),
                                   ('gap-39.97', 39.97, True, False, False), ('gap-30', 30, True, False, False),
                                   ('child-rotated-gap-39.97', 39.97, True, True, False)]:
        c1b(rule, label, [pad(0, 0), pad(80 + g, 0)], fail,
             base + 'two 80x80 pads, gap %g (pitch %g).' % (g, 80 + g), h, uncertain=unc)
    c1b(rule, 'row-of-3-pitch-120', [pad(0, 0), pad(120, 0), pad(240, 0)], False, base + 'three pads at pitch 120.')
    c1b(rule, 'diagonal-corner-10', [pad(0, 0), pad(90, 90)], False,
         base + 'corner-to-corner offset 10/10: grown squares only overlap at a corner, UNDEROVER restores '
         'two squares -> no bridge (13.PAD.S fires).', uncertain=True)
    c1b(rule, 'partial-projection-gap-30', [pad(0, 0), pad(110, 70)], True,
         base + 'gap 30 with 10 um projection overlap: bridge 30 x 10 survives.')
    c1b(rule, 'single-pad-notch-30',
         [P(PAD, [(0, 0), (190, 0), (190, 80), (110, 80), (110, 40), (80, 40), (80, 80), (0, 80)])], True,
         base + 'one U-shaped PAD polygon with a 30-wide notch: OVERUNDER fills the notch -> PAD interacts.',
         uncertain=True)
    c1b(rule, 'pads-100-pitch-120-gap-20', [pad(0, 0, 100), pad(120, 0, 100)], True,
         base + '100x100 pads at pitch 120 (gap 20): fails by space although pitch = 120.')
    c1b(rule, 'pads-70-pitch-110-gap-40', [pad(0, 0, 70), pad(110, 0, 70)], False,
         base + '70x70 pads at pitch 110 (gap 40): deck passes although pitch < 120 (13.PAD.A fires).')

    # ---- Batch 4 of the unported DRC deck rules (SPEC 0023): DRAWN SKEW and the POLY2 resistor rules
    # 14.PL2PR.*. The 49 fixtures Calibre judged on 2026-11-28 (golden/drc-fixtures-20261128e), moved from
    # drc_cases_pending_c1a.py (SKEW, 0216-0221) and drc_cases_pending_c1c.py (14.PL2PR, 0000-0042) when
    # drc_ports.py ported the rules. The code is those files', with names changed for this file's rules
    # (prefixes c1a_/c1c_, no import, layer names of this file), so every case_sha256 is the one Calibre read.
    # The ACUTE and NONSIMPLE fixtures of C1a stay pending: they test input flags, not rules (SPEC 0023).
    # The rationale strings are the deck reading behind each `fail`; Calibre agreed with all.
    KEY, RES, LVSD, PHRI = 1, 51, 60, 21

    def c1a_round(v):
        return round(v+0.0, 3)+0.0

    def c1a_rect(layer, x1, y1, x2, y2):
        return [layer, [c1a_round(x1), c1a_round(y1), c1a_round(x2), c1a_round(y2)]]

    def c1a_poly(layer, points):
        return [layer, [[c1a_round(x), c1a_round(y)] for x, y in points]]

    def c1a(rule, label, shapes, fail, why, hierarchy=False, uncertain=False):
        """C1a adds a CHIPBOUNDARY (layer 0) frame 10 um around the shapes (the deck's BULK)."""
        xs = [v for layer, s in shapes for v in ([p[0] for p in s] if isinstance(s[0], list) else [s[0], s[2]])]
        ys = [v for layer, s in shapes for v in ([p[1] for p in s] if isinstance(s[0], list) else [s[1], s[3]])]
        frame = c1a_rect(0, min(xs)-10, min(ys)-10, max(xs)+10, max(ys)+10)
        emit(rule, label, shapes+[frame], fail, hierarchy)

    # SKEW (DRAWN SKEW)
    octagon = c1a_poly(MET1, [(1, 0), (3, 0), (4, 1), (4, 3), (3, 4), (1, 4), (0, 3), (0, 1)])
    c1a('SKEW', 'rectangle', [c1a_rect(MET1, 0, 0, 4, 4)], False, 'DRAWN SKEW: orthogonal edges only')
    c1a('SKEW', 'octagon-45-degree', [octagon], False, 'DRAWN SKEW: 45-degree edges are allowed')
    c1a('SKEW', 'slope-1-to-2-edge', [c1a_poly(MET1, [(0, 0), (4, 0), (4, 2), (0, 4)])], True, 'edge (4,2)-(0,4) has slope -1/2')
    c1a('SKEW', 'near-45-off-by-one-grid', [c1a_poly(MET1, [(0, 0), (4, 0), (4, 2), (2, 4.01), (0, 4.01)])], True,
         'edge (4,2)-(2,4.01) is 0.01 off 45 degrees (PDF allows 0.01 deviation in 45-degree dimensions; deck DRAWN SKEW does not)')
    c1a('SKEW', 'slope-edge-child-rotated', [c1a_poly(MET1, [(0, 0), (4, 0), (4, 2), (0, 4)])], True, 'slope -1/2 edge in a rotated child', hierarchy=True)
    c1a('SKEW', 'slope-edge-on-key-layer', [c1a_poly(KEY, [(0, 0), (4, 0), (4, 2), (0, 4)])], True,
         'DRAWN SKEW is expected to cover every input layer, including KEY (layer 1)', uncertain=True)

    # 14.PL2PR: C1c builds the resistor in integer nm on the 10 nm grid.
    def c1c(rule, label, shapes, fail, why, hierarchy=False, family=None):
        emit(rule, label, shapes, fail, hierarchy)

    def c1c_nm(v):
        """um -> integer nm; refuses values that are not on the 10 nm grid."""
        value = int(round(v * 1000))
        if value % 10:
            raise ValueError(f'off-grid value {v}')
        return value

    def c1c_um(v):
        return round(v / 1000, 3)

    def c1c_box(layer, x1, y1, x2, y2):
        """Box from nm integers."""
        if not (x1 < x2 and y1 < y2):
            raise ValueError(f'degenerate box {layer} {(x1, y1, x2, y2)}')
        for v in (x1, y1, x2, y2):
            if v % 10:
                raise ValueError(f'off-grid coordinate {v} nm')
        return [layer, [c1c_um(x1), c1c_um(y1), c1c_um(x2), c1c_um(y2)]]

    def c1c_grow(b, l, bo=None, r=None, t=None):
        """Grow box b=(x1,y1,x2,y2) by l (or per side l,bo,r,t); negative shrinks."""
        bo = l if bo is None else bo
        r = l if r is None else r
        t = l if t is None else t
        return (b[0] - l, b[1] - bo, b[2] + r, b[3] + t)

    def c1c_rect(layer, b):
        return c1c_box(layer, *b)

    def c1c_f10(v):
        """Floor to the 10 nm grid."""
        return v - (v % 10)

    def c1c_contact(x, y, m1=True):
        """0.6 um contact at lower-left (x, y) nm, with a 0.6 um MET1 enclosure pad."""
        shapes = [c1c_box(CONT, x, y, x + 600, y + 600)]
        if m1:
            shapes.append(c1c_box(MET1, x - 600, y - 600, x + 1200, y + 1200))
        return shapes

    def p2res(W=2, L=5, ncont=1, s=0.6, e2l=0.5, e2r=0.5, gap=0.0, lvsd_ext=0.5,
              res_m=(1.5, 1.5, 1.5, 1.5), hres=False, phri=(1, 1, 1, 1), ox=0, oy=0,
              lvsd=True, res=True):
        """Resistor body along x.  POLY2 y in [oy, oy+W]; LVSD cuts the body between the
        two contact columns (length L) and overhangs the poly2 sides by lvsd_ext so that
        14.PL2PR.L edge set B is non-empty.  RES encloses all poly2 (14.PL2PR.bad1)."""
        W, L, s, e2l, e2r, gap, ext = map(c1c_nm, (W, L, s, e2l, e2r, gap, lvsd_ext))
        ox, oy = c1c_nm(ox), c1c_nm(oy)
        cl = ox + e2l
        lv1 = cl + 600 + gap
        lv2 = lv1 + L
        cr = lv2 + gap
        p2 = (ox, oy, cr + 600 + e2r, oy + W)
        stack = ncont * 600 + (ncont - 1) * s
        y0 = oy + c1c_f10((W - stack) // 2)
        shapes = [c1c_rect(POLY2, p2)]
        if lvsd:
            shapes.append(c1c_box(LVSD, lv1, oy - ext, lv2, oy + W + ext))
        rb = c1c_grow(p2, *map(c1c_nm, res_m))
        if res:
            shapes.append(c1c_rect(RES, rb))
        if hres:
            shapes.append(c1c_rect(PHRI, c1c_grow(p2, *map(c1c_nm, phri))))
        for cx in (cl, cr):
            ys = [y0 + k * (600 + s) for k in range(ncont)]
            for y in ys:
                shapes.append(c1c_box(CONT, cx, y, cx + 600, y + 600))
            shapes.append(c1c_box(MET1, cx - 600, ys[0] - 600, cx + 1200, ys[-1] + 1200))
        return shapes, dict(p2=p2, res=rb, lvsd=(lv1, lv2))

    PR = '14.PL2PR.'
    base = 'p2res W=2 L=5 1 contact/head, contact abuts LVSD, PL2 enc 0.5, RES enc 1.5'
    for W, f in [(2, False), (1.99, True), (2.01, False), (1.5, True)]:
        c1c(PR + 'W', f'width-{W}', p2res(W=W)[0], f,
             f'WITH WIDTH PPRES < 2 (PPRES = POLY2 AND LVSD AND RES); body width {W}. {base}')
    c1c(PR + 'W', 'width-1.99-child-rotated', p2res(W=1.99)[0], True,
         'same as width-1.99 inside rotated/mirrored leaf/middle hierarchy', hierarchy=True)
    for L, f in [(4, False), (3.99, True), (4.01, False), (2, True)]:
        c1c(PR + 'L', f'length-{L}', p2res(L=L)[0], f,
             f'INT F < 4.0 between the PPRES edges coincident with LVSD (body cut ends); LVSD length {L}. '
             'LVSD overhangs POLY2 sides by 0.5 so edge set B (PPRES edges not coincident-inside LVSD) is non-empty.')
    c1c(PR + 'L', 'length-3-lvsd-flush-width', p2res(L=3, lvsd_ext=0)[0], False,
         'HYPOTHESIS PROBE: LVSD exactly as wide as POLY2 -> every PPRES edge is COIN INSIDE LVSD, '
         'B empty, E (WITH EDGE D B) empty, so the deck body cannot flag even L=3. Expect 0 if read correctly.')
    for s, f in [(0.6, False), (0.59, True), (0.61, False), (0.3, True)]:
        c1c(PR + 'S1', f'cont-space-{s}', p2res(W=3, ncont=2, s=s)[0], f,
             f'EXT (POLY2_ON_CONT AND RES-with-LVSD) < 0.6; two contacts per head (W=3) spaced {s}.')
    for g, f in [(0, False), (0.01, True), (-0.01, True), (0.5, True)]:
        c1c(PR + 'S2', f'cont-to-lvsd-{g}', p2res(gap=g)[0], f,
             f'contact must abut LVSD: errors are CONT AND LVSD (overlap) and CONT without an edge '
             f'COIN with LVSD; gap {g} (negative = overlap).')
    for d, f in [(1.0, False), (0.99, True), (1.01, False), (0.5, True)]:
        c1c(PR + 'E1', f'phri-enc-{d}', p2res(hres=True, phri=(d, d, d, d))[0], f,
             f'ENC (POLY2 AND RES AND PHRI) PHRI < 1.0; p2hres with PHRI enclosing all POLY2 by {d} '
             '(14.PL2PR.bad1 line 2 requires HR poly2 inside PHRI).')
    for e, f in [(0.5, False), (0.49, True), (0.51, False), (0.2, True)]:
        c1c(PR + 'E2', f'cont-enc-{e}', p2res(e2l=e, e2r=e)[0], f,
             f'ENC CONT POLY2_RES < 0.5 for resistors with PRES_DEF; head end enclosure {e} '
             '(side enclosure 0.7).')
    c1c(PR + 'bad1', 'res-covers-poly2', p2res()[0], False, 'RES encloses all POLY2 by 1.5.')
    c1c(PR + 'bad1', 'res-edge-coincident', p2res(res_m=(0, 1.5, 0, 1.5))[0], False,
         'RES left/right edges coincide with POLY2 head ends: (POLY2 INTERACT A) NOT RES empty.')
    c1c(PR + 'bad1', 'poly2-0.01-outside-res', p2res(res_m=(-0.01, 1.5, 1.5, 1.5))[0], True,
         'RES left edge 0.01 inside POLY2 end -> 0.01 sliver of resistor POLY2 outside RES.')
    s, g = p2res()
    p2 = g['p2']
    s = s + [c1c_box(POLY2, p2[2], p2[1], p2[2] + 6000, p2[1] + 1600)]
    s += c1c_contact(p2[2] + 4700, p2[1] + 500)
    c1c(PR + 'bad1', 'poly2-interconnect-leaves-res', s, True,
         'POLY2 wire continues out of RES from the right head (same polygon) -> part NOT RES.')
    c1c(PR + 'bad1', 'hres-phri-misses-head', p2res(hres=True, phri=(-0.01, 1, 1, 1))[0], True,
         'second line: (POLY2 INTERACT (A AND PHRI)) NOT PHRI; PHRI left edge 0.01 inside POLY2. '
         'Also probes whether 14.PL2PR.E1 measures the coincident AA/PHRI cut edge.')
    c1c(PR + 'bad1', 'no-lvsd-not-a-resistor', p2res(lvsd=False, res_m=(-0.3, 1.5, 1.5, 1.5))[0], False,
         'RECOGNITION PROBE: no LVSD -> PPRES/POLY2_RES empty -> A empty even though POLY2 leaves RES.')

    def res_with(layer, y1, y2, lvsd=True, x1=2.0, x2=4.0):
        s, g = p2res(lvsd=lvsd)
        return s + [c1c_box(layer, c1c_nm(x1), c1c_nm(y1), c1c_nm(x2), c1c_nm(y2))]
    # RES bottom edge at y=-1.5 (POLY2 y 0..2, LVSD -0.5..2.5)
    for rule, layer, name in [('bad2', POLY1, 'POLY1'), ('bad3', ACT, 'ACT')]:
        c1c(PR + rule, f'{name.lower()}-inside-res', res_with(layer, -1.4, -0.9), True,
             f'{name} AND (RES INTERACT PRES_DEF): {name} box inside the resistor RES margin.')
        c1c(PR + rule, f'{name.lower()}-abuts-res', res_with(layer, -2.5, -1.5), False,
             f'{name} touches RES bottom edge from outside: AND is empty.')
        c1c(PR + rule, f'{name.lower()}-0.01-into-res', res_with(layer, -2.49, -1.49), True,
             f'{name} overlaps RES by 0.01.')
        if rule == 'bad2':
            c1c(PR + rule, 'poly1-in-res-without-lvsd', res_with(layer, -1.4, -0.9, lvsd=False), False,
                 'RECOGNITION PROBE: RES has no LVSD inside -> no PRES_DEF -> not a resistor RES.')
    c1c(PR + 'bad4', 'nsd-abuts-res', res_with(NSD, -2.5, -1.5), False,
         '(PSD OR NSD) AND RES: NSD touches RES from outside.')
    c1c(PR + 'bad4', 'nsd-0.01-into-res', res_with(NSD, -2.49, -1.49), True, 'NSD overlaps RES by 0.01.')
    c1c(PR + 'bad4', 'psd-0.01-into-res', res_with(PSD, -2.49, -1.49), True, 'PSD overlaps RES by 0.01.')
    s, g = p2res()
    c1c(PR + 'bad4', 'nsd-covers-resistor', s + [c1c_rect(NSD, g['res'])], True,
         'NSD over the whole RES (device table lists NSD=1 for Poly2 Res; deck body flags any implant in RES).')

    # ---- C10 (2026-11-28): Calibre answers to what the batch 1 and batch 4 ports and the antenna port left
    # open (golden/drc-fixtures-20261128g, golden/ant-fixtures-20261128b). The code is the C10 generator's
    # (scripts/asic/drc_cases_pending_c10.py holds all 132 definitions) for the fixtures of the rules ported
    # here, with what this file may not use rewritten (lambda -> def, math.floor/ceil -> int), so every
    # case_sha256 is the one Calibre read. Two `fail` values are set to Calibre's verdict (marked below; the
    # golden keeps the hash of the definition Calibre ran as run_case_sha256). C10 adds a CHIPBOUNDARY frame
    # 10 um around each DRC fixture; ANT fixtures have none.
    def c10():
        CB, NW, PW, ACT, P1, P2, NSD, PSD, FVTN = 0, 2, 3, 11, 12, 13, 14, 15, 16
        NHRI, PHRI = 20, 21
        CONT, M1, V1, M2, V2, M3, PAD = 31, 32, 33, 34, 35, 36, 37
        MET1TXT, RES, DIODE, NODRC, LVSD = 42, 51, 57, 58, 60

        def floor(x):
            whole = int(x)
            return whole - 1 if whole > x else whole

        def r(v):
            return round(v + 0.0, 4) + 0.0

        def R(layer, x1, y1, x2, y2):
            return [layer, [r(x1), r(y1), r(x2), r(y2)]]

        def P(layer, points):
            return [layer, [[r(x), r(y)] for x, y in points]]

        def shift(shapes, dx, dy):
            out = []
            for layer, s in shapes:
                if isinstance(s[0], list):
                    out.append(P(layer, [(x + dx, y + dy) for x, y in s]))
                else:
                    out.append(R(layer, s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy))
            return out

        def points(s):
            """Corner points of a shape (a path: its points grown by the width, a safe bound)."""
            if isinstance(s, dict):
                w = s['width']
                return [(x + dx, y + dy) for x, y in s['path'] for dx in (-w, w) for dy in (-w, w)]
            if isinstance(s[0], list):
                return [tuple(p) for p in s]
            return [(s[0], s[1]), (s[2], s[3])]

        def bbox(shapes):
            pts = [p for layer, s in shapes for p in points(s)]
            return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)

        def frame(shapes, margin=10.0):
            x1, y1, x2, y2 = bbox(shapes)

            def lo(v):
                return floor(round((v - margin) * 100, 6)) / 100

            def hi(v):
                return -floor(-round((v + margin) * 100, 6)) / 100
            return R(CB, lo(x1), lo(y1), hi(x2), hi(y2))

        def snap(v):
            return floor(v * 100 + 1e-6) / 100

        def p2res(W=2.0, L=5.0, e2l=.5, e2r=.5, gap=0.0, lvsd_ext=.5, res_m=(1.5, 1.5, 1.5, 1.5), lvsd_y=None):
            """POLY2 resistor along x, y in [0, W]; LVSD x[lv1, lv2] (between the contact columns, length L)
            overhanging the POLY2 sides by lvsd_ext (or y range lvsd_y); RES grows POLY2 by res_m (l, b, r, t);
            one 0.6 contact + MET1 pad per head."""
            cl = e2l
            lv1 = cl + .6 + gap
            lv2 = lv1 + L
            cr = lv2 + gap
            x2 = cr + .6 + e2r
            y0 = snap((W - .6) / 2)
            ly1, ly2 = lvsd_y if lvsd_y else (-lvsd_ext, W + lvsd_ext)
            shapes = [R(P2, 0, 0, x2, W), R(LVSD, lv1, ly1, lv2, ly2),
                      R(RES, -res_m[0], -res_m[1], x2 + res_m[2], W + res_m[3])]
            for cx in (cl, cr):
                shapes += [R(CONT, cx, y0, cx + .6, y0 + .6), R(M1, cx - .6, y0 - .6, cx + 1.2, y0 + 1.2)]
            return shapes, dict(lv1=lv1, lv2=lv2, x2=x2, y0=y0)

        # ---------------------------------------------------------------- antenna helpers (drc_cases.py ANT block)
        L_GATE = .5

        def amos(wg, dx=0.0):
            """NMOS-like gate: ACT x[-1.5,2.0] y[0,wg]; NSD; POLY1 x[0,0.5] + head; head CONT. Ag = 0.5*wg."""
            s = [R(ACT, -1.5, 0, L_GATE + 1.5, wg), R(NSD, -2, -.5, L_GATE + 2, wg + .5),
                 R(P1, 0, -.6, L_GATE, wg + 2.0), R(P1, -.3, wg + 1.6, L_GATE + .3, wg + 2.7),
                 R(CONT, -.05, wg + 1.85, .55, wg + 2.45)]
            return shift(s, dx, 0) if dx else s

        def comb(layer, x0, y0, bus_h, fingers, l):
            """2-wide bus x[x0,x0+2] + `fingers` 2-wide fingers of length l at pitch 4; P = 2(2+bus_h) + 2*fingers*l."""
            pts = [(x0, y0), (x0 + 2, y0)]
            for i in range(fingers):
                yb, yt = y0 + 2 + 4 * i, y0 + 4 + 4 * i
                pts += [(x0 + 2, yb), (x0 + 2 + l, yb), (x0 + 2 + l, yt), (x0 + 2, yt)]
            pts += [(x0 + 2, y0 + bus_h), (x0, y0 + bus_h)]
            assert 4 * fingers + 2 <= bus_h
            return P(layer, pts)

        def via_row(layer, x0, y, n, pitch=1.6, size=.8):
            return [R(layer, x0 + i * pitch, y, x0 + i * pitch + size, y + size) for i in range(n)]

        def via_grid(layer, x0, y0, nx, ny, pitch=1.6, size=.8):
            return [R(layer, x0 + i * pitch, y0 + j * pitch, x0 + i * pitch + size, y0 + j * pitch + size)
                    for j in range(ny) for i in range(nx)]

        def c10_emit(rule, label, shapes, fail, why, source, deck='DRC', frame_it=True, dbu=.001, raises=False,
                     uncertain=False, expect=None):
            """C10 emit(): `why`, `source`, `uncertain`, `expect` are the bundle manifest's, not part of the case."""
            if deck == 'DRC' and frame_it:
                shapes = shapes + [frame(shapes)]
            emit(rule, label, shapes, fail, False, dbu, raises)

        # ---------------- batch 1 (WITH WIDTH / S2 / via / PAD), drc-port-plan.md 6절 B1-*, batch1 review
        L10 = P(M1, [(0, 0), (40, 0), (40, 10), (10, 10), (10, 40), (0, 40)])
        for g, fail in [(1.0, False), (.99, True)]:
            c10_emit('8.MET1.S2', f'b1-1a-L10-inner-corner-line-gap-{g:.2f}', [L10, R(M1, 10 + g, 10 + g, 12 + g, 40)], fail,
                 'MET1UP10 = WITH WIDTH MET1 >= 10; L of arm width exactly 10 is wide at its inner corner too; '
                 f'2-wide line {g} from both inner edges (corner {g * 2 ** .5:.3f}); EXT MET1UP10 MET1 < 1.0',
                 'B1-1a (drc-port-plan.md 6절)')
        tee = P(M1, [(-20, -10), (0, -10), (0, -1), (20, -1), (20, 1), (0, 1), (0, 10), (-20, 10)])

        def tee_via(x):
            return [R(V1, x, -.4, x + .8, .4), R(M2, x - 1, -1.4, x + 1.8, 1.4)]
        c10_emit('9.VIA1.E1', 'b1-1c-via-in-tail-0.3-from-cut', [tee] + tee_via(.3), True,
             'T: 20x20 plate (UP10) + 2-wide tail (UN10); VIA1 x 0.3..1.1 in the tail, 0.3 from the wide/narrow cut. '
             'ENC VIA1 MET1UN10 < 0.6 OVERLAP: the cut is an edge of MET1UN10 -> 0.3 < 0.6',
             'B1-1c (drc-port-plan.md 6절)')
        ring = [R(M1, 0, 0, 28, 10), R(M1, 0, 18, 28, 28), R(M1, 0, 10, 10, 18), R(M1, 18, 10, 28, 18)]
        c10_emit('8.MET1.S2', 'b1-1d-hole-in-wide-ring-line-0.9', ring + [R(M1, 10.9, 11, 12.9, 17)], True,
             '28x28 plate with an 8x8 hole (walls 10, UP10) drawn as 4 boxes; 2-wide line inside the hole 0.9 from '
             'the hole edge: the hole outline is an UP10 edge -> EXT < 1.0', 'B1-1d (drc-port-plan.md 6절)')
        c10_emit('8.MET1.S2', 'b1-2-thin-line-between-plate-and-line', [R(M1, 0, 0, 20, 20), R(M1, 20.3, 5, 20.6, 15),
                                                                   R(M1, 20.9, 5, 22.9, 15)], True,
             'plate | 0.3 | A 0.3 wide | 0.3 | B, same y span: plate-A 0.3 fires either way. KLayout measures S2 '
             'unshielded (plate-B 0.9 through A); compare the marker set in the .db, not only the count',
             'B1-2 (drc-port-plan.md 6절)', uncertain=True)
        def octa(x):
            return P(PAD, [(x + 20, 0), (x + 60, 0), (x + 80, 20), (x + 80, 60), (x + 60, 80), (x + 20, 80),
                           (x, 60), (x, 20)])
        c10_emit('13.PAD.P', 'b1-3-octagon-pad-alone', [octa(0)], False,
             'PITCHPAD = SIZE PAD BY 19.99 OVERUNDER; one 80 um octagon (45-degree corners): over-then-under should '
             'give the octagon back, so PITCHPAD NOT PAD is empty (KLayout 0). A sliver at the 135-degree corners would '
             'fire', 'B1-3 / B1-10 G (review probe.py G-octagon-pad-alone)', uncertain=True)
        for gap, fail in [(39.97, True), (40.0, False)]:
            c10_emit('13.PAD.P', f'b1-3-octagon-pads-gap-{gap:.2f}', [octa(0), octa(80 + gap)], fail,
                 f'two octagon PADs, flat sides {gap} apart: 2 x 19.99 = 39.98 {"bridges" if fail else "does not bridge"} '
                 'the gap', 'B1-3 / B1-10 G (probe.py G-octagon-pads-gap*)')
        for s, fail in [(.40, False), (.41, True)]:
            arr = via_grid(V1, 0, 0, 3, 4, pitch=.8 + s)
            c10_emit('9.VIA1.S2', f'b1-4a-3x4-array-space-{s:.2f}', arr, fail,
                 f'3x4 VIA1 array, space {s}: SIZE BY 0.8 -> short side {3 * .8 + 2 * s + 1.6:.2f}; UNDEROVER 2.4 '
                 f'{"removes it (exactly 4.8)" if not fail else "keeps it"} -> ARRAY1 '
                 f'{"empty" if not fail else "= all vias, space < 0.8"}', 'B1-4a (drc-port-plan.md 6절)',
                 uncertain=not fail)
        c10_emit('9.VIA1.S2', 'b1-4b-two-3x3-arrays-gap-0.79', via_grid(V1, 0, 0, 3, 3) + via_grid(V1, 4.79, 0, 3, 3), True,
             'two 3x3 VIA1 arrays (space 0.8 inside) 0.79 apart: both are arrays, OneSpace ARRAY1 < 0.8 between them',
             'B1-4b (drc-port-plan.md 6절)')
        c10_emit('8.MET1.S1', 'b1-5-dbu-0.01', [R(M1, 0, 0, 2, 40), R(M1, 2.79, 0, 4.79, 40)], True,
             'two narrow MET1 lines 0.79 apart (S1 below) written with dbu 0.01 (grid = 1 dbu). KLayout refuses '
             '(WITH WIDTH needs 2 dbu per grid step). Plan hypothesis: Calibre refuses too (PRECISION 1000); if it '
             'reads the GDS, S1 fires', 'B1-5 (drc-port-plan.md 6절)', dbu=.01, raises=True, uncertain=True,
             expect='refused')
        neck = P(M1, [(0, 0), (20, 0), (20, 15), (35, 15), (35, 35), (15, 35), (15, 20), (0, 20)])
        c10_emit('8.MET1.S2', 'b1-6a-diagonal-neck-alone', [neck], False,
             'two 20 um plates overlapping 5x5 at a diagonal neck (concave vertices 7.07 apart). Square opening: all '
             'UP10, no gap -> 0', 'B1-6 (a) (review F2-neck-alone)')
        neck_via = [neck, R(V1, 17.1, 17.1, 17.9, 17.9), R(M2, 16, 16, 19, 19)]
        for rule in ('9.VIA1.E1', '9.VIA1.E2'):
            c10_emit(rule, 'b1-6b-diagonal-neck-via', neck_via, False,
                 'VIA1 at the neck. Square-opening reading (KLayout): the neck is UP10, the via is 1.6+ inside -> E1/E2 0. '
                 'If Calibre WITH WIDTH is Euclidean (7.07 < 10) the neck is UN10 and the via sits on the UN10/UP10 '
                 'boundary -> OVERLAP fires (KLayout would miss it)', 'B1-6 (b) (review F2-neck-via-at-neck)',
                 uncertain=True)
        c10_emit('8.MET1.S2', 'b1-6c-diagonal-neck-neighbor-0.9', [neck, R(M1, 20.9, 12.1, 22.9, 14.1)], True,
             '2x2 MET1 in the concave notch at (20,15), 0.9 from both notch edges: S2 fires if the plate edges there '
             'are UP10', 'B1-6 (c) (drc-port-plan.md 6절)')
        c10_emit('8.MET1.S2', 'b1-7-45rect-alone', [P(M1, [(0, 0), (30, 30), (20, 40), (-10, 10)])], False,
             '45-degree rectangle, width 14.14: no gap -> 0', 'B1-7 C1 (probe.py C1-45rect-alone)')
        para = P(M1, [(0, 0), (20, 0), (60, 40), (40, 40)])
        c10_emit('8.MET1.S2', 'b1-7-45parallelogram-alone', [para], False,
             '45-degree parallelogram (perpendicular width 14.1, 45-degree acute ends; FLAG ACUTE warns): which part of '
             'the acute ends is UN10 does not create a gap -> 0', 'B1-7 C2 (probe.py C2-45parallelogram-alone)',
             uncertain=True)
        for h, fail in [(1.27, True), (1.42, False), (1.56, False)]:
            c10_emit('8.MET1.S2', f'b1-7-45parallelogram-neighbor-h{h:.2f}',
                 [para, P(M1, [(20 + h, 0), (22.83 + h, 0), (62.83 + h, 40), (60 + h, 40)])], fail,
                 f'2-wide 45-degree line {h} to the right (perpendicular {h / 2 ** .5:.3f}) of the wide parallelogram: '
                 f'S2 limit 1.0', 'B1-7 C3 (probe.py C3-45parallelogram-neighbor)')
        tail_hole = [R(M1, 0, 0, 20, 20), R(M1, 20, 5, 40, 9), R(M1, 20, 10, 40, 14), R(M1, 20, 9, 20.1, 10),
                     R(M1, 20.9, 9, 40, 10)]
        c10_emit('8.MET1.S2', 'b1-8-hole-in-tail-0.9-from-cut', tail_hole, False,
             '20x20 plate + 9-wide tail (UN10) with a 0.8x1 hole 0.1 from the wide/narrow cut. KLayout pairs the cut '
             '(an UP10 edge inside MET1) with the hole edge 0.9 away -> 1. Calibre two-layer EXT is expected not to '
             'measure an edge lying inside the other layer without INSIDE ALSO -> 0', 'B1-8 (review D)',
             uncertain=True)
        for name, x, e1, e2 in [('tail', 0.0, True, False), ('plate', -.8, False, True), ('tail-0.6', .6, False, False)]:
            for rule, fail in [('9.VIA1.E1', e1), ('9.VIA1.E2', e2)]:
                c10_emit(rule, f'b1-9-via-{name}-{"touching-cut" if name != "tail-0.6" else "from-cut"}',
                     [tee] + tee_via(x), fail,
                     f'T plate/tail; VIA1 x {x}..{x + .8:.1f}: '
                     + {'tail': 'in the tail, left edge on the cut -> E1 (UN10) 0 enclosure, E2 none',
                        'plate': 'in the plate, right edge on the cut -> E2 (UP10) 0 enclosure, E1 none',
                        'tail-0.6': 'in the tail 0.6 from the cut -> neither'}[name]
                     + '. Note C3 batch: Calibre ENC did not measure a coincident edge in 2.ACT.E1 (0134), so the '
                     'touching cases may come back 0', 'B1-9 (review F)', uncertain=name != 'tail-0.6')
        c10_emit('8.MET1.S2', 'b1-10-wide-narrow-corner-touch', [R(M1, 0, 0, 20, 20), R(M1, 20, 20, 22, 60)], True,
             'plate and narrow line touch at one vertex: SINGULAR -> S2', 'B1-10 J (probe2.py J-S2-corner-touch)')
        c10_emit('8.MET1.S2', 'b1-10-wide-wide-corner-touch', [R(M1, 0, 0, 20, 20), R(M1, 20, 20, 40, 40)], True,
             'two plates touch at one vertex: SINGULAR -> S2', 'B1-10 J (probe2.py J-S2-corner-touch-wide-wide)')
        c10_emit('13.PAD.P', 'b1-10-pads-corner-touch', [R(PAD, 0, 0, 80, 80), R(PAD, 80, 80, 160, 160)], False,
             'two 80x80 PADs touching at one vertex: over 19.99 then under 19.99 gives no fill next to the touch '
             '(the concave notches are not filled by square sizing) -> 0', 'B1-10 J (probe2.py J-PAD-corner-touch)',
             uncertain=True)

        # ---------------- batch 4 (POLY2 resistor, global flags), drc-port-batch4-report.md 7절
        s, g = p2res(L=3.0, lvsd_y=(-.5, 1.0))
        c10_emit('14.PL2PR.L', 'b4-1-lvsd-covers-one-long-side-length-3', s, True,
             'LVSD covers the body length 3 only from y -0.5 to 1.0 (half the 2-wide POLY2). PPRES bottom edge is a '
             'POLY2 edge (B not empty) -> E = PPRES, F = LVSD-coincident edges, INT F < 4 between the two cut ends '
             '3 -> fires (C1c 0009 with a flush-width LVSD was clean). 14.PL2PR.W also fires (PPRES 1 wide)',
             'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
        bent = [P(P2, [(0, 0), (6, 0), (6, 6), (4, 6), (4, 2), (0, 2)]), R(LVSD, 3.5, -.5, 6.5, 2.5),
                R(RES, -1.5, -1.5, 7.5, 7.5), R(CONT, .5, .7, 1.1, 1.3), R(M1, -.1, .1, 1.7, 1.9),
                R(CONT, 4.7, 4.9, 5.3, 5.5), R(M1, 4.1, 4.3, 5.9, 6.1)]
        # Calibre 0 (C10 0072; the hypothesis was a violation): INT pairs only facing edges.
        c10_emit('14.PL2PR.L', 'b4-1-L-bent-body-cut-ends-perpendicular', bent, False,
             'L-shaped POLY2 (arms 2 wide); LVSD box x 3.5..6.5 y -0.5..2.5 cuts the body at x=3.5 (horizontal arm) '
             'and y=2.5 (vertical arm). The two cut edges F are perpendicular, nearest points 0.71 apart: fires if '
             'INT pairs non-parallel edges (Euclidean); a parallel-only reading gives 0',
             'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
        s, g = p2res(lvsd_y=(1.3, 2.5))
        c10_emit('14.PL2PR.S2', 'b4-1-contacts-touch-lvsd-at-a-vertex', s, True,
             'LVSD y 1.3..2.5 over the body; each head contact (y 0.7..1.3) touches the LVSD only at one corner. '
             'Spaced contacts fire S2 (C1c 0015: 2), abutting ones do not (0014: 0). Hypothesis: a vertex is no '
             'COINCIDENT edge -> fires like a spaced contact (14.PL2PR.W also fires)',
             'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
        hres_m = (1.5, .3, 1.5, .3)
        for label, rule, extra, nhri, fail, e in [
                ('cont-enc-0.49-nhri', '14.PL2PR.E2', [], True, True, .49),
                ('cont-enc-0.49-no-nhri', '14.PL2PR.E2', [], False, False, .49),
                ('poly1-in-res-nhri', '14.PL2PR.bad2', [R(P1, -1.4, .5, -.9, 1.5)], True, True, .5),
                ('act-in-res-nhri', '14.PL2PR.bad3', [R(ACT, -1.4, .5, -.9, 1.5)], True, True, .5)]:
            s, g = p2res(e2l=e, e2r=e, res_m=hres_m)
            if nhri:
                s = s + [R(NHRI, g['lv1'], -.2, g['lv2'], 2.2)]
            c10_emit(rule, f'b4-6-lvsd-leaves-res-{label}', s + extra, fail,
                 'LVSD overhangs POLY2 by 0.5 but RES only by 0.3, so RES_DEF = LVSD INSIDE RES is empty; '
                 + ('NHRI inside RES makes HRES_DEF = (LVSD AND NHRI) INSIDE RES -> PHRES_DEF path applies -> fires'
                    if nhri else 'no NHRI -> neither PRES_DEF nor PHRES_DEF -> rule does not apply -> clean'),
                 'B4-6 (drc-port-batch4-report.md 7절)', uncertain=nhri)

        # ---------------- batch 4 review (drc-port-batch4-review.md I-2, I-3)
        for half, rule, fail, cut in [(1.42, '14.PL2PR.W', False, 2.83), (1.41, '14.PL2PR.W', True, 2.83),
                                      (1.42, '14.PL2PR.L', True, 2.82)]:
            body = P(P2, [(0, 0), (half, -half), (half + 8, -half + 8), (8, 8)])
            e = .35
            lv = P(LVSD, [(2.5 - e, 2.5 + e), (2.5 + half + e, 2.5 - half - e), (2.5 + half + e + cut, 2.5 - half - e + cut),
                          (2.5 - e + cut, 2.5 + e + cut)])
            c10_emit(rule, f'r4-i2-45-degree-resistor-width-{half * 2 ** .5:.3f}-length-{cut * 2 ** .5:.3f}',
                 [body, lv, R(RES, -2, -3, 12, 11)], fail,
                 f'POLY2 resistor drawn at 45 degrees (width {half * 2 ** .5:.3f}), LVSD band across it with cut edges '
                 f'{cut * 2 ** .5:.3f} apart (overhang 0.49): WITH WIDTH PPRES < 2 / INT F < 4 on 45-degree edges',
                 'drc-port-batch4-review.md I-2(b) (45-degree resistor)', uncertain=True)
        s, g = p2res(e2l=.4, e2r=.4)
        s = [sh if sh[0] != LVSD else R(LVSD, -1.5, -1.5, g['x2'] + 1.5, 3.5) for sh in s]
        c10_emit('14.PL2PR.E2', 'r4-i2-lvsd-equals-res-cont-enc-0.4', s, True,
             'LVSD drawn exactly on RES (coincident edges): RES_DEF = LVSD INSIDE RES holds if INSIDE accepts '
             'coincident edges -> E2 applies -> contact enclosure 0.4 fires (KLayout E2 2, review P04)',
             'drc-port-batch4-review.md I-2 (probe.py P04)', uncertain=True)

        # ======================================================================== ANT deck
        ANT02 = ('ANT_02_1: CONNECT MET1 ALL_SD BY CONT; ACTIVE_DIODE1 = NET AREA ALL_SD >= 0.202; METAL1_WO_DIODE; '
                 '0.525*P(M1)/Ag > 400. ')
        common = amos(2.0) + [R(M1, -.5, 3.5, 1000, 5.5)]       # Ag 1.0, M1 P 2005 -> 1052.6
        dio = [R(ACT, 20, 20, 24, 24), R(NSD, 19.9, 19.9, 24.1, 24.1), R(CONT, 21.7, 21.7, 22.3, 22.3)]
        c10_emit('ANT_02_1', 't1-diode-contact-edge-touches-m1', common + dio + [R(M1, 21, 5, 23, 21.7)], True,
             ANT02 + 'gate 0.5x2 + M1 P 2005 (ratio 1052.6); 16 um2 diode whose CONT only abuts the M1 stub (edge, '
             'length 0.6). If CONNECT needs overlap the diode is not on the net -> fires (KLayout: input error)',
             'T1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
        c10_emit('ANT_02_1', 't1c-diode-contact-overlaps-m1', common + dio + [R(M1, 21, 5, 23, 23)], False,
             ANT02 + 'control: M1 stub covers the diode CONT -> WITH diode -> clean', 'T1c', deck='ANT')
        c10_emit('ANT_02_1', 't2-diode-contact-vertex-touches-m1', common + dio + [R(M1, 20, 5, 21.7, 21.7)], True,
             ANT02 + 'diode CONT touches the M1 stub only at its corner (21.7,21.7) -> not connected -> fires',
             'T2', deck='ANT', uncertain=True)
        big = [R(ACT, 100, 0, 600, 200), R(NSD, 99.5, -.5, 600.5, 200.5), R(P1, 300, -1, 301, 210),
               R(CONT, 300.2, 205, 300.8, 205.6)]
        c10_emit('ANT_02_1', 't3-big-gate-contact-edge-touches-m1', common + big + [R(M1, 300, 5, 302, 205)], True,
             ANT02 + 'second gate 1x200 (Ag 200) whose poly CONT only abuts the M1 stub: not on the net -> ratio '
             'stays 1052.6+ -> fires; if joined the ratio drops to ~5 (KLayout: input error)', 'T3', deck='ANT',
             uncertain=True)
        c10_emit('ANT_02_1', 't3c-big-gate-contact-overlaps-m1', common + big + [R(M1, 300, 5, 302, 205.4)], False,
             ANT02 + 'control: M1 stub overlaps the CONT -> Ag 201 -> ratio ~5.3 -> clean', 'T3c', deck='ANT')
        wg = .64
        t4 = amos(wg) + [R(M1, -.5, wg + 1.5, 20, wg + 3.5)] + via_row(V1, 1.5, wg + 2.1, 9)
        ANT05 = ('ANT_05_1: CONNECT VIA1 MET1; VIA1_WO_DIODE; !AREA(diode)*AREA(VIA1)/Ag > 20. Ag 0.32; ')
        # Calibre 11 (C10 0114; the hypothesis was clean): CONNECT VIA1 MET1 joins VIA1 that only abuts the MET1.
        c10_emit('ANT_05_1', 't4-two-via1-abut-m1-edge', t4 + via_row(V1, 16.7, wg + .7, 2), True,
             ANT05 + '9 VIA1 on the M1 (5.76 um2, ratio 18) + 2 VIA1 only abutting the M1 bottom edge. Counted only if '
             'abutting connects (then 22 -> fires)', 'T4', deck='ANT', uncertain=True)
        c10_emit('ANT_05_1', 't4c-eleven-via1-on-m1', t4 + via_row(V1, 16.7, wg + 2.1, 2), True,
             ANT05 + 'control: the 2 extra VIA1 on the M1 -> 7.04 um2, ratio 22 -> fires', 'T4c', deck='ANT')
        same = common + dio + [R(M1, 19, 5, 20, 21.9), R(M1, 19, 21.0, 21.7, 21.9), R(M1, 21.7, 21.9, 22.5, 22.5)]
        c10_emit('ANT_02_1', 's1-m1-pieces-vertex-touch-at-contact', same, True,
             ANT02 + 'M1 A (x 21.7..22.5, y 21.9..22.5) overlaps the diode CONT; the gate-net M1 B only abuts the '
             'CONT (left edge) and touches A at one vertex (21.7,21.9). KLayout joins A and B (no input error) -> 0. '
             'Fires if Calibre keeps vertex-touching MET1 polygons apart', 'antenna-check-review.md 재검토 1 '
             '(same-layer vertex touch)', deck='ANT', uncertain=True)

        # P: diode area decided before (ANT_02_x, 05_x) or after (ANT_03_x, 06_0x) the M1-POLY CONNECT.
        def two_diodes(wg, extra_m1_right=6.0):
            """Gate net = M1 island A (x -0.5..6) with a 0.12 um2 diode; island B (y 10..12.5) with another 0.12
            diode; A and B joined only by a POLY1 jumper (CONT-POLY-CONT)."""
            y = wg + 1.5
            s = amos(wg) + [R(M1, -.5, y, extra_m1_right, y + 2.0)]
            s += [R(ACT, 1.4, y + .5, 1.6, y + 1.1), R(NSD, 1.3, y + .4, 1.7, y + 1.2), R(CONT, 1.2, y + .7, 1.8, y + 1.3)]
            s += [R(P1, 2.9, y + .6, 3.7, y + 8.4), R(CONT, 3.0, y + .7, 3.6, y + 1.3), R(CONT, 3.0, y + 7.7, 3.6, y + 8.3)]
            s += [R(M1, 2.5, y + 7.0, 8.0, y + 9.0), R(ACT, 6.4, y + 7.7, 6.6, y + 8.3), R(NSD, 6.3, y + 7.6, 6.7, y + 8.4),
                  R(CONT, 6.2, y + 7.7, 6.8, y + 8.3)]
            return s
        PEX = ('two 0.12 um2 diodes on M1 islands joined only by a POLY1 jumper: ANT_02_x/05_x decide the diode '
               'before CONNECT MET1 POLY (0.12 each < 0.202 -> no diode), ANT_03_x/06_0x after (0.24 -> diode). ')
        wg = 2.1                                  # Ag 1.05
        y = wg + 1.5
        for tag, ratio in [('a', 1000), ('b', 3000)]:
            L2 = ratio * 1.05 / .525 / 2 - 2      # M2 2 wide, P = 2(L+2)
            s = two_diodes(wg) + [R(V1, 4.9, y + .6, 5.7, y + 1.4), R(M2, 4.3, y, 4.3 + L2, y + 2.0)]
            lim = 400 * .24 + 2200
            c10_emit('ANT_02_2', f'p1{tag}-poly-jumper-diodes-m2-ratio-{ratio}', s, True,
                 PEX + f'Ag 1.05, M2 P {2 * (L2 + 2):.0f} -> ratio {ratio}; ANT_02_2: no diode -> > 400 fires',
                 'P1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
            c10_emit('ANT_03_2', f'p1{tag}-poly-jumper-diodes-m2-ratio-{ratio}', s, ratio > lim,
                 PEX + f'ANT_03_2: diode 0.24 -> limit 400*0.24+2200 = {lim:.0f}; ratio {ratio} -> '
                 + ('fires (only if the jumper joins the diodes before the diode test)' if ratio > lim else 'clean'),
                 'P1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=ratio > lim)
        wg = .64                                  # Ag 0.32
        y = wg + 1.5
        for tag, n in [('a', 15), ('b', 50)]:
            area = n * .64
            s = two_diodes(wg, extra_m1_right=18.0)
            s += [R(M1, 9.0, y - 8.0, 18.0, y + 2.0)]          # pad for the via grid, part of island A
            s += via_grid(V1, 9.4, y - 7.6, 5, n // 5)[:n] if n <= 25 else []
            if n > 25:
                s += [R(M1, 9.0, y - 30.0, 18.0, y - 8.0)] + via_grid(V1, 9.4, y - 29.6, 5, n // 5)
            a06 = area - .32 * (.24 * 83.33 + 75)
            c10_emit('ANT_05_1', f'p2{tag}-poly-jumper-diodes-via1-ratio-{area / .32:.0f}', s, True,
                 PEX + f'Ag 0.32, VIA1 {area:.2f} um2 -> ratio {area / .32:.0f} > 20; ANT_05_1: no diode -> fires',
                 'P2 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
            c10_emit('ANT_06_01', f'p2{tag}-poly-jumper-diodes-via1-ratio-{area / .32:.0f}', s, a06 > 0,
                 PEX + f'ANT_06_01: A - Ag(83.33*0.24+75) = {a06:.3f} -> '
                 + ('fires (only if the jumper joins the diodes first)' if a06 > 0 else 'clean'),
                 'P2 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=a06 > 0)
        wg = 2.1
        y = wg + 1.5
        for tag in ('a', 'b'):
            s = two_diodes(wg) + [R(V1, 4.9, y + .6, 5.7, y + 1.4), R(M2, 4.3, y, 12.0, y + 2.0),
                                  R(V2, 10.6, y + .6, 11.4, y + 1.4)]
            if tag == 'a':
                Lm3 = 601.45
                s.append(R(M3, 10.0, y, 10.0 + Lm3, y + 2.0))
                P3 = 2 * (Lm3 + 2)
            else:
                s.append(comb(M3, 10.0, y, 162, 40, 500))
                P3 = 2 * (2 + 162) + 2 * 40 * 500
            ratio = .87 * P3 / 1.05
            lim = 8000 * .24 + 30000
            c10_emit('ANT_02_3', f'p3{tag}-poly-jumper-diodes-m3-ratio-{ratio:.0f}', s, True,
                 PEX + f'Ag 1.05, M3 P {P3:.1f} -> ratio {ratio:.1f}; ANT_02_3: no diode -> > 400 fires',
                 'P3 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
            c10_emit('ANT_03_3', f'p3{tag}-poly-jumper-diodes-m3-ratio-{ratio:.0f}', s, ratio > lim,
                 PEX + f'ANT_03_3: limit 8000*0.24+30000 = {lim:.0f}; ratio {ratio:.1f} -> '
                 + ('fires (only if the jumper joins the diodes first)' if ratio > lim else 'clean'),
                 'P3 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=ratio > lim)
        c10_emit('ANT_02_1', 'd1-dbu-0.0005', common, True,
             ANT02 + 'the T-series gate + M1 (ratio 1052.6) written with dbu 0.0005. ANT deck PRECISION 1000: Calibre '
             'is expected to refuse the layout like the DRC deck did (0169); KLayout refuses (AntennaInputError)',
             'D1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', dbu=.0005, raises=True, uncertain=True,
             expect='refused')
        wg = 2.1
        g1 = amos(wg) + amos(wg, dx=10) + [R(M1, -.5, wg + 1.5, 597.5, wg + 3.5)]
        c10_emit('ANT_02_1', 'g1-two-gates-share-m1-ratio-600-vs-300', g1, False,
             ANT02 + 'two 0.5x2.1 gates (Ag 1.05 each) on one M1 (P 1200): one gate 600 > 400, both 300 < 400. '
             'NET AREA RATIO sums GATE over the net -> clean', 'G1 (antenna-check-report.md 수정 라운드 1)', deck='ANT')
        wg = .64
        g1 = amos(wg) + amos(wg, dx=10) + [R(M1, -.5, wg + 1.5, 40, wg + 3.5)] + via_row(V1, 14, wg + 2.1, 15)
        c10_emit('ANT_05_1', 'g1-two-gates-share-via1-ratio-30-vs-15', g1, False,
             ANT05 + 'two gates (Ag 0.32 each) share M1 with 15 VIA1 (9.6 um2): one gate 30 > 20, both 15 -> clean',
             'G1', deck='ANT')
    c10()
    return result
