"""Simple regression checks against real data (run: python -m unittest discover -s tests)."""
import importlib.util
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('spending_analysis',ROOT/'analysis/spending_analysis.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class CMSAnalysisTests(unittest.TestCase):
    def test_overall_rows_and_years(self):
        raw,long=m.source_data()
        self.assertEqual(len(long),15)
        self.assertEqual(set(long.drug),set(m.BRANDS))
        self.assertEqual(set(long.year),set(m.YEARS))
        self.assertTrue((long.claims>0).all())
        self.assertTrue((long.spending>0).all())

    def test_decomposition_identity(self):
        _,long=m.source_data()
        dc=m.decompose(long)
        self.assertTrue(np.allclose(dc.volume_effect_symmetric+dc.per_fill_effect_symmetric,
                                    dc.delta_spending,rtol=1e-12,atol=1e-3))
        self.assertTrue(np.allclose(dc.volume_effect_base2020+dc.per_fill_effect_base2024,
                                    dc.delta_spending,rtol=1e-12,atol=1e-3))

if __name__=='__main__':unittest.main()
