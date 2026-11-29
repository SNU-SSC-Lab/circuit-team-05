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
    # ---- Batch 3 of the unported DRC deck rules (SPEC 0021): active, poly, implant and contact rules on the
    # deck's gate and contact layers. The 142 fixtures Calibre judged on 2026-11-28
    # (golden/drc-fixtures-20261128d), moved from drc_cases_pending_c1a.py when drc_ports.py ported the
    # rules (the 2.ACT.E4/E5 fixtures stay there for batch 2). The code is that file's helpers and the
    # sections of these rules, in their order, with names changed for this file's rules (no import:
    # floor(v*100+1e-6)/100 is (v*100+1e-6)//1/100, the same float; no lambda), so every case_sha256 is the
    # one Calibre read. It sits in its own function so its helper names (R, snap, mos, ...) do not replace
    # the ones above. Every fixture gets the CHIPBOUNDARY frame 10 um around its shapes, as Calibre ran it.
    def c1a_front_end():
        CB, KEY, NW, PW, ACT, P1, P2, NSD, PSD = 0, 1, 2, 3, 11, 12, 13, 14, 15
        CONT, M1, RES, CAP, BJT, DIODE, LVSD = 31, 32, 51, 53, 56, 57, 60

        def r(v):
            return round(v+0.0, 3)+0.0

        def snap(v):
            """Round down to the 0.01 um grid (centres of odd widths such as 100.01)."""
            return (v*100+1e-6)//1/100

        def R(layer, x1, y1, x2, y2):
            return [layer, [r(x1), r(y1), r(x2), r(y2)]]

        def cont(x, y, metal=True):
            """0.6 um contact with lower-left (x, y) and MET1 enclosing it by 0.6."""
            shapes = [R(CONT, x, y, x+.6, y+.6)]
            if metal:
                shapes.append(R(M1, x-.6, y-.6, x+1.2, y+1.2))
            return shapes

        def sides(value):
            return tuple(value) if isinstance(value, (tuple, list)) else (value,)*4

        def tap(kind, x, y, w=1.6, h=1.6, imp=.5, contacted=True, cx=None, cy=None):
            """ACT (x..x+w, y..y+h) with NSD ('n') or PSD ('p'); imp = margin or (l, b, r, t)."""
            il, ib, ir, it = sides(imp)
            shapes = [R(ACT, x, y, x+w, y+h), R(NSD if kind == 'n' else PSD, x-il, y-ib, x+w+ir, y+h+it)]
            if contacted:
                shapes += cont(x+w/2-.3 if cx is None else cx, y+h/2-.3 if cy is None else cy)
            return shapes

        def mos(kind, x, y, W=2.0, L=.5, sdl=2.0, sdr=2.0, endcap=.5, pad='top', pad_gap=1.1,
                pad_dx=0., imp=.5, cl=True, cr=True, implant=True):
            """Transistor, ACT lower-left (x, y), vertical gate. Source/drain contacts sit 0.5
            inside the outer ACT edges. pad='top'/'bottom' adds a contacted 1.6-wide poly pad
            pad_gap away from the ACT; `endcap` is the opposite gate end-cap."""
            xg, yt = x+sdl, y+W
            xr = xg+L+sdr
            shapes = [R(ACT, x, y, xr, yt)]
            if implant:
                il, ib, ir, it = sides(imp)
                shapes.append(R(NSD if kind == 'n' else PSD, x-il, y-ib, xr+ir, yt+it))
            cy = snap(y+W/2-.3)
            if cl:
                shapes += cont(x+.5, cy)
            if cr:
                shapes += cont(xr-1.1, cy)
            xc = snap(xg+L/2+pad_dx)
            reach = max(pad_gap, 1.1)+1.6
            if pad == 'top':
                shapes.append(R(P1, xg, y-endcap, xg+L, yt+pad_gap))
                shapes.append(R(P1, xc-.8, yt+pad_gap, xc+.8, yt+reach))
                shapes += cont(xc-.3, yt+reach-1.1)
            elif pad == 'bottom':
                shapes.append(R(P1, xg, y-pad_gap, xg+L, yt+endcap))
                shapes.append(R(P1, xc-.8, y-reach, xc+.8, y-pad_gap))
                shapes += cont(xc-.3, y-reach+.5)
            else:
                shapes.append(R(P1, xg, y-endcap, xg+L, yt+endcap))
            return shapes

        def act_right(sdl=2.0, L=.5, sdr=2.0, x=0.):
            return x+sdl+L+sdr

        def nmos_cell(x=0., y=0., W=2.0, ptap=True, **kw):
            """NMOS plus a contacted PTAP 2.4 um to its left (both in the substrate PWELL)."""
            shapes = mos('n', x, y, W=W, **kw)
            if ptap:
                shapes += tap('p', x-4.0, snap(y+W/2-.8))
            return shapes

        def pmos_cell(x=0., y=0., W=2.0, ntap=True, outer_ptap=True, margin=2.0, **kw):
            """PMOS + contacted NTAP in one NWELL (margin 2.0) + PTAP outside the NWELL."""
            xr = act_right(kw.get('sdl', 2.0), kw.get('L', .5), kw.get('sdr', 2.0), x)
            shapes = mos('p', x, y, W=W, **kw)
            if ntap:
                shapes += tap('n', x-4.0, snap(y+W/2-.8))
            shapes.append(R(NW, x-6.0, y-margin, xr+margin, y+W+margin))
            if outer_ptap:
                shapes += tap('p', x-9.6, snap(y+W/2-.8))
            return shapes

        def poly_bar(layer, x1, y1, x2, y2, cx, cy):
            """Contacted poly (layer 12 or 13) rectangle; contact lower-left (cx, cy)."""
            return [R(layer, x1, y1, x2, y2)]+cont(cx, cy)

        def nwell_with_tap(x1, y1, x2, y2, tx, ty):
            return [R(NW, x1, y1, x2, y2)]+tap('n', tx, ty)

        def resistor(x, y, lvsd=True, implant=None):
            """P+ POLY2 resistor 2 x 10: RES over all of it, LVSD over the body, end contacts."""
            shapes = [R(P2, x, y, x+2, y+10), R(RES, x-.5, y-.5, x+2.5, y+10.5)]
            if lvsd:
                shapes.append(R(LVSD, x, y+1.6, x+2, y+8.4))
            if implant:
                shapes.append(R(implant, x-.5, y-.5, x+2.5, y+10.5))
            return shapes+cont(x+.7, y+.5)+cont(x+.7, y+8.9)

        def pip_cap(x, y, implant=None, p2_cont=(3.7, 3.7)):
            """PIP capacitor: POLY1 11x8 bottom plate, POLY2 6x6 top plate, CAP marker, contacts."""
            shapes = [R(P1, x, y, x+11, y+8), R(P2, x+1, y+1, x+7, y+7), R(CAP, x-1, y-1, x+12, y+9)]
            if implant:
                shapes.append(R(implant, x-.5, y-.5, x+11.5, y+8.5))
            return shapes+cont(x+p2_cont[0], y+p2_cont[1])+cont(x+9.0, y+3.7)

        def c1a(rule, label, shapes, fail, why, hierarchy=False, uncertain=False):
            xs = [v for layer, s in shapes for v in ([p[0] for p in s] if isinstance(s[0], list) else [s[0], s[2]])]
            ys = [v for layer, s in shapes for v in ([p[1] for p in s] if isinstance(s[0], list) else [s[1], s[3]])]
            frame = R(CB, min(xs)-10, min(ys)-10, max(xs)+10, max(ys)+10)
            emit(rule, label, shapes+[frame], fail, hierarchy)

        # ---------------- 2.ACT.W2 : max transistor width 100 -------------------------
        W2 = 'LENGTH (PN_ACT NOT GATE) > 100: every edge of the source/drain pieces; transistor width W='
        for W, fail in [(99.99, False), (100.0, False), (100.01, True)]:
            c1a('2.ACT.W2', f'nmos-W-{W:.2f}', nmos_cell(W=W), fail, W2+f'{W}')
        c1a('2.ACT.W2', 'pmos-W-100.00', pmos_cell(W=100.0), False, W2+'100')
        c1a('2.ACT.W2', 'pmos-W-100.01', pmos_cell(W=100.01), True, W2+'100.01')
        c1a('2.ACT.W2', 'nmos-W-100.01-child-rotated', nmos_cell(W=100.01), True, W2+'100.01', hierarchy=True)
        c1a('2.ACT.W2', 'nmos-W-2-long-drain-100.01', nmos_cell(sdr=100.01)+tap('p', act_right(sdr=100.01)+2.4, .2), True,
             'deck LENGTH also counts the 100.01-long drain edges of a W=2 transistor (deck-literal, not the PDF intent)')
        c1a('2.ACT.W2', 'ptap-150-long-not-a-transistor', tap('p', 0, 0, h=150), False,
             'PTAP is not (NACT OR PACT) INTERACT ALLGATE')

        # ---------------- 2.ACT.E1 : ACT extension beyond gate 0.85 -------------------
        E1 = 'ENC NGATE_W/PGATE_W ACT < 0.85: uncontacted source length beyond the gate edge = '
        for e, fail in [(.84, True), (.85, False), (.86, False)]:
            c1a('2.ACT.E1', f'nmos-sd-{e:.2f}', nmos_cell(sdl=e, cl=False), fail, E1+f'{e}')
        c1a('2.ACT.E1', 'pmos-sd-0.84', pmos_cell(sdl=.84, cl=False), True, E1+'0.84')
        c1a('2.ACT.E1', 'pmos-sd-0.85', pmos_cell(sdl=.85, cl=False), False, E1+'0.85')
        c1a('2.ACT.E1', 'nmos-sd-0.84-child-rotated', nmos_cell(sdl=.84, cl=False), True, E1+'0.84', hierarchy=True)

        # ---------------- 2.ACT.bad1 : ACT must have NSD or PSD -----------------------
        AB1 = 'NOT INTERACT ACT (NACT OR PACT) and ACT NOT (NACT OR PACT): '
        c1a('2.ACT.bad1', 'act-without-implant', tap('p', -4.0, 0)+[R(ACT, 0, 0, 2, 2)]+cont(.7, .7), True, AB1+'bare contacted ACT')
        c1a('2.ACT.bad1', 'act-half-implanted', tap('p', -4.0, 0)+[R(ACT, 0, 0, 4, 2), R(PSD, -.5, -.5, 2, 2.5)]+cont(.7, .7), True,
             AB1+'PSD covers only x<2 of a 4-long ACT')
        c1a('2.ACT.bad1', 'act-implant-coincident', tap('p', -4.0, 0)+tap('p', 0, 0, imp=0), False,
             AB1+'PSD exactly equal to ACT covers it (6.PSD.E fires instead)')
        c1a('2.ACT.bad1', 'butted-nsd-psd', tap('p', -4.0, 0)+[R(ACT, 0, 0, 4.6, 1.6), R(PSD, -.5, -.5, 2, 2.1), R(NSD, 2, -.5, 5.1, 2.1)]
             + cont(.5, .5)+cont(3.5, .5), False, AB1+'ACT fully covered by abutting PSD+NSD')
        c1a('2.ACT.bad1', 'nmos', nmos_cell(), False, AB1+'implanted transistor')
        c1a('2.ACT.bad1', 'act-without-implant-child-rotated', tap('p', -4.0, 0)+[R(ACT, 0, 0, 2, 2)]+cont(.7, .7), True,
             AB1+'bare contacted ACT', hierarchy=True)

        # ---------------- 2.ACT.bad2 / bad3 : wrong well -------------------------------
        AB2 = 'AND NMOS NWELL: '
        c1a('2.ACT.bad2', 'nmos-inside-nwell', mos('n', 0, 0)+nwell_with_tap(-6, -2, 6.5, 4, -4.0, .2)+tap('p', -9.6, .2), True,
             AB2+'NMOS fully inside a tapped NWELL')
        c1a('2.ACT.bad2', 'nmos-half-in-nwell', nmos_cell()+nwell_with_tap(2.5, -3, 10, 5, 6.6, .2), True, AB2+'NWELL covers x>=2.5 of the NMOS')
        c1a('2.ACT.bad2', 'nmos-abuts-nwell', nmos_cell()+nwell_with_tap(4.5, -3, 11, 5, 7.0, .2), False, AB2+'NWELL edge on the ACT edge: zero-area AND')
        c1a('2.ACT.bad2', 'nmos-in-pwell', nmos_cell(), False, AB2+'normal NMOS')
        c1a('2.ACT.bad2', 'ntap-in-nwell', nwell_with_tap(0, 0, 6, 6, 2.2, 2.2)+tap('p', -4.0, 2.2), False, AB2+'N+ ACT without poly is not NMOS')
        c1a('2.ACT.bad2', 'nmos-inside-nwell-child-rotated', mos('n', 0, 0)+nwell_with_tap(-6, -2, 6.5, 4, -4.0, .2)+tap('p', -9.6, .2),
             True, AB2+'as nmos-inside-nwell', hierarchy=True)
        AB3 = 'AND PMOS PWELL (PWELL = PWELLi OR (BULK NOT NWELL)): '
        c1a('2.ACT.bad3', 'pmos-without-nwell', mos('p', 0, 0)+tap('p', -4.0, .2), True, AB3+'PMOS in the substrate')
        c1a('2.ACT.bad3', 'pmos-half-outside-nwell', mos('p', 0, 0)+[R(NW, -6, -2, 2.5, 4)]+tap('n', -4.0, .2)+tap('p', -9.6, .2), True,
             AB3+'NWELL ends at x=2.5 inside the PMOS ACT')
        c1a('2.ACT.bad3', 'pmos-in-nwell', pmos_cell(), False, AB3+'normal PMOS')
        c1a('2.ACT.bad3', 'drawn-pwell-over-pmos', pmos_cell()+[R(PW, -.5, -.5, 5, 2.5)], True,
             AB3+'drawn PWELLi inside the NWELL is still PWELL')
        c1a('2.ACT.bad3', 'ptap-in-pwell', tap('p', 0, 0), False, AB3+'P+ ACT without poly is not PMOS')
        c1a('2.ACT.bad3', 'pmos-without-nwell-child-rotated', mos('p', 0, 0)+tap('p', -4.0, .2), True, AB3+'PMOS in the substrate', hierarchy=True)

        # ---------------- 3.PL1.W2 : max gate length 100 ------------------------------
        def long_gate(kind, L):
            """Taps at both ends (and an NTAP under the middle for PMOS) keep 2.ACT.T1/T2 quiet."""
            xr = act_right(L=L)
            if kind == 'n':
                return nmos_cell(L=L)+tap('p', xr+2.4, .2)
            return pmos_cell(L=L, margin=4.0)+tap('n', snap(xr/2-.8), -3.4)+tap('p', xr+6.0, .2)
        PW2 = 'NOT ALLGATE (INT (POLY1 INSIDE EDGE ACT) <= 100 REGION): gate length L='
        for L, fail in [(.5, False), (99.99, False), (100.0, False), (100.01, True)]:
            c1a('3.PL1.W2', f'nmos-L-{L:.2f}', long_gate('n', L), fail, PW2+f'{L}')
        c1a('3.PL1.W2', 'pmos-L-100.00', long_gate('p', 100.0), False, PW2+'100')
        c1a('3.PL1.W2', 'pmos-L-100.01', long_gate('p', 100.01), True, PW2+'100.01')
        c1a('3.PL1.W2', 'nmos-L-100.01-child-rotated', long_gate('n', 100.01), True, PW2+'100.01', hierarchy=True)

        # ---------------- 3.PL1.S1 : field poly space 0.6 -----------------------------
        def field_bars(g):
            b = 1.6+g
            return (tap('p', -4.0, 2.2)+poly_bar(P1, 0, 0, 1.6, 6, .5, 4.5)
                    + poly_bar(P1, b, 0, b+1.6, 6, b+.5, .9))
        PS1 = 'OneSpace_check POLY1 0.6 NOT INTERACT ACT: two contacted field poly bars, gap '
        for g, fail in [(.59, True), (.6, False), (.61, False)]:
            c1a('3.PL1.S1', f'field-gap-{g:.2f}', field_bars(g), fail, PS1+f'{g}')
        c1a('3.PL1.S1', 'field-gap-0.59-child-rotated', field_bars(.59), True, PS1+'0.59', hierarchy=True)

        def two_fingers(kind, g):
            """Series stack: one ACT, gates at x 2.0 and 2.5+g, pads on opposite sides."""
            xr = 2.0+.5+g+.5+2.0
            shapes = [R(ACT, 0, 0, xr, 2), R(NSD if kind == 'n' else PSD, -.5, -.5, xr+.5, 2.5)]
            shapes += cont(.5, .7)+cont(xr-1.1, .7)
            g2 = 2.5+g
            shapes += [R(P1, 2.0, -.5, 2.5, 3.1), R(P1, 1.45-.5, 3.1, 3.05-.5, 4.7)]+cont(1.95-.5, 3.6)
            shapes += [R(P1, g2, -1.1, g2+.5, 2.5), R(P1, g2+.25-.8+.5, -2.7, g2+.25+.8+.5, -1.1)]+cont(g2+.25-.3+.5, -2.2)
            if kind == 'n':
                shapes += tap('p', -4.0, .2)
            else:
                shapes += [R(NW, -6, -2, xr+2, 4)]+tap('n', -4.0, .2)+tap('p', -9.6, .2)
            return shapes
        c1a('3.PL1.S1', 'gap-0.59-over-act-is-S2', two_fingers('n', .59), False,
             'the 0.59 poly space region crosses ACT, so NOT INTERACT ACT drops it (3.PL1.S2 fires instead)')

        # ---------------- 3.PL1.S2 : gate to gate space 0.6 ---------------------------
        PS2 = 'OneSpace_check NGATE/PGATE 0.6: two gates on one ACT (series), gate gap '
        for g, fail in [(.59, True), (.6, False), (.61, False)]:
            c1a('3.PL1.S2', f'nmos-gap-{g:.2f}', two_fingers('n', g), fail, PS2+f'{g}')
        c1a('3.PL1.S2', 'pmos-gap-0.59', two_fingers('p', .59), True, PS2+'0.59')
        c1a('3.PL1.S2', 'pmos-gap-0.60', two_fingers('p', .6), False, PS2+'0.60')
        c1a('3.PL1.S2', 'nmos-gap-0.59-child-rotated', two_fingers('n', .59), True, PS2+'0.59', hierarchy=True)

        # ---------------- 3.PL1.S3 : field poly to ACT 0.5 ----------------------------
        def tap_bar(g, layer=P1, e=.5):
            """PTAP ACT x 0..1.6, y 0..1.6 (contact enclosure e toward the bar) + contacted bar at gap g right of it."""
            b = 1.6+g
            cx = 1.6-e-.6
            return tap('p', 0, 0, cx=cx)+poly_bar(layer, b, -5, b+1.6, 4, b+.5, -4.5)
        PS3 = 'TwoSpace_check ACT POLY1 0.5: PTAP ACT to contacted field poly bar gap '
        for g, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('3.PL1.S3', f'tap-to-field-poly-{g:.2f}', tap_bar(g), fail, PS3+f'{g}')
        c1a('3.PL1.S3', 'tap-to-field-poly-0.49-child-rotated', tap_bar(.49), True, PS3+'0.49', hierarchy=True)
        c1a('3.PL1.S3', 'gate-pad-0.49-above-own-act', nmos_cell(pad_gap=.49), True, 'gate contact pad bottom edge 0.49 above its ACT')
        c1a('3.PL1.S3', 'gate-pad-0.50-above-own-act', nmos_cell(pad_gap=.5), False, 'gate contact pad bottom edge 0.50 above its ACT')
        c1a('3.PL1.S3', 'gate-crossing-act', nmos_cell(), False, 'plain transistor: gate edges cross ACT at 90 deg, end-cap 0.5')

        # ---------------- 3.PL1.S4 : transistor poly to transistor ACT 0.5 ------------
        PS4 = 'TwoSpace_check POLY1_TR TR_POLY1 0.5 (poly and ACT both part of transistors): '
        for g, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('3.PL1.S4', f'own-gate-pad-{g:.2f}', nmos_cell(pad_gap=g), fail, PS4+f'gate pad {g} above its own ACT')

        def stacked(g):
            """Transistor A at origin (bottom end-cap 0.6) above transistor B whose ACT top is g below A's end-cap."""
            yb = -.6-g-2.0
            return (mos('n', 0, 0, endcap=.6)+mos('n', -4.0, yb, sdl=2.0, sdr=6.0, pad='bottom', imp=(.5, .5, .5, 1.0))
                    + tap('p', -8.0, yb+.2))
        for g, fail in [(.49, True), (.5, False)]:
            c1a('3.PL1.S4', f'endcap-to-other-transistor-act-{g:.2f}', stacked(g), fail,
                 PS4+f"transistor A's gate end-cap {g} above transistor B's source/drain ACT")
        c1a('3.PL1.S4', 'own-gate-pad-0.49-child-rotated', nmos_cell(pad_gap=.49), True, PS4+'gate pad 0.49', hierarchy=True)
        c1a('3.PL1.S4', 'field-poly-bar-near-transistor-act', mos('n', 0, 0)+poly_bar(P1, -2.09, -3, -.49, 5, -1.59, -2.5)
             + tap('p', 6.9, .2), False, 'field bar (no ACT) 0.49 left of NMOS ACT: not POLY1_TR (3.PL1.S3 fires)')

        def pad_near_tap(g):
            return mos('n', 0, 0)+tap('p', 2.8, 4.7+g, w=4.6, cx=6.3)
        c1a('3.PL1.S4', 'gate-pad-near-tap-act', pad_near_tap(.49), False,
             'gate pad 0.49 below a PTAP ACT: PTAP does not interact transistor poly, so not TR_POLY1 (3.PL1.S3 fires)')

        # ---------------- 3.PL1.O : end-cap 0.5 ---------------------------------------
        PO = 'INT (POLY1_ON_ACT NOT ACT) < 0.5 plus COIN EDGE POLY1_ON_ACT ACT: bottom end-cap '
        for e, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('3.PL1.O', f'nmos-endcap-{e:.2f}', nmos_cell(endcap=e), fail, PO+f'{e}')
        c1a('3.PL1.O', 'nmos-endcap-0-flush', nmos_cell(endcap=0), True, PO+'0 (poly edge coincident with ACT edge)')
        c1a('3.PL1.O', 'nmos-poly-ends-inside-act', nmos_cell(endcap=-.5), False,
             'gate poly stops 0.5 inside ACT: no field piece and no coincident edge, so the deck reports nothing (deck-literal)', uncertain=True)
        c1a('3.PL1.O', 'pmos-endcap-0.49', pmos_cell(endcap=.49), True, PO+'0.49')
        c1a('3.PL1.O', 'pmos-endcap-0.50', pmos_cell(endcap=.5), False, PO+'0.50')
        c1a('3.PL1.O', 'nmos-endcap-0.49-child-rotated', nmos_cell(endcap=.49), True, PO+'0.49', hierarchy=True)

        # ---------------- 5.NSD.E / 6.PSD.E : implant enclosure of ACT 0.5 ------------
        for rule, kind, imp_layer in [('5.NSD.E', 'n', NSD), ('6.PSD.E', 'p', PSD)]:
            name = 'NSD' if kind == 'n' else 'PSD'
            why = f'(ACT INTERACT {name}) AND (EXPAND EDGE {name} INSIDE BY 0.5): {name} left margin over the tap ACT = '

            def implant_tap(m):
                if kind == 'n':
                    return nwell_with_tap(-2, -2, 3.6, 3.6, 0, 0)[:1]+tap('n', 0, 0, imp=(m, .5, .5, .5))+tap('p', -6.0, 0)
                return tap('p', 0, 0, imp=(m, .5, .5, .5))
            for m, fail in [(.49, True), (.5, False), (.51, False)]:
                c1a(rule, f'tap-margin-{m:.2f}', implant_tap(m), fail, why+f'{m}')
            c1a(rule, 'tap-margin-0.49-child-rotated', implant_tap(.49), True, why+'0.49', hierarchy=True)
            cell = nmos_cell if kind == 'n' else pmos_cell
            c1a(rule, 'transistor-margin-0.49', cell(imp=(.49, .5, .5, .5)), True, f'{name} left margin over the transistor ACT 0.49')
            c1a(rule, 'transistor-margin-0.50', cell(imp=.5), False, f'{name} margin 0.50 on all sides')
            c1a(rule, 'butted-nsd-psd-on-one-act', tap('p', -4.0, 0)+[R(ACT, 0, 0, 4.6, 1.6), R(PSD, -.5, -.5, 2, 2.1), R(NSD, 2, -.5, 5.1, 2.1)]
                 + cont(.5, .5)+cont(3.5, .5), True,
                 f'the {name} edge at x=2 crosses the ACT, so the 0.5 inside band overlaps it (deck flags butted taps)')

        # ---------------- 5.NSD.bad1 / 6.PSD.bad1 : implant must cover something -----
        for rule, imp_layer in [('5.NSD.bad1', NSD), ('6.PSD.bad1', PSD)]:
            name = 'NSD' if imp_layer == NSD else 'PSD'
            why = f'NOT INTERACT {name} (ACT OR (POLY1 AND POLY2 AND {name} AND CAP) OR (POLY2 AND {name} AND RES)): '
            base = tap('p', -4.0, 0) if imp_layer == NSD else tap('n', -5.0, 0)+[R(NW, -7, -2, -1.4, 3.6)]+tap('p', -10.6, 0)
            c1a(rule, 'floating-implant', base+[R(imp_layer, 0, 0, 2, 2)], True, why+'implant rectangle over nothing')
            c1a(rule, 'over-act', nmos_cell() if imp_layer == NSD else pmos_cell(), False, why+'implant over transistor ACT')
            c1a(rule, 'over-field-poly1-only', base+poly_bar(P1, 0, 0, 1.6, 6, .5, 4.5)+[R(imp_layer, -.5, -.5, 2.1, 3)], True,
                 why+'implant over POLY1 only')
            c1a(rule, 'over-poly2-without-res', base+poly_bar(P2, 0, 0, 1.6, 6, .5, 4.5)+[R(imp_layer, -.5, -.5, 2.1, 3)], True,
                 why+'implant over POLY2 without RES')
            c1a(rule, 'over-poly2-resistor', base+resistor(0, 0, implant=imp_layer), False, why+'implant over POLY2 AND RES')
            c1a(rule, 'over-pip-cap', base+pip_cap(0, 0, implant=imp_layer), False, why+'implant over POLY1 AND POLY2 AND CAP')
            c1a(rule, 'floating-implant-child-rotated', base+[R(imp_layer, 0, 0, 2, 2)], True, why+'floating', hierarchy=True)

        # ---------------- 7.CONT.S3 : S/D contact to gate 0.75 ------------------------
        CS3 = 'TwoSpace_check NGATE/PGATE ACT_ON_CONT 0.75: source contact edge to gate edge = '
        for g, fail in [(.74, True), (.75, False), (.76, False)]:
            c1a('7.CONT.S3', f'nmos-{g:.2f}', nmos_cell(sdl=1.1+g), fail, CS3+f'{g}')
        c1a('7.CONT.S3', 'pmos-0.74', pmos_cell(sdl=1.84), True, CS3+'0.74')
        c1a('7.CONT.S3', 'pmos-0.75', pmos_cell(sdl=1.85), False, CS3+'0.75')
        c1a('7.CONT.S3', 'nmos-0.74-child-rotated', nmos_cell(sdl=1.84), True, CS3+'0.74', hierarchy=True)

        # ---------------- 7.CONT.S4 : ACT contact to field poly 0.75 ------------------
        CS4 = 'TwoSpace_check POLY1_FIELD ACT_ON_CONT 0.75 (POLY1_FIELD = POLY1 NOT ALLGATE): '
        for e, fail in [(.24, True), (.25, False), (.26, False)]:
            c1a('7.CONT.S4', f'tap-contact-to-field-poly-{e+.5:.2f}', tap_bar(.5, e=e), fail,
                 CS4+f'field bar 0.5 from PTAP ACT, contact enclosure {e} toward it -> {e+.5:.2f} (7.CONT.E1 also fires)')
        c1a('7.CONT.S4', 'tap-contact-to-field-poly-0.74-child-rotated', tap_bar(.5, e=.24), True, CS4+'0.74', hierarchy=True)

        def unimplanted(g, kind=None):
            shapes = mos('n', 0, 0, sdl=1.1+g, implant=False) if kind is None else mos('p', 0, 0, sdl=1.1+g)
            return shapes+tap('p', -4.0, .2)
        for g, fail in [(.74, True), (.75, False)]:
            c1a('7.CONT.S4', f'poly-over-unimplanted-act-{g:.2f}', unimplanted(g), fail,
                 CS4+f'poly over ACT without implant is not ALLGATE; contact {g} from it (7.CONT.S3 cannot fire)')
            c1a('7.CONT.S4', f'pmos-shape-without-nwell-{g:.2f}', unimplanted(g, 'p'), fail,
                 CS4+f'PACT outside NWELL is not PGATE; contact {g} from its poly')
        c1a('7.CONT.S4', 'transistor-endcap-diagonal', nmos_cell(), False, 'plain NMOS: contact to end-cap corner ~1.14')

        # ---------------- 7.CONT.S6 : ACT contact to POLY2 1.0 ------------------------
        CS6 = 'TwoSpace_check POLY2 ACT_ON_CONT 1.0: PTAP contact to contacted POLY2 bar = '
        for g, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('7.CONT.S6', f'poly2-gap-{g:.2f}', tap_bar(g, P2), fail, CS6+f'{g+.5:.2f} (POLY2 {g} from ACT, enclosure 0.5)')
        for e, fail in [(.39, True), (.4, False)]:
            c1a('7.CONT.S6', f'contact-enclosure-{e:.2f}', tap_bar(.6, P2, e=e), fail, CS6+f'{e+.6:.2f} (POLY2 0.6 from ACT, enclosure {e})')
        c1a('7.CONT.S6', 'poly2-gap-0.49-child-rotated', tap_bar(.49, P2), True, CS6+'0.99', hierarchy=True)

        # ---------------- 7.CONT.S7 : POLY1 contact to POLY2 resistor 1.25 ------------
        def poly1_by_resistor(d, e=.5, lvsd=True):
            x = 2+d
            return tap('p', -4.0, 4.2)+resistor(0, 0, lvsd=lvsd)+poly_bar(P1, x, 4.2, x+1.6, 5.8, x+e, 4.7)
        CS7 = 'TwoSpace_check POLY1_ON_CONT POLY2_RES 1.25 (POLY2_RES needs POLY2 AND LVSD AND RES): contact to resistor = '
        for d, e, fail in [(.74, .5, True), (.75, .5, False), (.76, .5, False), (.75, .49, True)]:
            c1a('7.CONT.S7', f'poly1-gap-{d:.2f}-enc-{e:.2f}', poly1_by_resistor(d, e), fail, CS7+f'{d+e:.2f}')
        c1a('7.CONT.S7', 'no-lvsd-not-a-resistor', poly1_by_resistor(.74, lvsd=False), False,
             'same 1.24 geometry without LVSD: POLY2 is not POLY2_RES (4.PL2.S2 still fires)')
        c1a('7.CONT.S7', 'poly1-gap-0.74-child-rotated', poly1_by_resistor(.74), True, CS7+'1.24', hierarchy=True)

        # ---------------- 7.CONT.S8 : POLY2 contact to POLY1 1.25 ---------------------
        def poly2_by_poly1(d, e=.5, touch=False):
            b = 1.6+d
            shapes = tap('p', -4.0, 0)+[R(P2, 0, 0, 1.6, 1.6)]+cont(1.6-e-.6, .5)+poly_bar(P1, b, -4, b+1.6, 5.6, b+.5, -3.5)
            if touch:
                shapes += [R(P2, 0, 1.6, .8, 3.8), R(P2, 0, 3.0, b, 3.8)]
            return shapes
        CS8 = 'TwoSpace_check (CONT INTERACT (POLY2 NOT INTERACT POLY1)) POLY1 1.25: contact to POLY1 = '
        for d, e, fail in [(.74, .5, True), (.75, .5, False), (.76, .5, False), (.75, .49, True)]:
            c1a('7.CONT.S8', f'poly1-gap-{d:.2f}-enc-{e:.2f}', poly2_by_poly1(d, e), fail, CS8+f'{d+e:.2f}')
        c1a('7.CONT.S8', 'poly1-gap-0.74-child-rotated', poly2_by_poly1(.74), True, CS8+'1.24', hierarchy=True)
        c1a('7.CONT.S8', 'poly2-touches-poly1-elsewhere', poly2_by_poly1(.74, touch=True), False,
             'same 1.24 contact, but the POLY2 arm abuts the POLY1 bar, so POLY2 INTERACT POLY1 and the contact is excluded', uncertain=True)
        c1a('7.CONT.S8', 'pip-cap-top-plate-contact', tap('p', -4.0, 3.2)+pip_cap(0, 0), False,
             'contact on cap POLY2 (interacts POLY1) is excluded')

        # ---------------- 7.CONT.E4 : POLY2 enclosure of contact 0.5 ------------------
        def poly2_pad(e, outside=False):
            w = 1.1+e
            shapes = tap('p', -4.0, 0)+[R(P2, 0, 0, w, 1.6)]
            return shapes+cont(.5 if not outside else w-.3, .5)
        CE4 = 'Enc_check (CONT NOT INTERACT (POLY2 AND POLY1)) (POLY2 NOT RES) 0.5: right-side enclosure '
        for e, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('7.CONT.E4', f'poly2-pad-enc-{e:.2f}', poly2_pad(e), fail, CE4+f'{e}')
        c1a('7.CONT.E4', 'poly2-pad-enc-0.49-child-rotated', poly2_pad(.49), True, CE4+'0.49', hierarchy=True)
        c1a('7.CONT.E4', 'contact-half-outside-poly2', poly2_pad(.5, outside=True), True, CE4+'-0.3 (contact crosses the POLY2 edge)')
        c1a('7.CONT.E4', 'resistor-contact-enc-0.3', tap('p', -4.0, 4.2)+[R(P2, 0, 0, 2, 10), R(RES, -.5, -.5, 2.5, 10.5), R(LVSD, 0, 1.6, 2, 8.4)]
             + cont(.3, .5)+cont(.7, 8.9), False, 'contact 0.3 from POLY2 edge but POLY2 is inside RES: B = POLY2 NOT RES is empty there (14.PL2PR.E2 fires)')
        c1a('7.CONT.E4', 'pip-cap-contact-enc-0.3', tap('p', -4.0, 3.2)+pip_cap(0, 0, p2_cont=(1.3, 3.7)), False,
             'contact 0.3 from the cap POLY2 edge but over POLY1 AND POLY2, so excluded (15.CAP.E2 fires)')

    c1a_front_end()

    # ---- Batch 3 extra Calibre fixtures (SPEC 0021, 2026-11-28 C10 run): shapes the C1a fixtures left open
    # (bent/45-degree gates, gate edges partly on the ACT edge, concave implant corners, vertex-only contact,
    # SINGULAR touch, abutting NGATE/PGATE). Golden: golden/drc-fixtures-20261128f. The definitions are the
    # C10 generator's output written out (case_sha256 = the GDS Calibre read); `fail` is Calibre's verdict,
    # and the 7 cases whose hypothesis Calibre did not confirm keep the run hash as run_case_sha256.
    for c10 in (
        [{'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-1-gate-edge-half-on-act-edge-sd-0.84',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [[-0.84, 0.0], [2.5, 0.0], [2.5, 4.0], [0.0, 4.0], [0.0, 2.0], [-0.84, 2.0]]],
                     [14, [-1.34, -0.5, 3.0, 4.5]], [12, [0.0, -0.5, 0.5, 4.5]], [11, [-5.34, 0.0, -3.74, 1.6]],
                     [15, [-5.84, -0.5, -3.24, 2.1]], [31, [-4.84, 0.5, -4.24, 1.1]],
                     [32, [-5.44, -0.1, -3.64, 1.7]], [0, [-15.84, -10.5, 13.0, 14.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-1-gate-edge-half-on-act-edge-sd-0.85',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [[-0.85, 0.0], [2.5, 0.0], [2.5, 4.0], [0.0, 4.0], [0.0, 2.0], [-0.85, 2.0]]],
                     [14, [-1.35, -0.5, 3.0, 4.5]], [12, [0.0, -0.5, 0.5, 4.5]], [11, [-5.35, 0.0, -3.75, 1.6]],
                     [15, [-5.85, -0.5, -3.25, 2.1]], [31, [-4.85, 0.5, -4.25, 1.1]],
                     [32, [-5.45, -0.1, -3.65, 1.7]], [0, [-15.85, -10.5, 13.0, 14.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-2-45-degree-gate-across-act-corner',
          'raises': False,
          'rule': '3.PL1.O',
          'shapes': [[11, [0.0, 0.0, 4.0, 4.0]], [14, [-0.5, -0.5, 4.5, 4.5]],
                     [12, [[1.0, -1.0], [1.5, -1.5], [5.5, 2.5], [5.0, 3.0]]], [11, [-4.0, 0.0, -2.4, 1.6]],
                     [15, [-4.5, -0.5, -1.9, 2.1]], [31, [-3.5, 0.5, -2.9, 1.1]], [32, [-4.1, -0.1, -2.3, 1.7]],
                     [0, [-14.5, -11.5, 15.5, 14.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-3-act-in-concave-corner-diag-0.30',
          'raises': False,
          'rule': '5.NSD.E',
          'shapes': [[14, [[0.0, 0.0], [20.0, 0.0], [20.0, 10.0], [10.0, 10.0], [10.0, 20.0], [0.0, 20.0]]],
                     [11, [9.19, 9.19, 9.79, 9.79]], [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]],
                     [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 30.0, 30.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-3-act-in-concave-corner-diag-0.45',
          'raises': False,
          'rule': '5.NSD.E',
          'shapes': [[14, [[0.0, 0.0], [20.0, 0.0], [20.0, 10.0], [10.0, 10.0], [10.0, 20.0], [0.0, 20.0]]],
                     [11, [9.08, 9.08, 9.68, 9.68]], [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]],
                     [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 30.0, 30.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-3-act-in-concave-corner-diag-0.30',
          'raises': False,
          'rule': '6.PSD.E',
          'shapes': [[15, [[0.0, 0.0], [20.0, 0.0], [20.0, 10.0], [10.0, 10.0], [10.0, 20.0], [0.0, 20.0]]],
                     [11, [9.19, 9.19, 9.79, 9.79]], [11, [-6.0, 0.0, -4.4, 1.6]], [14, [-6.5, -0.5, -3.9, 2.1]],
                     [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 30.0, 30.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-4-u-poly-arm-abuts-act-from-outside',
          'raises': False,
          'rule': '3.PL1.O',
          'shapes': [[11, [0.0, 0.0, 4.0, 2.0]], [14, [-0.5, -0.5, 4.5, 2.5]], [12, [1.5, -0.6, 2.0, 3.1]],
                     [12, [1.5, 2.5, 4.6, 3.1]], [12, [4.0, 0.5, 4.6, 3.1]], [11, [-4.0, 0.0, -2.4, 1.6]],
                     [15, [-4.5, -0.5, -1.9, 2.1]], [31, [-3.5, 0.5, -2.9, 1.1]], [32, [-4.1, -0.1, -2.3, 1.7]],
                     [0, [-14.5, -10.6, 14.6, 13.1]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-4-u-poly-arm-0.01-from-act',
          'raises': False,
          'rule': '3.PL1.O',
          'shapes': [[11, [0.0, 0.0, 4.0, 2.0]], [14, [-0.5, -0.5, 4.5, 2.5]], [12, [1.5, -0.6, 2.0, 3.1]],
                     [12, [1.5, 2.5, 4.61, 3.1]], [12, [4.01, 0.5, 4.61, 3.1]], [11, [-4.0, 0.0, -2.4, 1.6]],
                     [15, [-4.5, -0.5, -1.9, 2.1]], [31, [-3.5, 0.5, -2.9, 1.1]], [32, [-4.1, -0.1, -2.3, 1.7]],
                     [0, [-14.5, -10.6, 14.61, 13.1]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-5-L-gate-arms-60',
          'raises': False,
          'rule': '3.PL1.W2',
          'shapes': [[11, [-5.0, -5.0, 205.0, 205.0]], [14, [-5.5, -5.5, 205.5, 205.5]],
                     [12, [[0.0, 0.0], [200.0, 0.0], [200.0, 60.0], [60.0, 60.0], [60.0, 200.0], [0.0, 200.0]]],
                     [11, [-10.0, 0.0, -8.4, 1.6]], [15, [-10.5, -0.5, -7.9, 2.1]], [31, [-9.5, 0.5, -8.9, 1.1]],
                     [32, [-10.1, -0.1, -8.3, 1.7]], [0, [-20.5, -15.5, 215.5, 215.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-5-45-gate-length-99.9990',
          'raises': False,
          'rule': '3.PL1.W2',
          'shapes': [[11, [-5.0, -75.71, 275.71, 205.0]], [14, [-5.5, -76.21, 276.21, 205.5]],
                     [12, [[0.0, 0.0], [70.71, -70.71], [270.71, 129.29], [200.0, 200.0]]],
                     [11, [-10.0, -70.71, -8.4, -69.11]], [15, [-10.5, -71.21, -7.9, -68.61]],
                     [31, [-9.5, -70.21, -8.9, -69.61]], [32, [-10.1, -70.81, -8.3, -69.01]],
                     [0, [-20.5, -86.21, 286.21, 215.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-5-45-gate-length-100.0132',
          'raises': False,
          'rule': '3.PL1.W2',
          'shapes': [[11, [-5.0, -75.72, 275.72, 205.0]], [14, [-5.5, -76.22, 276.22, 205.5]],
                     [12, [[0.0, 0.0], [70.72, -70.72], [270.72, 129.28], [200.0, 200.0]]],
                     [11, [-10.0, -70.72, -8.4, -69.12]], [15, [-10.5, -71.22, -7.9, -68.62]],
                     [31, [-9.5, -70.22, -8.9, -69.62]], [32, [-10.1, -70.82, -8.3, -69.02]],
                     [0, [-20.5, -86.22, 286.22, 215.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-5-45-drain-edge-99.9990',
          'raises': False,
          'rule': '2.ACT.W2',
          'shapes': [[11, [[0.0, 0.0], [6.0, 0.0], [76.71, 70.71], [76.71, 74.71], [0.0, 74.71]]],
                     [14, [-0.5, -0.5, 77.21, 75.21]], [12, [2.0, -0.5, 2.5, 75.21]], [11, [-4.0, 0.0, -2.4, 1.6]],
                     [15, [-4.5, -0.5, -1.9, 2.1]], [31, [-3.5, 0.5, -2.9, 1.1]], [32, [-4.1, -0.1, -2.3, 1.7]],
                     [0, [-14.5, -10.5, 87.21, 85.21]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-5-45-drain-edge-100.0132',
          'raises': False,
          'rule': '2.ACT.W2',
          'shapes': [[11, [[0.0, 0.0], [6.0, 0.0], [76.72, 70.72], [76.72, 74.72], [0.0, 74.72]]],
                     [14, [-0.5, -0.5, 77.22, 75.22]], [12, [2.0, -0.5, 2.5, 75.22]], [11, [-4.0, 0.0, -2.4, 1.6]],
                     [15, [-4.5, -0.5, -1.9, 2.1]], [31, [-3.5, 0.5, -2.9, 1.1]], [32, [-4.1, -0.1, -2.3, 1.7]],
                     [0, [-14.5, -10.5, 87.22, 85.22]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-6-poly-ends-inside-act-0.1-act-0.3-away',
          'raises': False,
          'rule': '3.PL1.S3',
          'shapes': [[11, [0.0, 0.0, 4.0, 4.0]], [14, [-0.5, -0.5, 4.5, 4.5]], [12, [-3.0, 1.5, 3.9, 2.5]],
                     [11, [4.3, 0.0, 6.3, 4.0]], [14, [3.8, -0.5, 6.8, 4.5]], [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]], [31, [-7.5, 0.5, -6.9, 1.1]], [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -10.5, 16.8, 14.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b3-6-field-poly-ends-inside-contact-0.5-from-contact',
          'raises': False,
          'rule': '7.CONT.S4',
          'shapes': [[11, [0.0, 0.0, 3.0, 2.0]], [31, [0.7, 0.7, 1.3, 1.3]], [12, [-4.0, 0.85, 1.2, 1.15]],
                     [31, [1.7, 0.7, 2.3, 1.3]], [11, [-8.0, 0.0, -6.4, 1.6]], [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]], [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -10.5, 13.0, 12.1]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-space-region-act-vertex-touch',
          'raises': False,
          'rule': '3.PL1.S1',
          'shapes': [[12, [0.0, 0.0, 1.0, 10.0]], [12, [1.59, 0.0, 2.59, 10.0]],
                     [11, [[1.0, 10.0], [2.0, 11.0], [1.0, 12.0], [0.0, 11.0]]], [11, [-6.0, 0.0, -4.4, 1.6]],
                     [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 12.59, 22.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-nsd-act-vertex-touch',
          'raises': False,
          'rule': '5.NSD.bad1',
          'shapes': [[14, [0.0, 0.0, 2.0, 2.0]], [11, [[2.0, 2.0], [3.0, 3.0], [2.0, 4.0], [1.0, 3.0]]],
                     [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]], [0, [-16.5, -10.5, 13.0, 14.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-poly2-poly1-vertex-touch',
          'raises': False,
          'rule': '7.CONT.S8',
          'shapes': [[13, [0.0, 0.0, 3.0, 3.0]], [31, [2.0, 2.0, 2.6, 2.6]],
                     [12, [[3.0, 3.0], [4.0, 4.0], [3.0, 5.0], [2.0, 4.0]]], [11, [-6.0, 0.0, -4.4, 1.6]],
                     [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 14.0, 15.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-space-region-act-gap-0.01',
          'raises': False,
          'rule': '3.PL1.S1',
          'shapes': [[12, [0.0, 0.0, 1.0, 10.0]], [12, [1.59, 0.0, 2.59, 10.0]],
                     [11, [[1.0, 10.01], [2.0, 11.01], [1.0, 12.01], [0.0, 11.01]]], [11, [-6.0, 0.0, -4.4, 1.6]],
                     [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 12.59, 22.01]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-nsd-act-gap-0.01',
          'raises': False,
          'rule': '5.NSD.bad1',
          'shapes': [[14, [0.0, 0.0, 2.0, 2.0]], [11, [[2.0, 2.01], [3.0, 3.01], [2.0, 4.01], [1.0, 3.01]]],
                     [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]], [0, [-16.5, -10.5, 13.0, 14.01]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b3-7-poly2-poly1-gap-0.01',
          'raises': False,
          'rule': '7.CONT.S8',
          'shapes': [[13, [0.0, 0.0, 3.0, 3.0]], [31, [2.0, 2.0, 2.6, 2.6]],
                     [12, [[3.0, 3.01], [4.0, 4.01], [3.0, 5.01], [2.0, 4.01]]], [11, [-6.0, 0.0, -4.4, 1.6]],
                     [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]], [32, [-6.1, -0.1, -4.3, 1.7]],
                     [0, [-16.5, -10.5, 14.0, 15.01]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-i1-field-poly-vertex-touch-singular',
          'raises': False,
          'rule': '3.PL1.S1',
          'shapes': [[12, [0.0, 0.0, 0.6, 5.0]], [12, [0.6, 5.0, 1.2, 10.0]], [11, [-10.0, -10.0, -8.4, -8.4]],
                     [15, [-10.5, -10.5, -7.9, -7.9]], [31, [-9.5, -9.5, -8.9, -8.9]],
                     [32, [-10.1, -10.1, -8.3, -8.3]], [0, [-20.5, -20.5, 11.2, 20.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m1-contact-on-pgate-0.3-from-abutting-ngate',
          'raises': False,
          'rule': '7.CONT.S3',
          'shapes': [[11, [0.0, 0.0, 10.0, 4.0]], [14, [-1.0, -1.0, 5.0, 5.0]], [15, [5.0, -1.0, 11.0, 5.0]],
                     [2, [5.0, -3.0, 14.0, 7.0]], [12, [-1.0, 1.5, 11.0, 2.5]], [31, [5.3, 1.7, 5.9, 2.3]],
                     [32, [4.7, 1.1, 6.5, 2.9]], [11, [-5.0, 0.0, -3.4, 1.6]], [15, [-5.5, -0.5, -2.9, 2.1]],
                     [31, [-4.5, 0.5, -3.9, 1.1]], [32, [-5.1, -0.1, -3.3, 1.7]],
                     [0, [-15.5, -13.0, 24.0, 17.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'r3-m2-L-act-upper-source-3.00-lower-flush',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [[0.0, 0.0], [5.0, 0.0], [5.0, 8.0], [-3.0, 8.0], [-3.0, 4.0], [0.0, 4.0]]],
                     [14, [-4.0, -1.0, 6.0, 9.0]], [12, [0.0, -1.0, 0.6, 9.0]], [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]], [31, [-7.5, 0.5, -6.9, 1.1]], [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -11.0, 16.0, 19.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m2-L-act-upper-source-0.84-lower-flush',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [[0.0, 0.0], [5.0, 0.0], [5.0, 8.0], [-0.84, 8.0], [-0.84, 4.0], [0.0, 4.0]]],
                     [14, [-4.0, -1.0, 6.0, 9.0]], [12, [0.0, -1.0, 0.6, 9.0]], [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]], [31, [-7.5, 0.5, -6.9, 1.1]], [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -11.0, 16.0, 19.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m2-L-act-upper-source-0.50-lower-flush',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [[0.0, 0.0], [5.0, 0.0], [5.0, 8.0], [-0.5, 8.0], [-0.5, 4.0], [0.0, 4.0]]],
                     [14, [-4.0, -1.0, 6.0, 9.0]], [12, [0.0, -1.0, 0.6, 9.0]], [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]], [31, [-7.5, 0.5, -6.9, 1.1]], [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -11.0, 16.0, 19.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'r3-m3-45-degree-band-gate-0.6',
          'raises': False,
          'rule': '3.PL1.W2',
          'shapes': [[11, [0.0, 0.0, 10.0, 4.0]], [14, [-1.0, -1.0, 11.0, 5.0]],
                     [12, [[2.0, -1.0], [2.85, -1.0], [8.85, 5.0], [8.0, 5.0]]], [11, [-5.0, 0.0, -3.4, 1.6]],
                     [15, [-5.5, -0.5, -2.9, 2.1]], [31, [-4.5, 0.5, -3.9, 1.1]], [32, [-5.1, -0.1, -3.3, 1.7]],
                     [0, [-15.5, -11.0, 21.0, 15.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m3-45-degree-band-gate-0.6',
          'raises': False,
          'rule': '3.PL1.O',
          'shapes': [[11, [0.0, 0.0, 10.0, 4.0]], [14, [-1.0, -1.0, 11.0, 5.0]],
                     [12, [[2.0, -1.0], [2.85, -1.0], [8.85, 5.0], [8.0, 5.0]]], [11, [-5.0, 0.0, -3.4, 1.6]],
                     [15, [-5.5, -0.5, -2.9, 2.1]], [31, [-4.5, 0.5, -3.9, 1.1]], [32, [-5.1, -0.1, -3.3, 1.7]],
                     [0, [-15.5, -11.0, 21.0, 15.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'r3-m3-45-degree-band-gate-0.6',
          'raises': False,
          'rule': '2.ACT.E1',
          'shapes': [[11, [0.0, 0.0, 10.0, 4.0]], [14, [-1.0, -1.0, 11.0, 5.0]],
                     [12, [[2.0, -1.0], [2.85, -1.0], [8.85, 5.0], [8.0, 5.0]]], [11, [-5.0, 0.0, -3.4, 1.6]],
                     [15, [-5.5, -0.5, -2.9, 2.1]], [31, [-4.5, 0.5, -3.9, 1.1]], [32, [-5.1, -0.1, -3.3, 1.7]],
                     [0, [-15.5, -11.0, 21.0, 15.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'r3-m3-bent-gate-arms-0.6',
          'raises': False,
          'rule': '3.PL1.W2',
          'shapes': [[11, [0.0, 0.0, 10.0, 10.0]], [14, [-1.0, -1.0, 11.0, 11.0]],
                     [12, [[3.0, -1.0], [3.6, -1.0], [3.6, 6.0], [11.0, 6.0], [11.0, 6.6], [3.0, 6.6]]],
                     [11, [-5.0, 0.0, -3.4, 1.6]], [15, [-5.5, -0.5, -2.9, 2.1]], [31, [-4.5, 0.5, -3.9, 1.1]],
                     [32, [-5.1, -0.1, -3.3, 1.7]], [0, [-15.5, -11.0, 21.0, 21.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m4-contact-poly1-poly2-overlap-vertex-touch',
          'raises': False,
          'rule': '7.CONT.E4',
          'shapes': [[13, [0.0, 0.0, 4.0, 4.0]], [12, [0.9, 0.9, 3.0, 3.0]], [31, [0.3, 0.3, 0.9, 0.9]],
                     [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]], [0, [-16.5, -10.5, 14.0, 14.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m4-contact-poly1-poly2-overlap-gap-0.01',
          'raises': False,
          'rule': '7.CONT.E4',
          'shapes': [[13, [0.0, 0.0, 4.0, 4.0]], [12, [0.91, 0.91, 3.0, 3.0]], [31, [0.3, 0.3, 0.9, 0.9]],
                     [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]], [0, [-16.5, -10.5, 14.0, 14.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'r3-m4-psd-act-vertex-touch',
          'raises': False,
          'rule': '6.PSD.bad1',
          'shapes': [[15, [0.0, 0.0, 2.0, 2.0]], [11, [[2.0, 2.0], [3.0, 3.0], [2.0, 4.0], [1.0, 3.0]]],
                     [11, [-6.0, 0.0, -4.4, 1.6]], [15, [-6.5, -0.5, -3.9, 2.1]], [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]], [0, [-16.5, -10.5, 13.0, 14.0]]]}]
    ):
        emit(c10['rule'], c10['label'], c10['shapes'], c10['fail'], c10['hierarchy'], c10['dbu'], c10['raises'])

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

    # ---- Batch 2 of the unported DRC deck rules (SPEC 0021, batch 2): well, tap and poly-antenna rules. The 56 C1a
    # fixtures Calibre judged on 2026-11-28 (golden/drc-fixtures-20261128h), moved from drc_cases_pending_c1a.py
    # when drc_ports.py ported 1.NWL.S.1/S.2/bad2, 1.PWL.bad1/bad2, 2.ACT.E4/E5 and 3.PL1.ANT. The code is that
    # file's helpers and the sections of these rules, in their order, with names changed for this file's rules
    # (no import: floor(v*100+1e-6)/100 is (v*100+1e-6)//1/100, the same float), so every case_sha256 is the one
    # Calibre read. Every fixture gets the CHIPBOUNDARY frame 10 um around its shapes, as Calibre ran it.
    # The 2.ACT.T1/T2 fixtures stay pending (SIZE ... INSIDE OF ... STEP, SPEC 0021, batch 2).
    def c1a_wells():
        CB, KEY, NW, PW, ACT, P1, P2, NSD, PSD = 0, 1, 2, 3, 11, 12, 13, 14, 15
        CONT, M1, RES, CAP, BJT, DIODE, LVSD = 31, 32, 51, 53, 56, 57, 60

        def r(v):
            return round(v+0.0, 3)+0.0

        def snap(v):
            """Round down to the 0.01 um grid (centres of odd widths such as 100.01)."""
            return (v*100+1e-6)//1/100

        def R(layer, x1, y1, x2, y2):
            return [layer, [r(x1), r(y1), r(x2), r(y2)]]

        def cont(x, y, metal=True):
            """0.6 um contact with lower-left (x, y) and MET1 enclosing it by 0.6."""
            shapes = [R(CONT, x, y, x+.6, y+.6)]
            if metal:
                shapes.append(R(M1, x-.6, y-.6, x+1.2, y+1.2))
            return shapes

        def sides(value):
            return tuple(value) if isinstance(value, (tuple, list)) else (value,)*4

        def tap(kind, x, y, w=1.6, h=1.6, imp=.5, contacted=True, cx=None, cy=None):
            """ACT (x..x+w, y..y+h) with NSD ('n') or PSD ('p'); imp = margin or (l, b, r, t)."""
            il, ib, ir, it = sides(imp)
            shapes = [R(ACT, x, y, x+w, y+h), R(NSD if kind == 'n' else PSD, x-il, y-ib, x+w+ir, y+h+it)]
            if contacted:
                shapes += cont(x+w/2-.3 if cx is None else cx, y+h/2-.3 if cy is None else cy)
            return shapes

        def mos(kind, x, y, W=2.0, L=.5, sdl=2.0, sdr=2.0, endcap=.5, pad='top', pad_gap=1.1,
                pad_dx=0., imp=.5, cl=True, cr=True, implant=True):
            """Transistor, ACT lower-left (x, y), vertical gate. Source/drain contacts sit 0.5
            inside the outer ACT edges. pad='top'/'bottom' adds a contacted 1.6-wide poly pad
            pad_gap away from the ACT; `endcap` is the opposite gate end-cap."""
            xg, yt = x+sdl, y+W
            xr = xg+L+sdr
            shapes = [R(ACT, x, y, xr, yt)]
            if implant:
                il, ib, ir, it = sides(imp)
                shapes.append(R(NSD if kind == 'n' else PSD, x-il, y-ib, xr+ir, yt+it))
            cy = snap(y+W/2-.3)
            if cl:
                shapes += cont(x+.5, cy)
            if cr:
                shapes += cont(xr-1.1, cy)
            xc = snap(xg+L/2+pad_dx)
            reach = max(pad_gap, 1.1)+1.6
            if pad == 'top':
                shapes.append(R(P1, xg, y-endcap, xg+L, yt+pad_gap))
                shapes.append(R(P1, xc-.8, yt+pad_gap, xc+.8, yt+reach))
                shapes += cont(xc-.3, yt+reach-1.1)
            elif pad == 'bottom':
                shapes.append(R(P1, xg, y-pad_gap, xg+L, yt+endcap))
                shapes.append(R(P1, xc-.8, y-reach, xc+.8, y-pad_gap))
                shapes += cont(xc-.3, y-reach+.5)
            else:
                shapes.append(R(P1, xg, y-endcap, xg+L, yt+endcap))
            return shapes

        def act_right(sdl=2.0, L=.5, sdr=2.0, x=0.):
            return x+sdl+L+sdr

        def nmos_cell(x=0., y=0., W=2.0, ptap=True, **kw):
            """NMOS plus a contacted PTAP 2.4 um to its left (both in the substrate PWELL)."""
            shapes = mos('n', x, y, W=W, **kw)
            if ptap:
                shapes += tap('p', x-4.0, snap(y+W/2-.8))
            return shapes

        def pmos_cell(x=0., y=0., W=2.0, ntap=True, outer_ptap=True, margin=2.0, **kw):
            """PMOS + contacted NTAP in one NWELL (margin 2.0) + PTAP outside the NWELL."""
            xr = act_right(kw.get('sdl', 2.0), kw.get('L', .5), kw.get('sdr', 2.0), x)
            shapes = mos('p', x, y, W=W, **kw)
            if ntap:
                shapes += tap('n', x-4.0, snap(y+W/2-.8))
            shapes.append(R(NW, x-6.0, y-margin, xr+margin, y+W+margin))
            if outer_ptap:
                shapes += tap('p', x-9.6, snap(y+W/2-.8))
            return shapes

        def nwell_with_tap(x1, y1, x2, y2, tx, ty):
            return [R(NW, x1, y1, x2, y2)]+tap('n', tx, ty)

        def nwell_ring(x, y, size=20., bar=4.):
            """Closed NWELL ring (4 rectangles) with a contacted NTAP in the bottom bar."""
            return [R(NW, x, y, x+size, y+bar), R(NW, x, y+size-bar, x+size, y+size),
                    R(NW, x, y+bar, x+bar, y+size-bar), R(NW, x+size-bar, y+bar, x+size, y+size-bar)
                    ]+tap('n', x+size/2-.8, y+bar/2-.8)

        def c1a(rule, label, shapes, fail, why, hierarchy=False, uncertain=False):
            xs = [v for layer, s in shapes for v in ([p[0] for p in s] if isinstance(s[0], list) else [s[0], s[2]])]
            ys = [v for layer, s in shapes for v in ([p[1] for p in s] if isinstance(s[0], list) else [s[1], s[3]])]
            frame = R(CB, min(xs)-10, min(ys)-10, max(xs)+10, max(ys)+10)
            emit(rule, label, shapes+[frame], fail, hierarchy)

        # ---------------- 1.NWL.S.1 / 1.NWL.S.2 : NWELL space by potential -------------
        def nwell_pair(g, net, res=False):
            """Two 6-wide NWELLs gap g, one NTAP each. net: 'same' (MET1 strap), 'diff', 'none' (no taps)."""
            h = 20 if res else 8
            ty = 17 if res else 3.2
            b = 6+g
            shapes = [R(NW, 0, 0, 6, h), R(NW, b, 0, b+6, h)]+tap('p', -4.0, ty)
            if net != 'none':
                shapes += tap('n', 2.2, ty)+tap('n', b+2.2, ty)
            if net == 'same':
                shapes.append(R(M1, 2.1, ty-.1, b+3.9, ty+1.7))
            if res:
                shapes += [R(RES, -.5, 4, 6.5, 16), R(RES, b-.5, 4, b+6.5, 16)]
            return shapes
        S1 = 'EXT NWELL < 1.25 CONNECTED: same-net NWELLs (NTAPs strapped by MET1; SCONNECT NTAP NWELL BY CONT) gap '
        for g, fail in [(1.24, True), (1.25, False), (1.26, False)]:
            c1a('1.NWL.S.1', f'same-net-gap-{g:.2f}', nwell_pair(g, 'same'), fail, S1+f'{g}')
        c1a('1.NWL.S.1', 'same-net-gap-1.24-child-rotated', nwell_pair(1.24, 'same'), True, S1+'1.24', hierarchy=True)
        c1a('1.NWL.S.1', 'different-net-gap-1.24', nwell_pair(1.24, 'diff'), False,
             'separate MET1 per NTAP -> different nets; S.1 is CONNECTED only (S.2 fires instead)')
        c1a('1.NWL.S.1', 'untapped-gap-1.24', nwell_pair(1.24, 'none'), False,
             'untapped NWELLs are separate nets (assumed), so CONNECTED does not apply', uncertain=True)
        S2 = 'EXT NWELL < 4 NOT CONNECTED: different-net NWELLs (separate MET1 per NTAP) gap '
        for g, fail in [(3.99, True), (4.0, False), (4.01, False)]:
            c1a('1.NWL.S.2', f'different-net-gap-{g:.2f}', nwell_pair(g, 'diff'), fail, S2+f'{g}')
        c1a('1.NWL.S.2', 'different-net-gap-3.99-child-rotated', nwell_pair(3.99, 'diff'), True, S2+'3.99', hierarchy=True)
        c1a('1.NWL.S.2', 'same-net-gap-3.99', nwell_pair(3.99, 'same'), False,
             'NOT CONNECTED excludes same-net NWELLs; gap 3.99 >= 1.25 so S.1 is also clean')
        c1a('1.NWL.S.2', 'same-net-gap-1.25', nwell_pair(1.25, 'same'), False,
             'same-potential NWELLs at the S.1 minimum do not trigger the 4 um rule')
        c1a('1.NWL.S.2', 'untapped-gap-3.99', nwell_pair(3.99, 'none'), True,
             'untapped NWELL polygons are assumed to be distinct nets -> NOT CONNECTED < 4 fires', uncertain=True)
        RN = 'second statement OneSpace_check RESNW 4 (RESNW = NWELL AND RES); NWELLs strapped to one net so the first statement is silent; gap '
        for g, fail in [(3.99, True), (4.0, False)]:
            c1a('1.NWL.S.2', f'nwell-resistors-same-net-gap-{g:.2f}', nwell_pair(g, 'same', res=True), fail, RN+f'{g}')

        # ---------------- 1.NWL.bad2 : PACT without poly inside NWELL -----------------
        def nwell_island(px, marker=None):
            shapes = nwell_with_tap(0, 0, 10, 6, 1.5, 2.2)+tap('p', -4.0, 2.2)+tap('p', px, 2.2)
            if marker:
                shapes.append(R(marker, px-1, 1.2, px+2.6, 4.8))
            return shapes
        B2 = 'AND NWELL ((PACT NOT INTERACT POLY1) NOT BJT NOT DIODE): '
        c1a('1.NWL.bad2', 'p-plus-island-in-nwell', nwell_island(6.0), True, B2+'contacted P+ ACT (no poly) fully inside NWELL')
        c1a('1.NWL.bad2', 'p-plus-island-straddles-nwell-edge', nwell_island(9.2), True, B2+'P+ ACT half inside NWELL (x 9.2..10.8, edge 10)')
        c1a('1.NWL.bad2', 'p-plus-island-touches-nwell-from-outside', nwell_island(10.0), False, B2+'P+ ACT abuts NWELL from outside: AND area is zero')
        c1a('1.NWL.bad2', 'p-plus-island-under-diode', nwell_island(6.0, DIODE), False, B2+'DIODE marker removes the P+ ACT')
        c1a('1.NWL.bad2', 'p-plus-island-under-bjt', nwell_island(6.0, BJT), False, B2+'BJT marker removes the P+ ACT')
        c1a('1.NWL.bad2', 'pmos-in-nwell', pmos_cell(), False, B2+'PMOS ACT interacts POLY1, so it is not a P+ island')
        c1a('1.NWL.bad2', 'p-plus-island-in-nwell-child-rotated', nwell_island(6.0), True, B2+'as p-plus-island-in-nwell', hierarchy=True)

        # ---------------- 1.PWL.bad1 : PWELL must have a contacted PTAP ----------------
        PB1 = 'NOT INTERACT (PWELL NOT BJT-without-PNP NOT DIODE) (PTAP INTERACT CONT); PWELL = BULK NOT NWELL: '
        c1a('1.PWL.bad1', 'contacted-ptap', nmos_cell(), False, PB1+'substrate PWELL holds a contacted PTAP')
        c1a('1.PWL.bad1', 'uncontacted-ptap', mos('n', 0, 0)+tap('p', -4.0, .2, contacted=False), True, PB1+'PTAP without CONT does not count')
        c1a('1.PWL.bad1', 'no-ptap', mos('n', 0, 0), True, PB1+'NMOS only, no PTAP')
        c1a('1.PWL.bad1', 'ptap-inside-nwell-does-not-count',
             nwell_with_tap(0, 0, 10, 6, 1.5, 2.2)+tap('p', 6.0, 2.2), True, PB1+'P+ tap inside NWELL is not PTAP (PACT NOT NWELL)')
        ring = nwell_ring(0, 0)+tap('p', -4.0, 9.2)
        c1a('1.PWL.bad1', 'isolated-island-without-tap', ring, True, PB1+'NWELL ring cuts a 12x12 PWELL island with no tap; outer PWELL is tapped')
        c1a('1.PWL.bad1', 'isolated-island-with-nmos-no-tap', ring+mos('n', 5.75, 9.0), True, PB1+'island holds an NMOS but no tap')
        c1a('1.PWL.bad1', 'isolated-island-with-tap', ring+tap('p', 9.2, 9.2), False, PB1+'both PWELL pieces tapped')
        c1a('1.PWL.bad1', 'isolated-island-under-diode', ring+[R(DIODE, 4, 4, 16, 16)], False, PB1+'DIODE exactly covers the untapped island')
        c1a('1.PWL.bad1', 'isolated-island-under-bjt', ring+[R(BJT, 4, 4, 16, 16)], False,
             PB1+'BJT without PNP emitter exactly covers the untapped island', uncertain=True)

        # ---------------- 1.PWL.bad2 : NACT without poly in PWELL ---------------------
        def n_island(marker=None):
            shapes = tap('p', -4.0, 0)+tap('n', 2.0, 0)
            if marker:
                shapes.append(R(marker, 1.0, -1.0, 4.6, 2.6))
            return shapes
        PB2 = 'AND (PWELL NOT BJT NOT DIODE) (NACT NOT INTERACT POLY1): '
        c1a('1.PWL.bad2', 'n-plus-island-in-pwell', n_island(), True, PB2+'contacted N+ ACT outside any NWELL')
        c1a('1.PWL.bad2', 'n-plus-island-under-diode', n_island(DIODE), False, PB2+'DIODE marker removes it')
        c1a('1.PWL.bad2', 'n-plus-island-under-bjt', n_island(BJT), False, PB2+'BJT marker removes it')
        c1a('1.PWL.bad2', 'nmos', nmos_cell(), False, PB2+'NMOS ACT interacts POLY1')
        c1a('1.PWL.bad2', 'ntap-in-nwell', nwell_with_tap(0, 0, 6, 6, 2.2, 2.2)+tap('p', -4.0, 2.2), False, PB2+'NTAP inside NWELL')
        c1a('1.PWL.bad2', 'ntap-straddles-nwell-edge', [R(NW, 0, 0, 6, 6)]+tap('n', 5.2, 2.2)+tap('p', -4.0, 2.2), True,
             PB2+'N+ ACT x 5.2..6.8 with NWELL edge at 6: outside part is in PWELL')
        c1a('1.PWL.bad2', 'n-plus-island-child-rotated', n_island(), True, PB2+'as n-plus-island-in-pwell', hierarchy=True)

        # ---------------- 2.ACT.E4 : PWELL enclosure of NMOS 1.4 ----------------------
        def nmos_nwell(d):
            x = 4.5+d
            return nmos_cell()+nwell_with_tap(x, -3, x+6, 5, max(x+2.2, 6.5), .2)
        E4 = 'ENC NMOS PWELL < 1.4; PWELL edge is the NWELL edge; NMOS ACT right edge to NWELL = '
        for d, fail in [(1.39, True), (1.4, False), (1.41, False)]:
            c1a('2.ACT.E4', f'nwell-at-{d:.2f}', nmos_nwell(d), fail, E4+f'{d}')
        c1a('2.ACT.E4', 'nwell-at-1.39-child-rotated', nmos_nwell(1.39), True, E4+'1.39', hierarchy=True)
        c1a('2.ACT.E4', 'nwell-overlaps-nmos', nmos_nwell(-1.0), True, E4+'-1.0 (NWELL covers the drain)')
        c1a('2.ACT.E4', 'drawn-pwell-1.0-merges-with-psub', nmos_cell()+[R(PW, -1, -1, 5.5, 3)], False,
             'PWELL = PWELLi OR PSUB: a tight drawn PWELL merges with the substrate, so enclosure is set by the extent')

        # ---------------- 2.ACT.E5 : PWELL enclosure of PTAP 0.5 ----------------------
        def ptap_nwell(d):
            x = 1.6+d
            return tap('p', 0, 0)+nwell_with_tap(x, -3, x+6, 4.6, x+2.2, 0)
        E5 = 'ENC PTAP PWELL < 0.5; PTAP ACT right edge to NWELL = '
        for d, fail in [(.49, True), (.5, False), (.51, False)]:
            c1a('2.ACT.E5', f'nwell-at-{d:.2f}', ptap_nwell(d), fail, E5+f'{d}')
        c1a('2.ACT.E5', 'nwell-at-0.49-child-rotated', ptap_nwell(.49), True, E5+'0.49', hierarchy=True)

        # ---------------- 3.PL1.ANT : poly area / gate area <= 200 --------------------
        def ant(kind, h, endcap=.5, x=0.):
            """W=2, L=0.5 gate (area 1.0) + 5-wide poly plate of height h: poly area 0.5*(3.0+endcap) + 5h."""
            shapes = mos(kind, x, 0, pad=None, endcap=endcap)
            shapes = [s for s in shapes if s[0] != P1]
            shapes += [R(P1, x+2.0, -endcap, x+2.5, 3.0), R(P1, x-.25, 3.0, x+4.75, 3.0+h)]+cont(x+1.95, 3.0+h-1.1)
            if kind == 'n':
                shapes += tap('p', x-4.0, .2)
            else:
                shapes += [R(NW, x-6, -2, x+6.5, 3.5)]+tap('n', x-4.0, .2)+tap('p', x-9.6, .2)
            return shapes
        PA = 'NET AREA RATIO NAREA/PAREA (whole poly on the net) over NGATE/PGATE (1.0 um2) > 200: ratio '
        c1a('3.PL1.ANT', 'nmos-ratio-199.90', ant('n', 39.63), False, PA+'(1.75+198.15)/1 = 199.90')
        c1a('3.PL1.ANT', 'nmos-ratio-200.00', ant('n', 39.65), False, PA+'(1.75+198.25)/1 = 200.00')
        c1a('3.PL1.ANT', 'nmos-ratio-200.01', ant('n', 39.65, endcap=.52), True, PA+'(1.76+198.25)/1 = 200.01')
        c1a('3.PL1.ANT', 'nmos-ratio-300', ant('n', 59.65), True, PA+'(1.75+298.25)/1 = 300')
        c1a('3.PL1.ANT', 'pmos-ratio-200.00', ant('p', 39.65), False, PA+'200.00')
        c1a('3.PL1.ANT', 'pmos-ratio-200.01', ant('p', 39.65, endcap=.52), True, PA+'200.01')
        c1a('3.PL1.ANT', 'nmos-ratio-200.01-child-rotated', ant('n', 39.65, endcap=.52), True, PA+'200.01', hierarchy=True)
        shared = ant('n', 59.65)+mos('n', 12.0, 0)+[R(M1, 1.35, 3.0+59.65-1.7, 15.15, 3.0+59.65-.1), R(M1, 13.35, 3.0, 15.15, 3.0+59.65-.1)]
        c1a('3.PL1.ANT', 'ratio-300-strapped-to-second-gate', shared, False,
             'the 300 um2 plate is MET1-strapped (CONNECT MET1 NAREA BY CONT) to a second W=2 gate: net ratio ~(300+4.4)/2 ~ 152',
             uncertain=True)

    c1a_wells()

    # ---- Batch 2 C10 fixtures (SPEC 0021, 2026-11-28 C10 run): EXTENT (layers Calibre reads, CHIPBOUNDARY
    # frame), the NWELL ring as the extent, one corner tap for a large substrate, and a MET1 strap that only
    # abuts a tap contact. Golden: golden/drc-fixtures-20261128i, moved unchanged from the pending
    # golden/drc-unported-20261128b. The definitions are the C10 generator's output written out (case_sha256 =
    # the GDS Calibre read; scripts/asic/drc_cases_pending_c10.py keeps the generator). Calibre agreed with
    # every hypothesis here.
    for c10 in (
        [{'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-extent-nmos-at-shape-edge-no-frame',
          'raises': False,
          'rule': '2.ACT.E4',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-extent-nmos-chipboundary-frame',
          'raises': False,
          'rule': '2.ACT.E4',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [0, [-14.5, -10.5, 15.0, 14.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-extent-nmos-far-boxes-undeclared-layer-63',
          'raises': False,
          'rule': '2.ACT.E4',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [63, [-15.5, -11.5, -14.5, -10.5]],
                     [63, [15.0, 14.8, 16.0, 15.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-extent-nmos-far-boxes-unused-deck-layer-42',
          'raises': False,
          'rule': '2.ACT.E4',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [42, [-15.5, -11.5, -14.5, -10.5]],
                     [42, [15.0, 14.8, 16.0, 15.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-extent-ptap-at-shape-edge-no-frame',
          'raises': False,
          'rule': '2.ACT.E5',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [15, [0.0, 0.0, 1.6, 1.6]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-extent-ptap-chipboundary-frame',
          'raises': False,
          'rule': '2.ACT.E5',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [15, [0.0, 0.0, 1.6, 1.6]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [0, [-10.1, -10.1, 11.7, 11.7]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-nwell-ring-is-extent-tap-inside',
          'raises': False,
          'rule': '1.PWL.bad1',
          'shapes': [[2, [0.0, 0.0, 20.0, 4.0]],
                     [2, [0.0, 16.0, 20.0, 20.0]],
                     [2, [0.0, 4.0, 4.0, 16.0]],
                     [2, [16.0, 4.0, 20.0, 16.0]],
                     [11, [9.2, 1.2, 10.8, 2.8]],
                     [14, [8.7, 0.7, 11.3, 3.3]],
                     [31, [9.7, 1.7, 10.3, 2.3]],
                     [32, [9.1, 1.1, 10.9, 2.9]],
                     [11, [9.2, 9.2, 10.8, 10.8]],
                     [15, [8.7, 8.7, 11.3, 11.3]],
                     [31, [9.7, 9.7, 10.3, 10.3]],
                     [32, [9.1, 9.1, 10.9, 10.9]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-single-corner-ptap-large-substrate',
          'raises': False,
          'rule': '1.PWL.bad1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [15, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [150.0, 150.0, 154.5, 152.0]],
                     [14, [149.5, 149.5, 155.0, 152.5]],
                     [31, [150.5, 150.7, 151.1, 151.3]],
                     [32, [149.9, 150.1, 151.7, 151.9]],
                     [31, [153.4, 150.7, 154.0, 151.3]],
                     [32, [152.8, 150.1, 154.6, 151.9]],
                     [12, [152.0, 149.5, 152.5, 153.1]],
                     [12, [151.45, 153.1, 153.05, 154.7]],
                     [31, [151.95, 153.6, 152.55, 154.2]],
                     [32, [151.35, 153.0, 153.15, 154.8]],
                     [0, [-10.0, -10.0, 200.0, 200.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-strap-abuts-contact-gap-1.24',
          'raises': False,
          'rule': '1.NWL.S.1',
          'shapes': [[2, [0.0, 0.0, 6.0, 8.0]],
                     [2, [7.24, 0.0, 13.24, 8.0]],
                     [11, [-4.0, 3.2, -2.4, 4.8]],
                     [15, [-4.5, 2.7, -1.9, 5.3]],
                     [31, [-3.5, 3.7, -2.9, 4.3]],
                     [32, [-4.1, 3.1, -2.3, 4.9]],
                     [11, [2.2, 3.2, 3.8, 4.8]],
                     [14, [1.7, 2.7, 4.3, 5.3]],
                     [31, [2.7, 3.7, 3.3, 4.3]],
                     [32, [2.1, 3.1, 3.9, 4.9]],
                     [11, [9.44, 3.2, 11.04, 4.8]],
                     [14, [8.94, 2.7, 11.54, 5.3]],
                     [31, [9.94, 3.7, 10.54, 4.3]],
                     [32, [2.1, 3.1, 9.94, 4.9]],
                     [0, [-14.5, -10.0, 23.24, 18.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-strap-abuts-contact-gap-1.24',
          'raises': False,
          'rule': '1.NWL.S.2',
          'shapes': [[2, [0.0, 0.0, 6.0, 8.0]],
                     [2, [7.24, 0.0, 13.24, 8.0]],
                     [11, [-4.0, 3.2, -2.4, 4.8]],
                     [15, [-4.5, 2.7, -1.9, 5.3]],
                     [31, [-3.5, 3.7, -2.9, 4.3]],
                     [32, [-4.1, 3.1, -2.3, 4.9]],
                     [11, [2.2, 3.2, 3.8, 4.8]],
                     [14, [1.7, 2.7, 4.3, 5.3]],
                     [31, [2.7, 3.7, 3.3, 4.3]],
                     [32, [2.1, 3.1, 3.9, 4.9]],
                     [11, [9.44, 3.2, 11.04, 4.8]],
                     [14, [8.94, 2.7, 11.54, 5.3]],
                     [31, [9.94, 3.7, 10.54, 4.3]],
                     [32, [2.1, 3.1, 9.94, 4.9]],
                     [0, [-14.5, -10.0, 23.24, 18.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-strap-abuts-contact-gap-3.99',
          'raises': False,
          'rule': '1.NWL.S.2',
          'shapes': [[2, [0.0, 0.0, 6.0, 8.0]],
                     [2, [9.99, 0.0, 15.99, 8.0]],
                     [11, [-4.0, 3.2, -2.4, 4.8]],
                     [15, [-4.5, 2.7, -1.9, 5.3]],
                     [31, [-3.5, 3.7, -2.9, 4.3]],
                     [32, [-4.1, 3.1, -2.3, 4.9]],
                     [11, [2.2, 3.2, 3.8, 4.8]],
                     [14, [1.7, 2.7, 4.3, 5.3]],
                     [31, [2.7, 3.7, 3.3, 4.3]],
                     [32, [2.1, 3.1, 3.9, 4.9]],
                     [11, [12.19, 3.2, 13.79, 4.8]],
                     [14, [11.69, 2.7, 14.29, 5.3]],
                     [31, [12.69, 3.7, 13.29, 4.3]],
                     [32, [2.1, 3.1, 12.69, 4.9]],
                     [0, [-14.5, -10.0, 25.99, 18.0]]]}]
    ):
        emit(c10['rule'], c10['label'], c10['shapes'], c10['fail'], c10['hierarchy'], c10['dbu'], c10['raises'])

    # ---- 2.ACT.T1/T2 (SPEC 0021, batch 2 tap distance): the C1a fixtures (golden/drc-fixtures-20261129a) and
    # the C10 ones (golden/drc-fixtures-20261129b) of the 2026-11-28 batch, moved unchanged from the pending
    # golden. The definitions are the generators' output written out (case_sha256 = the GDS Calibre read;
    # scripts/asic/drc_cases_pending_c1a.py and _c10.py keep the generators). Calibre agreed with every
    # hypothesis here.
    for c10 in (
        [{'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'pmos-at-10.00',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [7.1, 3.0, 11.6, 5.0]],
                     [15, [6.6, 2.5, 12.1, 5.5]],
                     [31, [7.6, 3.7, 8.2, 4.3]],
                     [32, [7.0, 3.1, 8.8, 4.9]],
                     [31, [10.5, 3.7, 11.1, 4.3]],
                     [32, [9.9, 3.1, 11.7, 4.9]],
                     [12, [9.1, 2.5, 9.6, 6.1]],
                     [12, [8.55, 6.1, 10.15, 7.7]],
                     [31, [9.05, 6.6, 9.65, 7.2]],
                     [32, [8.45, 6.0, 10.25, 7.8]],
                     [2, [-2.0, -2.0, 13.6, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 23.6, 20.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'pmos-at-59.99',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [57.09, 3.0, 61.59, 5.0]],
                     [15, [56.59, 2.5, 62.09, 5.5]],
                     [31, [57.59, 3.7, 58.19, 4.3]],
                     [32, [56.99, 3.1, 58.79, 4.9]],
                     [31, [60.49, 3.7, 61.09, 4.3]],
                     [32, [59.89, 3.1, 61.69, 4.9]],
                     [12, [59.09, 2.5, 59.59, 6.1]],
                     [12, [58.54, 6.1, 60.14, 7.7]],
                     [31, [59.04, 6.6, 59.64, 7.2]],
                     [32, [58.44, 6.0, 60.24, 7.8]],
                     [2, [-2.0, -2.0, 63.59, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 73.59, 20.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'pmos-at-60.00',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [57.1, 3.0, 61.6, 5.0]],
                     [15, [56.6, 2.5, 62.1, 5.5]],
                     [31, [57.6, 3.7, 58.2, 4.3]],
                     [32, [57.0, 3.1, 58.8, 4.9]],
                     [31, [60.5, 3.7, 61.1, 4.3]],
                     [32, [59.9, 3.1, 61.7, 4.9]],
                     [12, [59.1, 2.5, 59.6, 6.1]],
                     [12, [58.55, 6.1, 60.15, 7.7]],
                     [31, [59.05, 6.6, 59.65, 7.2]],
                     [32, [58.45, 6.0, 60.25, 7.8]],
                     [2, [-2.0, -2.0, 63.6, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 73.6, 20.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'pmos-at-60.01',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [57.11, 3.0, 61.61, 5.0]],
                     [15, [56.61, 2.5, 62.11, 5.5]],
                     [31, [57.61, 3.7, 58.21, 4.3]],
                     [32, [57.01, 3.1, 58.81, 4.9]],
                     [31, [60.51, 3.7, 61.11, 4.3]],
                     [32, [59.91, 3.1, 61.71, 4.9]],
                     [12, [59.11, 2.5, 59.61, 6.1]],
                     [12, [58.56, 6.1, 60.16, 7.7]],
                     [31, [59.06, 6.6, 59.66, 7.2]],
                     [32, [58.46, 6.0, 60.26, 7.8]],
                     [2, [-2.0, -2.0, 63.61, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 73.61, 20.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'pmos-at-70.00',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [67.1, 3.0, 71.6, 5.0]],
                     [15, [66.6, 2.5, 72.1, 5.5]],
                     [31, [67.6, 3.7, 68.2, 4.3]],
                     [32, [67.0, 3.1, 68.8, 4.9]],
                     [31, [70.5, 3.7, 71.1, 4.3]],
                     [32, [69.9, 3.1, 71.7, 4.9]],
                     [12, [69.1, 2.5, 69.6, 6.1]],
                     [12, [68.55, 6.1, 70.15, 7.7]],
                     [31, [69.05, 6.6, 69.65, 7.2]],
                     [32, [68.45, 6.0, 70.25, 7.8]],
                     [2, [-2.0, -2.0, 73.6, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 83.6, 20.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': True,
          'label': 'pmos-at-60.01-child-rotated',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [57.11, 3.0, 61.61, 5.0]],
                     [15, [56.61, 2.5, 62.11, 5.5]],
                     [31, [57.61, 3.7, 58.21, 4.3]],
                     [32, [57.01, 3.1, 58.81, 4.9]],
                     [31, [60.51, 3.7, 61.11, 4.3]],
                     [32, [59.91, 3.1, 61.71, 4.9]],
                     [12, [59.11, 2.5, 59.61, 6.1]],
                     [12, [58.56, 6.1, 60.16, 7.7]],
                     [31, [59.06, 6.6, 59.66, 7.2]],
                     [32, [58.46, 6.0, 60.26, 7.8]],
                     [2, [-2.0, -2.0, 63.61, 10.0]],
                     [11, [-6.0, 3.2, -4.4, 4.8]],
                     [15, [-6.5, 2.7, -3.9, 5.3]],
                     [31, [-5.5, 3.7, -4.9, 4.3]],
                     [32, [-6.1, 3.1, -4.3, 4.9]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [14, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-16.5, -12.0, 73.61, 20.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'pmos-cell-tapped',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [15, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [14, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [2, [-6.0, -2.0, 6.5, 4.0]],
                     [11, [-9.6, 0.2, -8.0, 1.8]],
                     [15, [-10.1, -0.3, -7.5, 2.3]],
                     [31, [-9.1, 0.7, -8.5, 1.3]],
                     [32, [-9.7, 0.1, -7.9, 1.9]],
                     [0, [-20.1, -12.0, 16.5, 14.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'pmos-no-ntap',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [15, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [2, [-6.0, -2.0, 6.5, 4.0]],
                     [11, [-9.6, 0.2, -8.0, 1.8]],
                     [15, [-10.1, -0.3, -7.5, 2.3]],
                     [31, [-9.1, 0.7, -8.5, 1.3]],
                     [32, [-9.7, 0.1, -7.9, 1.9]],
                     [0, [-20.1, -12.0, 16.5, 14.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'ntap-in-other-nwell',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [15, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [2, [-6.0, -2.0, 6.5, 4.0]],
                     [11, [-9.6, 0.2, -8.0, 1.8]],
                     [15, [-10.1, -0.3, -7.5, 2.3]],
                     [31, [-9.1, 0.7, -8.5, 1.3]],
                     [32, [-9.7, 0.1, -7.9, 1.9]],
                     [2, [8.5, -2.0, 14.5, 4.0]],
                     [11, [10.7, 0.2, 12.3, 1.8]],
                     [14, [10.2, -0.3, 12.8, 2.3]],
                     [31, [11.2, 0.7, 11.8, 1.3]],
                     [32, [10.6, 0.1, 12.4, 1.9]],
                     [0, [-20.1, -12.0, 24.5, 14.8]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'nmos-at-10.00',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [7.1, 3.0, 11.6, 5.0]],
                     [14, [6.6, 2.5, 12.1, 5.5]],
                     [31, [7.6, 3.7, 8.2, 4.3]],
                     [32, [7.0, 3.1, 8.8, 4.9]],
                     [31, [10.5, 3.7, 11.1, 4.3]],
                     [32, [9.9, 3.1, 11.7, 4.9]],
                     [12, [9.1, 2.5, 9.6, 6.1]],
                     [12, [8.55, 6.1, 10.15, 7.7]],
                     [31, [9.05, 6.6, 9.65, 7.2]],
                     [32, [8.45, 6.0, 10.25, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 22.1, 18.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'nmos-at-59.99',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [57.09, 3.0, 61.59, 5.0]],
                     [14, [56.59, 2.5, 62.09, 5.5]],
                     [31, [57.59, 3.7, 58.19, 4.3]],
                     [32, [56.99, 3.1, 58.79, 4.9]],
                     [31, [60.49, 3.7, 61.09, 4.3]],
                     [32, [59.89, 3.1, 61.69, 4.9]],
                     [12, [59.09, 2.5, 59.59, 6.1]],
                     [12, [58.54, 6.1, 60.14, 7.7]],
                     [31, [59.04, 6.6, 59.64, 7.2]],
                     [32, [58.44, 6.0, 60.24, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 72.09, 18.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'nmos-at-60.00',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [57.1, 3.0, 61.6, 5.0]],
                     [14, [56.6, 2.5, 62.1, 5.5]],
                     [31, [57.6, 3.7, 58.2, 4.3]],
                     [32, [57.0, 3.1, 58.8, 4.9]],
                     [31, [60.5, 3.7, 61.1, 4.3]],
                     [32, [59.9, 3.1, 61.7, 4.9]],
                     [12, [59.1, 2.5, 59.6, 6.1]],
                     [12, [58.55, 6.1, 60.15, 7.7]],
                     [31, [59.05, 6.6, 59.65, 7.2]],
                     [32, [58.45, 6.0, 60.25, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 72.1, 18.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'nmos-at-60.01',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [57.11, 3.0, 61.61, 5.0]],
                     [14, [56.61, 2.5, 62.11, 5.5]],
                     [31, [57.61, 3.7, 58.21, 4.3]],
                     [32, [57.01, 3.1, 58.81, 4.9]],
                     [31, [60.51, 3.7, 61.11, 4.3]],
                     [32, [59.91, 3.1, 61.71, 4.9]],
                     [12, [59.11, 2.5, 59.61, 6.1]],
                     [12, [58.56, 6.1, 60.16, 7.7]],
                     [31, [59.06, 6.6, 59.66, 7.2]],
                     [32, [58.46, 6.0, 60.26, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 72.11, 18.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'nmos-at-70.00',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [67.1, 3.0, 71.6, 5.0]],
                     [14, [66.6, 2.5, 72.1, 5.5]],
                     [31, [67.6, 3.7, 68.2, 4.3]],
                     [32, [67.0, 3.1, 68.8, 4.9]],
                     [31, [70.5, 3.7, 71.1, 4.3]],
                     [32, [69.9, 3.1, 71.7, 4.9]],
                     [12, [69.1, 2.5, 69.6, 6.1]],
                     [12, [68.55, 6.1, 70.15, 7.7]],
                     [31, [69.05, 6.6, 69.65, 7.2]],
                     [32, [68.45, 6.0, 70.25, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 82.1, 18.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': True,
          'label': 'nmos-at-60.01-child-rotated',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [57.11, 3.0, 61.61, 5.0]],
                     [14, [56.61, 2.5, 62.11, 5.5]],
                     [31, [57.61, 3.7, 58.21, 4.3]],
                     [32, [57.01, 3.1, 58.81, 4.9]],
                     [31, [60.51, 3.7, 61.11, 4.3]],
                     [32, [59.91, 3.1, 61.71, 4.9]],
                     [12, [59.11, 2.5, 59.61, 6.1]],
                     [12, [58.56, 6.1, 60.16, 7.7]],
                     [31, [59.06, 6.6, 59.66, 7.2]],
                     [32, [58.46, 6.0, 60.26, 7.8]],
                     [11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [0, [-10.5, -10.5, 72.11, 18.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'nmos-cell-tapped',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [0, [-14.5, -10.5, 15.0, 14.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'nmos-no-ptap',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 3.1]],
                     [12, [1.45, 3.1, 3.05, 4.7]],
                     [31, [1.95, 3.6, 2.55, 4.2]],
                     [32, [1.35, 3.0, 3.15, 4.8]],
                     [0, [-10.5, -10.5, 15.0, 14.8]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'ptap-outside-nwell-ring',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[2, [0.0, 0.0, 20.0, 4.0]],
                     [2, [0.0, 16.0, 20.0, 20.0]],
                     [2, [0.0, 4.0, 4.0, 16.0]],
                     [2, [16.0, 4.0, 20.0, 16.0]],
                     [11, [9.2, 1.2, 10.8, 2.8]],
                     [14, [8.7, 0.7, 11.3, 3.3]],
                     [31, [9.7, 1.7, 10.3, 2.3]],
                     [32, [9.1, 1.1, 10.9, 2.9]],
                     [11, [-4.0, 9.2, -2.4, 10.8]],
                     [15, [-4.5, 8.7, -1.9, 11.3]],
                     [31, [-3.5, 9.7, -2.9, 10.3]],
                     [32, [-4.1, 9.1, -2.3, 10.9]],
                     [11, [5.75, 9.0, 10.25, 11.0]],
                     [14, [5.25, 8.5, 10.75, 11.5]],
                     [31, [6.25, 9.7, 6.85, 10.3]],
                     [32, [5.65, 9.1, 7.45, 10.9]],
                     [31, [9.15, 9.7, 9.75, 10.3]],
                     [32, [8.55, 9.1, 10.35, 10.9]],
                     [12, [7.75, 8.5, 8.25, 12.1]],
                     [12, [7.2, 12.1, 8.8, 13.7]],
                     [31, [7.7, 12.6, 8.3, 13.2]],
                     [32, [7.1, 12.0, 8.9, 13.8]],
                     [0, [-14.5, -10.0, 30.0, 30.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-nwell-wall-spans-extent-no-frame',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -0.5, 14.0, 8.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-nwell-wall-spans-extent-frame',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -0.5, 14.0, 8.5]],
                     [0, [-10.5, -10.5, 35.0, 18.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-nwell-wall-path-95-straight-23',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -40.0, 14.0, 48.0]],
                     [0, [-10.5, -50.0, 35.0, 58.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-nwell-wall-path-45-straight-23',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -10.0, 14.0, 18.0]],
                     [0, [-10.5, -20.0, 35.0, 28.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-u-nwell-straight-41-path-100',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [0.0, 0.0, 10.0, 40.0]],
                     [2, [0.0, 0.0, 50.0, 10.0]],
                     [2, [40.0, 0.0, 50.0, 40.0]],
                     [11, [4.2, 30.0, 5.8, 31.6]],
                     [14, [3.7, 29.5, 6.3, 32.1]],
                     [31, [4.7, 30.5, 5.3, 31.1]],
                     [32, [4.1, 29.9, 5.9, 31.7]],
                     [11, [42.75, 30.0, 47.25, 32.0]],
                     [15, [42.25, 29.5, 47.75, 32.5]],
                     [31, [43.25, 30.7, 43.85, 31.3]],
                     [32, [42.65, 30.1, 44.45, 31.9]],
                     [31, [46.15, 30.7, 46.75, 31.3]],
                     [32, [45.55, 30.1, 47.35, 31.9]],
                     [12, [44.75, 29.5, 45.25, 33.1]],
                     [12, [44.2, 33.1, 45.8, 34.7]],
                     [31, [44.7, 33.6, 45.3, 34.2]],
                     [32, [44.1, 33.0, 45.9, 34.8]],
                     [11, [-6.0, 20.0, -4.4, 21.6]],
                     [15, [-6.5, 19.5, -3.9, 22.1]],
                     [31, [-5.5, 20.5, -4.9, 21.1]],
                     [32, [-6.1, 19.9, -4.3, 21.7]],
                     [0, [-16.5, -10.0, 60.0, 50.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-u-nwell-path-45',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [0.0, 0.0, 10.0, 40.0]],
                     [2, [0.0, 0.0, 50.0, 10.0]],
                     [2, [40.0, 0.0, 50.0, 40.0]],
                     [11, [4.2, 2.0, 5.8, 3.6]],
                     [14, [3.7, 1.5, 6.3, 4.1]],
                     [31, [4.7, 2.5, 5.3, 3.1]],
                     [32, [4.1, 1.9, 5.9, 3.7]],
                     [11, [42.75, 3.0, 47.25, 5.0]],
                     [15, [42.25, 2.5, 47.75, 5.5]],
                     [31, [43.25, 3.7, 43.85, 4.3]],
                     [32, [42.65, 3.1, 44.45, 4.9]],
                     [31, [46.15, 3.7, 46.75, 4.3]],
                     [32, [45.55, 3.1, 47.35, 4.9]],
                     [12, [44.75, 2.5, 45.25, 6.1]],
                     [12, [44.2, 6.1, 45.8, 7.7]],
                     [31, [44.7, 6.6, 45.3, 7.2]],
                     [32, [44.1, 6.0, 45.9, 7.8]],
                     [11, [-6.0, 20.0, -4.4, 21.6]],
                     [15, [-6.5, 19.5, -3.9, 22.1]],
                     [31, [-5.5, 20.5, -4.9, 21.1]],
                     [32, [-6.1, 19.9, -4.3, 21.7]],
                     [0, [-16.5, -10.0, 60.0, 50.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'b2-diagonal-pmos-linf-41-euclid-58.0',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [-3.0, -3.0, 48.0, 48.0]],
                     [11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [38.1, 40.6, 42.6, 42.6]],
                     [15, [37.6, 40.1, 43.1, 43.1]],
                     [31, [38.6, 41.3, 39.2, 41.9]],
                     [32, [38.0, 40.7, 39.8, 42.5]],
                     [31, [41.5, 41.3, 42.1, 41.9]],
                     [32, [40.9, 40.7, 42.7, 42.5]],
                     [12, [40.1, 40.1, 40.6, 43.7]],
                     [12, [39.55, 43.7, 41.15, 45.3]],
                     [31, [40.05, 44.2, 40.65, 44.8]],
                     [32, [39.45, 43.6, 41.25, 45.4]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 58.0, 58.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'b2-diagonal-pmos-linf-45-euclid-63.6',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [-3.0, -3.0, 52.0, 52.0]],
                     [11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [42.1, 44.6, 46.6, 46.6]],
                     [15, [41.6, 44.1, 47.1, 47.1]],
                     [31, [42.6, 45.3, 43.2, 45.9]],
                     [32, [42.0, 44.7, 43.8, 46.5]],
                     [31, [45.5, 45.3, 46.1, 45.9]],
                     [32, [44.9, 44.7, 46.7, 46.5]],
                     [12, [44.1, 44.1, 44.6, 47.7]],
                     [12, [43.55, 47.7, 45.15, 49.3]],
                     [31, [44.05, 48.2, 44.65, 48.8]],
                     [32, [43.45, 47.6, 45.25, 49.4]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 62.0, 62.0]]]}]
    ):
        emit(c10['rule'], c10['label'], c10['shapes'], c10['fail'], c10['hierarchy'], c10['dbu'], c10['raises'])

    # ---- C15 (SPEC 0021, 2026-11-29 run): the growth of 2.ACT.T1/T2 in eight directions and around bent wells
    # (A, 15), and the inputs the batch 2 port used to refuse (B, 7: NWELL/PWELL meeting at a vertex, an NWELL
    # with taps of two nets, a contact abutting a tap, poly over both gate types and poly meeting at a
    # vertex). Golden: golden/drc-fixtures-20261129c. The definitions are the C15 generator's output written
    # out; `fail` is Calibre's verdict, and the 7 A cases whose hypothesis (the octagon reading) Calibre did
    # not confirm keep the run hash as run_case_sha256.
    for c10 in (
        [{'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a1-pmos-22.5deg-59.00',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [51.61, 22.18, 56.11, 24.18]],
                     [15, [51.11, 21.68, 56.61, 24.68]],
                     [31, [52.11, 22.88, 52.71, 23.48]],
                     [32, [51.51, 22.28, 53.31, 24.08]],
                     [31, [55.01, 22.88, 55.61, 23.48]],
                     [32, [54.41, 22.28, 56.21, 24.08]],
                     [12, [53.61, 21.68, 54.11, 25.28]],
                     [12, [53.06, 25.28, 54.66, 26.88]],
                     [31, [53.56, 25.78, 54.16, 26.38]],
                     [32, [52.96, 25.18, 54.76, 26.98]],
                     [2, [-3.0, -3.0, 59.11, 29.88]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 69.11, 39.88]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-pmos-22.5deg-61.50',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [53.92, 23.14, 58.42, 25.14]],
                     [15, [53.42, 22.64, 58.92, 25.64]],
                     [31, [54.42, 23.84, 55.02, 24.44]],
                     [32, [53.82, 23.24, 55.62, 25.04]],
                     [31, [57.32, 23.84, 57.92, 24.44]],
                     [32, [56.72, 23.24, 58.52, 25.04]],
                     [12, [55.92, 22.64, 56.42, 26.24]],
                     [12, [55.37, 26.24, 56.97, 27.84]],
                     [31, [55.87, 26.74, 56.47, 27.34]],
                     [32, [55.27, 26.14, 57.07, 27.94]],
                     [2, [-3.0, -3.0, 61.42, 30.84]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 71.42, 40.84]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-pmos-22.5deg-63.50',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [55.77, 23.9, 60.27, 25.9]],
                     [15, [55.27, 23.4, 60.77, 26.4]],
                     [31, [56.27, 24.6, 56.87, 25.2]],
                     [32, [55.67, 24.0, 57.47, 25.8]],
                     [31, [59.17, 24.6, 59.77, 25.2]],
                     [32, [58.57, 24.0, 60.37, 25.8]],
                     [12, [57.77, 23.4, 58.27, 27.0]],
                     [12, [57.22, 27.0, 58.82, 28.6]],
                     [31, [57.72, 27.5, 58.32, 28.1]],
                     [32, [57.12, 26.9, 58.92, 28.7]],
                     [2, [-3.0, -3.0, 63.27, 31.6]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 73.27, 41.6]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-pmos-22.5deg-66.00',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [58.08, 24.86, 62.58, 26.86]],
                     [15, [57.58, 24.36, 63.08, 27.36]],
                     [31, [58.58, 25.56, 59.18, 26.16]],
                     [32, [57.98, 24.96, 59.78, 26.76]],
                     [31, [61.48, 25.56, 62.08, 26.16]],
                     [32, [60.88, 24.96, 62.68, 26.76]],
                     [12, [60.08, 24.36, 60.58, 27.96]],
                     [12, [59.53, 27.96, 61.13, 29.56]],
                     [31, [60.03, 28.46, 60.63, 29.06]],
                     [32, [59.43, 27.86, 61.23, 29.66]],
                     [2, [-3.0, -3.0, 65.58, 32.56]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 75.58, 42.56]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-pmos-11.25deg-60.60',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [56.54, 11.42, 61.04, 13.42]],
                     [15, [56.04, 10.92, 61.54, 13.92]],
                     [31, [57.04, 12.12, 57.64, 12.72]],
                     [32, [56.44, 11.52, 58.24, 13.32]],
                     [31, [59.94, 12.12, 60.54, 12.72]],
                     [32, [59.34, 11.52, 61.14, 13.32]],
                     [12, [58.54, 10.92, 59.04, 14.52]],
                     [12, [57.99, 14.52, 59.59, 16.12]],
                     [31, [58.49, 15.02, 59.09, 15.62]],
                     [32, [57.89, 14.42, 59.69, 16.22]],
                     [2, [-3.0, -3.0, 64.04, 19.12]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 74.04, 29.12]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a1-pmos-45deg-59.30',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [39.03, 41.53, 43.53, 43.53]],
                     [15, [38.53, 41.03, 44.03, 44.03]],
                     [31, [39.53, 42.23, 40.13, 42.83]],
                     [32, [38.93, 41.63, 40.73, 43.43]],
                     [31, [42.43, 42.23, 43.03, 42.83]],
                     [32, [41.83, 41.63, 43.63, 43.43]],
                     [12, [41.03, 41.03, 41.53, 44.63]],
                     [12, [40.48, 44.63, 42.08, 46.23]],
                     [31, [40.98, 45.13, 41.58, 45.73]],
                     [32, [40.38, 44.53, 42.18, 46.33]],
                     [2, [-3.0, -3.0, 46.53, 49.23]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 56.53, 59.23]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a1-pmos-45deg-60.60',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [14, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [39.95, 42.45, 44.45, 44.45]],
                     [15, [39.45, 41.95, 44.95, 44.95]],
                     [31, [40.45, 43.15, 41.05, 43.75]],
                     [32, [39.85, 42.55, 41.65, 44.35]],
                     [31, [43.35, 43.15, 43.95, 43.75]],
                     [32, [42.75, 42.55, 44.55, 44.35]],
                     [12, [41.95, 41.95, 42.45, 45.55]],
                     [12, [41.4, 45.55, 43.0, 47.15]],
                     [31, [41.9, 46.05, 42.5, 46.65]],
                     [32, [41.3, 45.45, 43.1, 47.25]],
                     [2, [-3.0, -3.0, 47.45, 50.15]],
                     [11, [-8.0, 0.0, -6.4, 1.6]],
                     [15, [-8.5, -0.5, -5.9, 2.1]],
                     [31, [-7.5, 0.5, -6.9, 1.1]],
                     [32, [-8.1, -0.1, -6.3, 1.7]],
                     [0, [-18.5, -13.0, 57.45, 60.15]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-nmos-22.5deg-61.50',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [15, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [53.92, 23.14, 58.42, 25.14]],
                     [14, [53.42, 22.64, 58.92, 25.64]],
                     [31, [54.42, 23.84, 55.02, 24.44]],
                     [32, [53.82, 23.24, 55.62, 25.04]],
                     [31, [57.32, 23.84, 57.92, 24.44]],
                     [32, [56.72, 23.24, 58.52, 25.04]],
                     [12, [55.92, 22.64, 56.42, 26.24]],
                     [12, [55.37, 26.24, 56.97, 27.84]],
                     [31, [55.87, 26.74, 56.47, 27.34]],
                     [32, [55.27, 26.14, 57.07, 27.94]],
                     [0, [-10.5, -10.5, 68.92, 37.94]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a1-nmos-22.5deg-63.50',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 1.6]],
                     [15, [-0.5, -0.5, 2.1, 2.1]],
                     [31, [0.5, 0.5, 1.1, 1.1]],
                     [32, [-0.1, -0.1, 1.7, 1.7]],
                     [11, [55.77, 23.9, 60.27, 25.9]],
                     [14, [55.27, 23.4, 60.77, 26.4]],
                     [31, [56.27, 24.6, 56.87, 25.2]],
                     [32, [55.67, 24.0, 57.47, 25.8]],
                     [31, [59.17, 24.6, 59.77, 25.2]],
                     [32, [58.57, 24.0, 60.37, 25.8]],
                     [12, [57.77, 23.4, 58.27, 27.0]],
                     [12, [57.22, 27.0, 58.82, 28.6]],
                     [31, [57.72, 27.5, 58.32, 28.1]],
                     [32, [57.12, 26.9, 58.92, 28.7]],
                     [0, [-10.5, -10.5, 70.77, 38.7]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a2-l-nwell-pmos-y-32.50',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [-3.0, -3.0, 50.0, 13.0]],
                     [2, [37.0, -3.0, 50.0, 40.2]],
                     [11, [0.0, 8.4, 1.6, 10.0]],
                     [14, [-0.5, 7.9, 2.1, 10.5]],
                     [31, [0.5, 8.9, 1.1, 9.5]],
                     [32, [-0.1, 8.3, 1.7, 10.1]],
                     [11, [41.0, 32.5, 45.5, 34.5]],
                     [15, [40.5, 32.0, 46.0, 35.0]],
                     [31, [41.5, 33.2, 42.1, 33.8]],
                     [32, [40.9, 32.6, 42.7, 34.4]],
                     [31, [44.4, 33.2, 45.0, 33.8]],
                     [32, [43.8, 32.6, 45.6, 34.4]],
                     [12, [43.0, 32.0, 43.5, 35.6]],
                     [12, [42.45, 35.6, 44.05, 37.2]],
                     [31, [42.95, 36.1, 43.55, 36.7]],
                     [32, [42.35, 35.5, 44.15, 37.3]],
                     [11, [-9.0, 0.0, -7.4, 1.6]],
                     [15, [-9.5, -0.5, -6.9, 2.1]],
                     [31, [-8.5, 0.5, -7.9, 1.1]],
                     [32, [-9.1, -0.1, -7.3, 1.7]],
                     [0, [-19.5, -13.0, 60.0, 50.2]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a2-l-nwell-pmos-y-34.15',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [-3.0, -3.0, 50.0, 13.0]],
                     [2, [37.0, -3.0, 50.0, 41.85]],
                     [11, [0.0, 8.4, 1.6, 10.0]],
                     [14, [-0.5, 7.9, 2.1, 10.5]],
                     [31, [0.5, 8.9, 1.1, 9.5]],
                     [32, [-0.1, 8.3, 1.7, 10.1]],
                     [11, [41.0, 34.15, 45.5, 36.15]],
                     [15, [40.5, 33.65, 46.0, 36.65]],
                     [31, [41.5, 34.85, 42.1, 35.45]],
                     [32, [40.9, 34.25, 42.7, 36.05]],
                     [31, [44.4, 34.85, 45.0, 35.45]],
                     [32, [43.8, 34.25, 45.6, 36.05]],
                     [12, [43.0, 33.65, 43.5, 37.25]],
                     [12, [42.45, 37.25, 44.05, 38.85]],
                     [31, [42.95, 37.75, 43.55, 38.35]],
                     [32, [42.35, 37.15, 44.15, 38.95]],
                     [11, [-9.0, 0.0, -7.4, 1.6]],
                     [15, [-9.5, -0.5, -6.9, 2.1]],
                     [31, [-8.5, 0.5, -7.9, 1.1]],
                     [32, [-9.1, -0.1, -7.3, 1.7]],
                     [0, [-19.5, -13.0, 60.0, 51.85]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a2-l-nwell-pmos-y-35.50',
          'raises': False,
          'rule': '2.ACT.T1',
          'shapes': [[2, [-3.0, -3.0, 50.0, 13.0]],
                     [2, [37.0, -3.0, 50.0, 43.2]],
                     [11, [0.0, 8.4, 1.6, 10.0]],
                     [14, [-0.5, 7.9, 2.1, 10.5]],
                     [31, [0.5, 8.9, 1.1, 9.5]],
                     [32, [-0.1, 8.3, 1.7, 10.1]],
                     [11, [41.0, 35.5, 45.5, 37.5]],
                     [15, [40.5, 35.0, 46.0, 38.0]],
                     [31, [41.5, 36.2, 42.1, 36.8]],
                     [32, [40.9, 35.6, 42.7, 37.4]],
                     [31, [44.4, 36.2, 45.0, 36.8]],
                     [32, [43.8, 35.6, 45.6, 37.4]],
                     [12, [43.0, 35.0, 43.5, 38.6]],
                     [12, [42.45, 38.6, 44.05, 40.2]],
                     [31, [42.95, 39.1, 43.55, 39.7]],
                     [32, [42.35, 38.5, 44.15, 40.3]],
                     [11, [-9.0, 0.0, -7.4, 1.6]],
                     [15, [-9.5, -0.5, -6.9, 2.1]],
                     [31, [-8.5, 0.5, -7.9, 1.1]],
                     [32, [-9.1, -0.1, -7.3, 1.7]],
                     [0, [-19.5, -13.0, 60.0, 53.2]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-a2-wall-top-30.50',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -80.0, 14.0, 30.5]],
                     [11, [11.2, -78.0, 12.8, -76.4]],
                     [14, [10.7, -78.5, 13.3, -75.9]],
                     [31, [11.7, -77.5, 12.3, -76.9]],
                     [32, [11.1, -78.1, 12.9, -76.3]],
                     [0, [-10.5, -90.0, 35.0, 40.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a2-wall-top-32.70',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -80.0, 14.0, 32.7]],
                     [11, [11.2, -78.0, 12.8, -76.4]],
                     [14, [10.7, -78.5, 13.3, -75.9]],
                     [31, [11.7, -77.5, 12.3, -76.9]],
                     [32, [11.1, -78.1, 12.9, -76.3]],
                     [0, [-10.5, -90.0, 35.0, 42.7]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-a2-wall-top-34.50',
          'raises': False,
          'rule': '2.ACT.T2',
          'shapes': [[11, [0.0, 0.0, 1.6, 8.0]],
                     [15, [-0.5, -0.5, 2.1, 8.5]],
                     [31, [0.5, 3.7, 1.1, 4.3]],
                     [32, [-0.1, 3.1, 1.7, 4.9]],
                     [11, [20.0, 3.0, 24.5, 5.0]],
                     [14, [19.5, 2.5, 25.0, 5.5]],
                     [31, [20.5, 3.7, 21.1, 4.3]],
                     [32, [19.9, 3.1, 21.7, 4.9]],
                     [31, [23.4, 3.7, 24.0, 4.3]],
                     [32, [22.8, 3.1, 24.6, 4.9]],
                     [12, [22.0, 2.5, 22.5, 6.1]],
                     [12, [21.45, 6.1, 23.05, 7.7]],
                     [31, [21.95, 6.6, 22.55, 7.2]],
                     [32, [21.35, 6.0, 23.15, 7.8]],
                     [2, [10.0, -80.0, 14.0, 34.5]],
                     [11, [11.2, -78.0, 12.8, -76.4]],
                     [14, [10.7, -78.5, 13.3, -75.9]],
                     [31, [11.7, -77.5, 12.3, -76.9]],
                     [32, [11.1, -78.1, 12.9, -76.3]],
                     [0, [-10.5, -90.0, 35.0, 44.5]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-b1-nwell-vertex-touch-same-net',
          'raises': False,
          'rule': '1.NWL.S.1',
          'shapes': [[11, [-6.0, 10.0, -4.4, 11.6]],
                     [15, [-6.5, 9.5, -3.9, 12.1]],
                     [31, [-5.5, 10.5, -4.9, 11.1]],
                     [32, [-6.1, 9.9, -4.3, 11.7]],
                     [2, [0.0, 10.0, 6.0, 18.0]],
                     [2, [6.0, 18.0, 12.0, 26.0]],
                     [11, [2.0, 12.0, 3.6, 13.6]],
                     [14, [1.5, 11.5, 4.1, 14.1]],
                     [31, [2.5, 12.5, 3.1, 13.1]],
                     [32, [1.9, 11.9, 3.7, 13.7]],
                     [11, [8.0, 20.0, 9.6, 21.6]],
                     [14, [7.5, 19.5, 10.1, 22.1]],
                     [31, [8.5, 20.5, 9.1, 21.1]],
                     [32, [7.9, 19.9, 9.7, 21.7]],
                     [32, [1.9, 11.9, 3.7, 21.7]],
                     [32, [1.9, 19.9, 9.7, 21.7]],
                     [0, [-16.5, -0.5, 22.0, 36.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-b1-nwell-vertex-touch-other-net',
          'raises': False,
          'rule': '1.NWL.S.2',
          'shapes': [[11, [-6.0, 10.0, -4.4, 11.6]],
                     [15, [-6.5, 9.5, -3.9, 12.1]],
                     [31, [-5.5, 10.5, -4.9, 11.1]],
                     [32, [-6.1, 9.9, -4.3, 11.7]],
                     [2, [0.0, 10.0, 6.0, 18.0]],
                     [2, [6.0, 18.0, 12.0, 26.0]],
                     [11, [2.0, 12.0, 3.6, 13.6]],
                     [14, [1.5, 11.5, 4.1, 14.1]],
                     [31, [2.5, 12.5, 3.1, 13.1]],
                     [32, [1.9, 11.9, 3.7, 13.7]],
                     [11, [8.0, 20.0, 9.6, 21.6]],
                     [14, [7.5, 19.5, 10.1, 22.1]],
                     [31, [8.5, 20.5, 9.1, 21.1]],
                     [32, [7.9, 19.9, 9.7, 21.7]],
                     [0, [-16.5, -0.5, 22.0, 36.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-b2-pwell-islands-vertex-touch-one-tapped',
          'raises': False,
          'rule': '1.PWL.bad1',
          'shapes': [[11, [-6.0, 0.0, -4.4, 1.6]],
                     [15, [-6.5, -0.5, -3.9, 2.1]],
                     [31, [-5.5, 0.5, -4.9, 1.1]],
                     [32, [-6.1, -0.1, -4.3, 1.7]],
                     [2, [10.0, 0.0, 30.0, 4.0]],
                     [2, [10.0, 4.0, 14.0, 20.0]],
                     [2, [10.0, 20.0, 30.0, 24.0]],
                     [2, [26.0, 4.0, 30.0, 20.0]],
                     [2, [14.0, 12.0, 20.0, 20.0]],
                     [2, [20.0, 4.0, 26.0, 12.0]],
                     [11, [11.2, 1.2, 12.8, 2.8]],
                     [14, [10.7, 0.7, 13.3, 3.3]],
                     [31, [11.7, 1.7, 12.3, 2.3]],
                     [32, [11.1, 1.1, 12.9, 2.9]],
                     [11, [15.0, 5.0, 16.6, 6.6]],
                     [15, [14.5, 4.5, 17.1, 7.1]],
                     [31, [15.5, 5.5, 16.1, 6.1]],
                     [32, [14.9, 4.9, 16.7, 6.7]],
                     [0, [-16.5, -10.5, 40.0, 34.0]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-b3-nwell-taps-of-two-nets',
          'raises': False,
          'rule': '1.NWL.S.2',
          'shapes': [[11, [-6.0, 10.0, -4.4, 11.6]],
                     [15, [-6.5, 9.5, -3.9, 12.1]],
                     [31, [-5.5, 10.5, -4.9, 11.1]],
                     [32, [-6.1, 9.9, -4.3, 11.7]],
                     [2, [0.0, 10.0, 6.0, 30.0]],
                     [2, [8.0, 10.0, 14.0, 30.0]],
                     [11, [2.0, 12.0, 3.6, 13.6]],
                     [14, [1.5, 11.5, 4.1, 14.1]],
                     [31, [2.5, 12.5, 3.1, 13.1]],
                     [32, [1.9, 11.9, 3.7, 13.7]],
                     [11, [2.0, 26.0, 3.6, 27.6]],
                     [14, [1.5, 25.5, 4.1, 28.1]],
                     [31, [2.5, 26.5, 3.1, 27.1]],
                     [32, [1.9, 25.9, 3.7, 27.7]],
                     [11, [10.0, 12.0, 11.6, 13.6]],
                     [14, [9.5, 11.5, 12.1, 14.1]],
                     [31, [10.5, 12.5, 11.1, 13.1]],
                     [32, [9.9, 11.9, 11.7, 13.7]],
                     [32, [1.9, 11.9, 11.7, 13.7]],
                     [0, [-16.5, -0.5, 24.0, 40.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-b4-contact-abuts-tap',
          'raises': False,
          'rule': '1.NWL.S.2',
          'shapes': [[11, [-6.0, 10.0, -4.4, 11.6]],
                     [15, [-6.5, 9.5, -3.9, 12.1]],
                     [31, [-5.5, 10.5, -4.9, 11.1]],
                     [32, [-6.1, 9.9, -4.3, 11.7]],
                     [2, [0.0, 10.0, 6.0, 18.0]],
                     [2, [8.0, 10.0, 14.0, 18.0]],
                     [11, [2.0, 12.0, 3.6, 13.6]],
                     [14, [1.5, 11.5, 4.1, 14.1]],
                     [31, [2.5, 12.5, 3.1, 13.1]],
                     [32, [1.9, 11.9, 3.7, 13.7]],
                     [11, [10.0, 12.0, 11.6, 13.6]],
                     [14, [9.5, 11.5, 12.1, 14.1]],
                     [31, [11.6, 12.5, 12.2, 13.1]],
                     [32, [1.9, 11.9, 12.3, 13.7]],
                     [0, [-16.5, -0.5, 24.0, 28.0]]]},
         {'dbu': 0.001,
          'fail': True,
          'hierarchy': False,
          'label': 'c15-b5-poly-over-pmos-and-nmos',
          'raises': False,
          'rule': '3.PL1.ANT',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [15, [-0.5, -0.5, 5.0, 2.5]],
                     [2, [-6.0, -3.0, 10.5, 5.5]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [14, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [11, [0.0, 12.0, 4.5, 32.0]],
                     [14, [-0.5, 11.5, 5.0, 32.5]],
                     [11, [-4.0, 12.0, -2.4, 13.6]],
                     [15, [-4.5, 11.5, -1.9, 14.1]],
                     [31, [-3.5, 12.5, -2.9, 13.1]],
                     [32, [-4.1, 11.9, -2.3, 13.7]],
                     [12, [2.0, -0.5, 2.5, 32.5]],
                     [12, [2.0, 32.5, 12.0, 57.5]],
                     [0, [-16.0, -13.0, 22.0, 67.5]]]},
         {'dbu': 0.001,
          'fail': False,
          'hierarchy': False,
          'label': 'c15-b6-field-poly-meets-gate-poly-at-vertex',
          'raises': False,
          'rule': '3.PL1.ANT',
          'shapes': [[11, [0.0, 0.0, 4.5, 2.0]],
                     [14, [-0.5, -0.5, 5.0, 2.5]],
                     [31, [0.5, 0.7, 1.1, 1.3]],
                     [32, [-0.1, 0.1, 1.7, 1.9]],
                     [31, [3.4, 0.7, 4.0, 1.3]],
                     [32, [2.8, 0.1, 4.6, 1.9]],
                     [12, [2.0, -0.5, 2.5, 2.5]],
                     [11, [-4.0, 0.2, -2.4, 1.8]],
                     [15, [-4.5, -0.3, -1.9, 2.3]],
                     [31, [-3.5, 0.7, -2.9, 1.3]],
                     [32, [-4.1, 0.1, -2.3, 1.9]],
                     [12, [2.5, 2.5, 22.5, 17.5]],
                     [0, [-14.5, -10.5, 32.5, 27.5]]]}]
    ):
        emit(c10['rule'], c10['label'], c10['shapes'], c10['fail'], c10['hierarchy'], c10['dbu'], c10['raises'])

    return result
