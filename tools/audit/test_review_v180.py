"""Audit-artifact integrity checks, NOT native or production-fix regressions.

Uses the frozen Phase 1 record; its generator is locked after approval.
These tests check baseline provenance/acceptance claims against recorded Git
sources. Current implementation regressions live in the other test modules.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ReviewEvidenceIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.j = json.loads((ROOT / 'tools/audit/review.json').read_text())

    def test_release_is_not_claimed(self):
        self.assertEqual(self.j['phase'], 1)
        self.assertFalse(self.j['mission_complete'])
        self.assertEqual(self.j['verdict'], 'WORKS WITH DEFECTS')
        self.assertEqual(self.j['quality_gates']['release'], 'BLOCKED')
        self.assertEqual(self.j['native_compilation'], 'UNVERIFIED')

    def test_baseline_production_hashes_match_recorded_commit(self):
        for file, digest in self.j['production_sha256'].items():
            with self.subTest(file=file):
                self.assertEqual(hashlib.sha256(subprocess.check_output(['git','show',self.j['baseline_commit']+':'+file], cwd=ROOT)).hexdigest(), digest)

    def test_baseline_native_inventory_is_complete_and_not_passed(self):
        actual = set(subprocess.check_output(['git','ls-tree','-r','--name-only',self.j['baseline_commit'],'Scripts/QSMC'], cwd=ROOT, text=True).splitlines())
        rows = self.j['native_tests']
        self.assertEqual({r['file'] for r in rows}, actual)
        for row in rows:
            self.assertEqual(row['result'], 'UNVERIFIED')
            self.assertIsNone(row['stdout'])
            self.assertTrue(row['exact_run_instructions'])
        self.assertEqual(sum(r['group'] != 'additional' for r in rows), 32)

    def test_include_edges_resolve(self):
        graph = self.j['graph']
        self.assertFalse(graph['cycles'])
        self.assertFalse(graph['unresolved_includes'])
        self.assertEqual(set(graph['layers'].values()), set(range(1, 10)))
        for edge in graph['include_edges']:
            self.assertTrue((ROOT / edge['to']).is_file(), edge)

    def test_input_contract_matches_current_declarations(self):
        text = (ROOT / 'Indicators/QSMC_SmcVpEngine.mq5').read_text()
        parsed = re.findall(r'^input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);', text, re.M)
        stored = [(x['type'], x['name'], x['default']) for x in self.j['input_contract']]
        self.assertEqual([(t, n, d.strip()) for t, n, d in parsed], stored)
        self.assertEqual(len(stored), 14)

    def test_source_scalar_domain_and_properties(self):
        tree = self.j['tree']
        self.assertEqual(len(tree['tree_vectors']), 54)
        self.assertEqual(len(tree['decision_vectors']), 81)
        self.assertEqual(tree['uncovered_legal_vectors'], 0)
        self.assertFalse(tree['symmetry_counterexamples'])
        self.assertFalse(tree['monotonicity_counterexamples'])
        self.assertFalse(tree['random_counterexamples'])
        self.assertEqual(tree['random_seed'], 170)
        self.assertEqual(tree['random_monotonicity_trials'], 10000)

    def test_migration_evidence_is_counted_not_assumed(self):
        decision = self.j['architectural_decision']
        self.assertEqual(len(decision['counterexamples']), decision['differing_legal_vectors'])
        self.assertEqual(decision['differing_legal_vectors'], 24)
        self.assertFalse(decision['confirmation_required'])
        self.assertEqual(decision['approval']['status'], 'APPROVED')
        for row in decision['counterexamples']:
            self.assertNotEqual(row['tree'][0], row['assemble_HTF_neutral'][0])

    def test_baseline_defects_and_native_gaps_are_not_marked_fixed(self):
        defects = self.j['known_defects']
        self.assertTrue({f'D{i}' for i in range(1, 10)}.issubset({r['id'] for r in defects}))
        self.assertEqual(next(r for r in defects if r['id'] == 'D7')['status'], 'REFUTED')
        for row in defects:
            self.assertIsNone(row['after_fix_result'])
            self.assertTrue(row['root_cause'])
            self.assertTrue(row['regression_test'])
        performance = self.j['native_performance']
        self.assertEqual(performance['status'], 'UNVERIFIED')
        self.assertIsNone(performance['XAUUSD_ms'])
        self.assertIsNone(performance['BTCUSD_ms'])

    def test_mutation_limits_are_preserved(self):
        rows = self.j['mutations']
        self.assertEqual(len(rows), 10)
        self.assertEqual(len({r['id'] for r in rows}), 10)
        self.assertTrue(all(any(r['changed_vectors'].values()) for r in rows))
        # Scope is scalar adapter + existing assertions, never native MT5.
        self.assertTrue(self.j['scalar_source_adapter'])

    def test_native_model_and_checker_evidence_remain_distinct(self):
        self.assertEqual(len(self.j['harness_expectations']), 216)
        self.assertEqual(self.j['commands']['reference_harness']['exit_code'], 0)
        self.assertEqual(self.j['commands']['static_checker']['exit_code'], 0)
        self.assertEqual(self.j['corrected_checker']['fails'], 24)
        self.assertEqual(len(self.j['reproductions']['twenty_recorded_scenarios']), 20)
        self.assertEqual(self.j['commands']['production_diff']['stdout'], '')

    def test_safety_scan_has_explicit_limits(self):
        safety = self.j['safety']
        self.assertFalse(safety['executable_MQL_hits'])
        self.assertTrue(safety['literal_occurrences'])
        self.assertTrue(safety['exclusion'])
        self.assertTrue(all('classification' in r and r['context'] for r in safety['literal_occurrences']))

    def test_deliverable_links_exist(self):
        for file in ['docs/QSMC_v1.80_Review.md', 'docs/QSMC_v1.80_Architecture.md',
                     'docs/QSMC_v1.80_Definition_of_Done.md', 'CHANGELOG.md']:
            self.assertTrue((ROOT / file).is_file())


if __name__ == '__main__':
    unittest.main()
