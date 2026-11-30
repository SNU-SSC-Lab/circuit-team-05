"""Research 2.5-D orthogonal-crossing approximation. No reference values are fitted.

Inputs: widths and heights in micrometers, line-to-plane capacitance in fF/um.
This predicts the isolated-crossing component only. Dense screening, terminals,
corners, end effects, and numerical convergence require separate qualification.
"""
import math
import copy
import hashlib
import json
import time
from pathlib import Path

EPS0_FF_PER_UM = 8.8541878128e-3


def number(value, *, positive=False):
    if isinstance(value, bool):
        raise ValueError('boolean is not a physical number')
    value=float(value)
    if not math.isfinite(value) or (value<=0 if positive else value<0):
        raise ValueError('physical value must be finite and nonnegative/positive')
    return value


def dielectric_series_integral(lower_top, upper_bottom, bands):
    """Integral dz/epsilon_r across the physical gap; fail on holes/overlap."""
    lower_top=number(lower_top);upper_bottom=number(upper_bottom)
    if upper_bottom<=lower_top:
        raise ValueError('conductor layers do not have a positive gap')
    rows=sorted((number(a),number(b),number(e,positive=True)) for a,b,e in bands)
    cursor=lower_top;integral=0.
    for a,b,e in rows:
        if b<=a:raise ValueError('nonpositive dielectric thickness')
        if b<=lower_top or a>=upper_bottom:continue
        a=max(a,lower_top);b=min(b,upper_bottom)
        if not math.isclose(a,cursor,rel_tol=0,abs_tol=1e-9):
            raise ValueError('dielectric gap or overlap between conductors')
        integral+=(b-a)/e;cursor=b
    if not math.isclose(cursor,upper_bottom,rel_tol=0,abs_tol=1e-9):
        raise ValueError('dielectrics do not cover the conductor gap')
    return number(integral,positive=True)


def predict(*, lower_width, upper_width, lower_to_upper_plane,
            upper_to_lower_plane, lower_top, upper_bottom, dielectric_bands,
            lower_plane_sigma=0., upper_plane_sigma=0.):
    """Combine two line/plane projections, removing duplicated plate area.

    Sigma propagates the two numerical solves assuming independent estimates.
    It does not represent process uncertainty or the approximation's model error.
    """
    wl=number(lower_width,positive=True);wu=number(upper_width,positive=True)
    cl=number(lower_to_upper_plane);cu=number(upper_to_lower_plane)
    sl=number(lower_plane_sigma);su=number(upper_plane_sigma)
    series=dielectric_series_integral(lower_top,upper_bottom,dielectric_bands)
    area=number(EPS0_FF_PER_UM*wl*wu/series)
    lower_projection=number(cl*wu);upper_projection=number(cu*wl)
    capacitance=number(lower_projection+upper_projection-area)
    sigma=number(math.hypot(wu*sl,wl*su))
    return dict(capacitance_fF=capacitance,
                numerical_sigma_fF=sigma,
                duplicated_area_fF=area,
                lower_projection_fF=lower_projection,upper_projection_fF=upper_projection,
                fitted_parameters=0,physical_accuracy='not_assessed',
                scope='isolated orthogonal crossing approximation')


def _positive(value):
    if isinstance(value,bool):raise ValueError('boolean is not a physical value')
    value=float(value)
    if not math.isfinite(value) or value<=0:raise ValueError('positive finite value required')
    return value


def line_to_plane(stack,wire_layer,wire_width,plane_layer,*,hmin=.02,
                  plane_halfwidth=100.,margin=15.,air_top=40.,cache=None):
    """Return a separate plane-electrode coupling in fF/um, without calibration.

    Cache is caller-owned and keyed by all physical/numerical inputs. A value
    from one grid is never reused for another grid or another stack.
    """
    try:
        from . import rcx_field
    except ImportError:
        import rcx_field
    width=_positive(wire_width);hmin=_positive(hmin)
    plane_halfwidth=_positive(plane_halfwidth);margin=_positive(margin)
    if wire_layer==plane_layer or wire_layer not in stack.cond or plane_layer not in stack.cond:raise ValueError('two known different conductor layers required')
    if plane_halfwidth<=width/2:raise ValueError('plane must be wider than the wire')
    physical=copy.deepcopy(stack)
    if air_top is not None:
        air_top=_positive(air_top)
        if air_top>physical.ztop:
            physical.bands.append((physical.ztop,air_top,physical.bands[-1][2]));physical.ztop=air_top
    signature=json.dumps(dict(cond=physical.cond,bands=physical.bands,conformal=physical.conformal,ztop=physical.ztop,wire=wire_layer,width=width,plane=plane_layer,hmin=hmin,plane_halfwidth=plane_halfwidth,margin=margin,ratio=1.2,hmax=.5),sort_keys=True,separators=(',',':'))
    key=hashlib.sha256(signature.encode()).hexdigest()
    if cache is not None and key in cache:return copy.deepcopy(cache[key])
    started=time.perf_counter()
    C,mesh=rcx_field.solve(physical,[(wire_layer,-width/2,width/2),(plane_layer,-plane_halfwidth,plane_halfwidth)],planes=(),hmin=hmin,hmax=.5,ratio=1.2,margin=margin)
    value=float(-(C[0,1]+C[1,0])/2)
    if not math.isfinite(value) or value<0:raise RuntimeError('invalid line-plane capacitance')
    symmetry=float(abs(C[0,1]-C[1,0]))
    if symmetry>1e-7*max(abs(float(C[0,0])),abs(float(C[1,1])),1e-30):raise RuntimeError('Maxwell matrix symmetry check failed')
    result=dict(capacitance_fF_per_um=value,matrix_fF_per_um=C.tolist(),nodes=mesh['nodes'],free_nodes=mesh['free'],seconds=time.perf_counter()-started,hmin_um=hmin,plane_halfwidth_um=plane_halfwidth,air_top_um=physical.ztop,physical_input_key=key,physical_accuracy='not_assessed',grid_convergence='not_assessed_by_single_solve')
    if cache is not None:cache[key]=copy.deepcopy(result)
    return result


def crossing(stack,lower_layer,upper_layer,lower_width,upper_width,**options):
    """No fitted coefficients: two line/plane projections minus repeated area.

    Validity for terminals, line ends, dense screening, parallel pairs and
    complete routed networks is deliberately not inferred from this function.
    """
    if lower_layer not in stack.cond or upper_layer not in stack.cond:raise ValueError('unknown conductor')
    lower_top=stack.cond[lower_layer][1];upper_bottom=stack.cond[upper_layer][0]
    if upper_bottom<=lower_top:raise ValueError('layers must be ordered and separated')
    a=line_to_plane(stack,lower_layer,lower_width,upper_layer,**options)
    b=line_to_plane(stack,upper_layer,upper_width,lower_layer,**options)
    result=predict(lower_width=lower_width,upper_width=upper_width,lower_to_upper_plane=a['capacitance_fF_per_um'],upper_to_lower_plane=b['capacitance_fF_per_um'],lower_top=lower_top,upper_bottom=upper_bottom,dielectric_bands=stack.bands)
    result.update(lower_plane_solve=a,upper_plane_solve=b,numerical_error='Deterministic grid and domain error require separate convergence checks; zero stochastic sigma is not zero numerical error.')
    result['numerical_sigma_fF']=None
    return result


def calculate(mipt_path, request_path, output_path):
    """Calculate declared isolated scenes; no automatic routed-design coverage claim."""
    try:
        from .rcx_field import Stack
    except ImportError:
        from rcx_field import Stack
    mipt_path,request_path,output_path=map(lambda p:Path(p).resolve(),(mipt_path,request_path,output_path))
    if len({mipt_path,request_path,output_path})!=3 or output_path.exists():
        raise ValueError('existing output or input/output alias')
    source=mipt_path.read_bytes();request_bytes=request_path.read_bytes()
    request=json.loads(request_bytes.decode('utf-8'))
    if request.get('scope')!='isolated_orthogonal_crossing':
        raise ValueError('only explicitly isolated orthogonal crossings are supported')
    scenes=request.get('scenes')
    if not isinstance(scenes,list) or not scenes:
        raise ValueError('at least one scene required')
    numerical=request.get('numerical',{})
    allowed={'hmin','plane_halfwidth','margin','air_top'}
    if set(numerical)-allowed:raise ValueError('unsupported numerical option')
    stack=Stack(source.decode('utf-8'));cache={};rows=[];seen=set()
    for scene in scenes:
        if set(scene)!={'id','lower_layer','upper_layer','lower_width','upper_width'}:
            raise ValueError('unsupported or incomplete scene fields')
        name=scene['id']
        if not isinstance(name,str) or not name or name in seen:raise ValueError('empty/duplicate scene id')
        seen.add(name)
        row=crossing(stack,scene['lower_layer'],scene['upper_layer'],scene['lower_width'],scene['upper_width'],cache=cache,**numerical)
        rows.append(dict(id=name,**row))
    if source!=mipt_path.read_bytes() or request_bytes!=request_path.read_bytes():
        raise ValueError('input changed during calculation')
    report=dict(schema='rcx-isolated-crossing/v1',physical_accuracy='not_assessed',
                mipt_sha256=hashlib.sha256(source).hexdigest(),
                request_sha256=hashlib.sha256(request_bytes).hexdigest(),
                fitted_parameters=0,scope=request['scope'],rows=rows,
                complete_design_coverage=False,default_flow_changed=False)
    with output_path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
    return report


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mipt');parser.add_argument('request');parser.add_argument('output')
    args=parser.parse_args()
    report=calculate(args.mipt,args.request,args.output)
    print(json.dumps(dict(scenes=len(report['rows']),physical_accuracy=report['physical_accuracy'])))
