import importlib.util
from pathlib import Path
import unittest

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/asic'))
import rcx_crossing as model


class PhysicalLimits(unittest.TestCase):
    def arguments(self):
        return dict(lower_width=.8,upper_width=1.2,lower_to_upper_plane=.15,
                    upper_to_lower_plane=.2,lower_top=1.,upper_bottom=2.,
                    dielectric_bands=[(0.,3.,4.)])

    def test_pure_parallel_plate_is_not_counted_twice(self):
        a=self.arguments();k=model.EPS0_FF_PER_UM*4
        a['lower_to_upper_plane']=k*a['lower_width'];a['upper_to_lower_plane']=k*a['upper_width']
        self.assertAlmostEqual(model.predict(**a)['capacitance_fF'],k*.8*1.2)

    def test_reciprocal_width_and_projection_exchange(self):
        a=self.arguments();before=model.predict(**a)
        a['lower_width'],a['upper_width']=a['upper_width'],a['lower_width']
        a['lower_to_upper_plane'],a['upper_to_lower_plane']=a['upper_to_lower_plane'],a['lower_to_upper_plane']
        self.assertAlmostEqual(model.predict(**a)['capacitance_fF'],before['capacitance_fF'])

    def test_dielectric_partition_does_not_change_physics(self):
        a=self.arguments();before=model.predict(**a)
        a['dielectric_bands']=[(0.,1.4,4.),(1.4,1.8,4.),(1.8,3.,4.)]
        self.assertAlmostEqual(model.predict(**a)['capacitance_fF'],before['capacitance_fF'])

    def test_series_dielectrics_use_harmonic_effective_permittivity(self):
        self.assertAlmostEqual(model.dielectric_series_integral(1.,2.,[(0.,1.5,2.),(1.5,3.,8.)]),.5/2+.5/8)

    def test_numerical_uncertainty_is_propagated_separately(self):
        a=self.arguments();a.update(lower_plane_sigma=.01,upper_plane_sigma=.02)
        r=model.predict(**a)
        self.assertAlmostEqual(r['numerical_sigma_fF'],(.012**2+.016**2)**.5)
        self.assertEqual(r['physical_accuracy'],'not_assessed')

    def test_invalid_or_uncovered_geometry_is_rejected(self):
        for patch in [dict(lower_width=0),dict(upper_width=float('nan')),
                      dict(lower_to_upper_plane=-.1),dict(lower_width=True),
                      dict(lower_width=1e308,upper_width=1e308),
                      dict(upper_bottom=1.),dict(dielectric_bands=[(0.,1.5,4.)]),
                      dict(dielectric_bands=[(0.,1.7,4.),(1.6,3.,4.)]),
                      dict(dielectric_bands=[(0.,1.4,4.),(1.6,3.,4.)]),
                      dict(lower_to_upper_plane=0.,upper_to_lower_plane=0.)]:
            with self.subTest(patch=patch):
                a=self.arguments();a.update(patch)
                with self.assertRaises(ValueError):model.predict(**a)


if __name__=='__main__':unittest.main()
