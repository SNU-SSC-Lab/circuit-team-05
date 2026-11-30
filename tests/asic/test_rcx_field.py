"""Numerical invariants on synthetic stacks; no proprietary fixture required."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/asic'))
import rcx_field as field
import rcx_crossing as crossing


def stack(eps=4.):
    text=f'''base = SUB {{ zbottom = -1 thickness = 1 }}
dielectric = D1 {{ thickness = 1 eps = {eps} }}
conductor = M1 {{ thickness = .2 r_sheet = .1 }}
dielectric = D2 {{ thickness = 1 eps = {eps} }}
conductor = M2 {{ thickness = .2 r_sheet = .1 }}
dielectric = D3 {{ thickness = 2 eps = {eps} }}'''
    return field.Stack(text)


class FieldInvariants(unittest.TestCase):
    def test_uniform_dielectric_scales_every_matrix_entry(self):
        wires=[('M1',-.4,.4),('M2',-.6,.6)]
        a,_=field.solve(stack(2.),wires,hmin=.08,margin=3.)
        b,_=field.solve(stack(6.),wires,hmin=.08,margin=3.)
        field.np.testing.assert_allclose(b,3*a,rtol=1e-10,atol=1e-12)
        field.np.testing.assert_allclose(a,a.T,rtol=1e-10,atol=1e-12)
        self.assertTrue(field.np.all(a.sum(axis=1)>0))
        self.assertLess(a[0,1],0)

    def test_separate_plane_electrode_and_cached_results_are_isolated(self):
        physical=stack();before=list(physical.bands);cache={}
        opts=dict(hmin=.08,plane_halfwidth=4.,margin=3.,air_top=6.,cache=cache)
        a=crossing.line_to_plane(physical,'M1',.8,'M2',**opts)
        self.assertEqual(physical.bands,before)
        self.assertEqual(physical.ztop,4.)
        self.assertGreater(a['capacitance_fF_per_um'],0)
        a['matrix_fF_per_um'][0][1]=999
        b=crossing.line_to_plane(physical,'M1',.8,'M2',**opts)
        self.assertLess(b['matrix_fF_per_um'][0][1],0)
        crossing.line_to_plane(physical,'M1',.8,'M2',**dict(opts,hmin=.06))
        self.assertEqual(len(cache),2)

    def test_unsupported_short_and_mesh_budget_fail(self):
        for wires,options in [([('M1',0.,1.),('M1',.5,2.)],{}),
                              ([('M1',0.,1.),('M1',1.,2.)],{}),
                              ([('M1',0.,1.)],dict(max_nodes=2)),
                              ([('M1',0.,1.)],dict(hmin=True))]:
            with self.subTest(wires=wires,options=options):
                with self.assertRaises(ValueError):field.solve(stack(),wires,**options)

    def test_missing_or_nonphysical_dielectric_is_rejected(self):
        for bands in [[(0.,2.,4.),(2.1,4.,4.)],[(0.,4.,-1.)],[(0.,3.,4.)]]:
            physical=stack();physical.bands=bands
            with self.subTest(bands=bands):
                with self.assertRaises(ValueError):field.solve(physical,[('M1',0.,1.)])

    def test_request_roundtrip_hashes_scope_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);mipt=root/'stack.mipt';request=root/'request.json';output=root/'result.json'
            mipt.write_text('''base = SUB { zbottom = -1 thickness = 1 }
dielectric = D1 { thickness = 1 eps = 4 }
conductor = M1 { thickness = .2 }
dielectric = D2 { thickness = 1 eps = 4 }
conductor = M2 { thickness = .2 }
dielectric = D3 { thickness = 2 eps = 4 }''',encoding='utf-8')
            data=dict(scope='isolated_orthogonal_crossing',scenes=[dict(id='cross',lower_layer='M1',upper_layer='M2',lower_width=.8,upper_width=1.2)],numerical=dict(hmin=.08,plane_halfwidth=4.,margin=3.,air_top=6.))
            request.write_text(json.dumps(data),encoding='utf-8')
            report=crossing.calculate(mipt,request,output)
            self.assertEqual(json.loads(output.read_text()),report)
            self.assertEqual(report['mipt_sha256'],hashlib.sha256(mipt.read_bytes()).hexdigest())
            self.assertFalse(report['complete_design_coverage'])
            self.assertFalse(report['default_flow_changed'])
            self.assertIsNone(report['rows'][0]['numerical_sigma_fF'])
            preserved=output.read_bytes()
            with self.assertRaises(ValueError):crossing.calculate(mipt,request,output)
            self.assertEqual(output.read_bytes(),preserved)
            data['scope']='full_chip';request.write_text(json.dumps(data),encoding='utf-8')
            with self.assertRaises(ValueError):crossing.calculate(mipt,request,root/'unsupported.json')
            self.assertFalse((root/'unsupported.json').exists())


if __name__=='__main__':unittest.main()
