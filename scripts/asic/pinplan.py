"""Proposed SOP28 plan; no approval or pin-budget waiver is inferred.

Every MPW_PAD_28pin position is a signal, VDD, VSS or NC pad exactly once. Used pads get an ETRI GPIO
(PIC input, POB4 output, PVDD, PVSS); NC pads keep only the frame's official PAD80 (chip.py). GPIO
orientation follows team 3 candidate A: bottom R0, right R90, top R180, left R270 (cell +y to the die
centre). Core pins sit where the straight GPIO route meets the core edge, so each side keeps pad order.
"""
import tomllib

# Core-side pin centre of each GPIO master along the cell x axis (official ETRI_NSPL_GPIO_250610 views).
LOCAL_X = {'PIC': 114.6, 'POB4': 6.75, 'PVDD': 58.75, 'PVSS': 57.5}


def position(number):
    """Frame pad centre for a counter-clockwise position number (Util/ICC2_PIN_SETUP)."""
    if number <= 7:
        return 'left', 140, 1355-135*(number-1)
    if number <= 14:
        return 'bottom', 545+135*(number-8), 140
    if number <= 21:
        return 'right', 1760, 545+135*(number-15)
    return 'top', 1355-135*(number-22), 1760


def make_plan(path, width, height):
    config = tomllib.loads(path.read_text())
    if width > 1016 or height > 1016:
        raise ValueError('core does not fit the GPIO inner area; revise the floorplan')
    ox, oy = round((1900-width)/2, 3), round((1900-height)/2, 3)
    signals = {number: name for name, number in config['signal_pads'].items()}
    if len(signals) != 13 or len(set(signals.values())) != 13 or len(config['signal_pads']) != 13:
        raise ValueError('expected 13 unique package signal pins')
    roles = ([(n, 'signal') for n in config['signal_pads'].values()]
             + [(n, 'VDD') for n in config['vdd_pads']] + [(n, 'VSS') for n in config['vss_pads']]
             + [(n, 'NC') for n in config['nc_pads']])
    if sorted(n for n, _ in roles) != list(range(1, 29)):
        raise ValueError('each of the 28 frame positions must be a signal, VDD, VSS or NC pad exactly once')
    role = dict(roles)
    if not config['vdd_pads'] or not config['vss_pads']:
        raise ValueError('at least one VDD and one VSS pad are required')
    used = 28-len(config['nc_pads'])
    if used > config['guide_used_pin_limit']:
        raise ValueError(f'{used} used pins exceed the {config["guide_used_pin_limit"]}-pin contract')
    pads, nc, pins = [], [], []
    for number in range(1, 29):
        side, px, py = position(number)
        if role[number] == 'NC':
            nc.append({'number': number, 'side': side, 'pad': [px, py], 'master': 'PAD80'})
            continue
        signal = signals.get(number)
        net = signal or role[number]
        master = ('PIC' if signal not in ['IN_READY', 'OUT_VALID'] and not signal.startswith('OUT[')
                  else 'POB4') if signal else ('PVDD' if net == 'VDD' else 'PVSS')
        if not signal and side not in ['left', 'right']:
            raise ValueError('power pads must be on the left or right side (strap to the core ring sides)')
        local_x = LOCAL_X[master]
        if side == 'left':
            gx, gy = 441.5, py+60-local_x
        elif side == 'right':
            gx, gy = 1458.5, py-60+local_x
        elif side == 'bottom':
            gx, gy = px-60+local_x, 441.5
        else:
            gx, gy = px+60-local_x, 1458.5
        row = {'number': number, 'side': side, 'pad': [px, py], 'net': net,
               'master': master, 'gpio': [round(gx, 3), round(gy, 3)]}
        if signal:
            if side == 'left':
                point, layer, size = [3, gy-oy], 'MET3', [6, 1.2]
            elif side == 'right':
                point, layer, size = [width-3, gy-oy], 'MET3', [6, 1.2]
            elif side == 'bottom':
                point, layer, size = [gx-ox, 3], 'MET2', [1, 6]
            else:
                point, layer, size = [gx-ox, height-3], 'MET2', [1, 6]
            if not (0 <= point[0] <= width and 0 <= point[1] <= height):
                raise ValueError('proposed package signal is outside the core boundary')
            row['core'] = [round(point[0]+ox, 3), round(point[1]+oy, 3)]
            pins.append({'name': signal, 'layer': layer,
                         'point': [round(p, 3) for p in point], 'size': size})
        pads.append(row)
    return {'status': config['status'], 'core_origin': [ox, oy], 'core_size': [width, height],
            'used_pins': used, 'guide_used_pin_limit': config['guide_used_pin_limit'],
            'pin_budget_review_required': True, 'pads': pads, 'nc_pads': nc, 'core_pins': pins}


def tcl(plan):
    return '\n'.join('place_pin -pin_name {'+p['name']+'} -layer '+p['layer']
                     +' -location {'+' '.join(map(str, p['point']))+'} -pin_size {'
                     +' '.join(map(str, p['size']))+'}' for p in plan['core_pins'])+'\n'
