from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/asic'))
import rcx_redistribute as module
SPEF='''*SPEF "IEEE 1481-1998"
*DESIGN "crossing"
*DELIMITER :
*BUS_DELIMITER [ ]
*C_UNIT 1 PF
*R_UNIT 1 OHM
*NAME_MAP
*1 A
*2 B

*D_NET *1 0.0021
*CONN
*P *1:a I
*CAP
1 *1:a 0.001
2 *1:1 0.001
3 *1:a *2:a 0.0001
*RES
1 *1:a *1:1 5
*END
*D_NET *2 0.0031
*CONN
*P *2:a O
*CAP
1 *2:a 0.001
2 *2:1 0.002
3 *2:a *1:a 0.0001
*RES
1 *2:a *2:1 10
*END
'''


class RedistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='rcx-agent-selftest-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/'source.spef';self.source.write_text(SPEF,encoding='utf-8',newline='\n')
        self.plan=self.root/'plan.json';self.target=self.root/'result.spef'
        self.data=dict(schema='rcx-explicit-crossing/v1',source_spef_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),c_unit=dict(multiplier=1.0,unit='PF'),pairs=[dict(net_a='A',net_b='B',node_a='A:1',node_b='B:1',capacitance_fF=0.25)])

    def run_plan(self,data=None):
        self.plan.write_text(json.dumps(self.data if data is None else data),encoding='utf-8')
        return module.redistribute(self.source,self.plan,self.target)

    def rejects(self,data):
        original=self.source.read_bytes()
        with self.assertRaises(ValueError):self.run_plan(data)
        self.assertFalse(self.target.exists());self.assertEqual(original,self.source.read_bytes())

    def test_preserves_ports_resistors_old_coupling_and_totals_with_duplicate_spef_cc(self):
        original=self.source.read_bytes();audit=self.run_plan()
        self.assertEqual(self.source.read_bytes(),original)
        self.assertTrue(audit['all_ports_preserved']);self.assertTrue(audit['all_resistors_preserved'])
        self.assertTrue(audit['all_existing_coupling_preserved']);self.assertTrue(audit['all_net_total_capacitances_preserved'])
        self.assertEqual(audit['physics_accuracy'],'not_assessed')
        text=self.target.read_text();self.assertIn('0.00075000000000000002',text)
        self.assertTrue(Path(str(self.target)+'.audit.json').is_file())

    def test_bad_source_hash_and_unit_rejected(self):
        for key,value in [('source_spef_sha256','0'*64),('c_unit',dict(multiplier=1,unit='FF'))]:
            data=copy.deepcopy(self.data);data[key]=value
            with self.subTest(key=key):self.rejects(data)

    def test_unknown_wrong_owner_and_same_net_rejected(self):
        for change in [dict(node_a='A:missing'),dict(node_a='B:1'),dict(net_b='A',node_b='A:a')]:
            data=copy.deepcopy(self.data);data['pairs'][0].update(change)
            with self.subTest(change=change):self.rejects(data)

    def test_nonfinite_nonpositive_and_bool_rejected(self):
        for value in [0,-0.1,float('nan'),float('inf'),True]:
            data=copy.deepcopy(self.data);data['pairs'][0]['capacitance_fF']=value
            with self.subTest(value=value):self.rejects(data)

    def test_local_ground_budget_and_cumulative_budget_rejected(self):
        data=copy.deepcopy(self.data);data['pairs'][0]['capacitance_fF']=1.1;self.rejects(data)
        data=copy.deepcopy(self.data);data['pairs'][0]['capacitance_fF']=0.7
        data['pairs'].append(dict(net_a='A',net_b='B',node_a='A:1',node_b='B:a',capacitance_fF=0.7));self.rejects(data)

    def test_duplicate_reversed_and_existing_pair_rejected(self):
        data=copy.deepcopy(self.data);data['pairs'].append(dict(net_a='B',net_b='A',node_a='B:1',node_b='A:1',capacitance_fF=0.1));self.rejects(data)
        data=copy.deepcopy(self.data);data['pairs'][0].update(node_a='A:a',node_b='B:a');self.rejects(data)

    def test_existing_output_and_source_alias_never_overwritten(self):
        self.target.write_text('sentinel')
        with self.assertRaises(ValueError):self.run_plan()
        self.assertEqual(self.target.read_text(),'sentinel')
        self.target=self.source
        with self.assertRaises(ValueError):self.run_plan()
        self.assertEqual(self.source.read_text(),SPEF)

    def test_malformed_source_duplicate_node_ownership_rejected(self):
        bad=SPEF.replace('2 *2:1 0.002','2 *1:1 0.002')
        self.source.write_text(bad);self.data['source_spef_sha256']=hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.rejects(self.data)


if __name__=='__main__':unittest.main(verbosity=2)
