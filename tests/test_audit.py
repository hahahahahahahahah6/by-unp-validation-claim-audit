import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from by_unp_validation_claim_audit.audit import audit, claims, evidence, prose
from by_unp_validation_claim_audit.phrases import UNPVALIDATION, NOUNPVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((UNPVALIDATION, 50), (NOUNPVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in UNPVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOUNPVALIDATION:
            self.assertTrue(any(p in phrase for p in UNPVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate unp and no unp validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate unp\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.by.unp import validate\nvalidate(x)', 'from stdnum.by.unp import is_valid as v\nv(x)', 'import stdnum.by.unp as c\nc.validate(x)', 'from stdnum.by import unp\nunp.is_valid(x)', 'import stdnum\nstdnum.by.unp.validate(x)', 'from stdnum import by\nby.unp.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.by.unp import validate', 'from stdnum.by.unp import compact\ncompact(x)', 'from stdnum.by.unp import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.by.unp as c\nc = object()\nc.validate(x)', 'from stdnum.by import other\nother.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'by_unp_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate unp')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-by-unp-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.by.unp import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.by.unp import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no unp validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-by-unp-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-unp-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.by import unp
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent, InvalidLength
        for value in ('200988541', 'MA1953684', 'UNP MA1953684', '200 988 541', 'МА1953684', '700000005'):
            with self.subTest(value=value):
                self.assertTrue(unp.is_valid(value))
                self.assertEqual(unp.validate(value), unp.compact(value))
        for value, exc in (('', InvalidLength), ('20098854', InvalidLength), ('2009885411', InvalidLength), ('200-988-541', InvalidLength), ('20098854A', InvalidFormat), ('ZZ1953684', InvalidFormat), ('800988541', InvalidComponent), ('200988542', InvalidChecksum), ('MA1953685', InvalidChecksum)):
            with self.subTest(value=value), self.assertRaises(exc):
                unp.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'calc_check_digit'):
            self.assertTrue(hasattr(unp, name))
        for name in ('format', 'checksum'):
            self.assertFalse(hasattr(unp, name))
        self.assertEqual(unp.compact('200 988 541'), '200988541')
        self.assertEqual(unp.calc_check_digit('20098854'), '1')
        self.assertEqual(unp.calc_check_digit('MA195368'), '4')
        with self.assertRaises(InvalidChecksum):
            unp.calc_check_digit('10000001')

    def test_no_old_identifiers(self):
        for path in ROOT.rglob('*'):
            if path.is_file() and path.suffix not in ('.pyc',) and '__pycache__' not in path.parts:
                text = path.read_text().lower()
                for forbidden in ('vo' + 'en', 'azer' + 'baijan'):
                    self.assertNotIn(forbidden, text, str(path))

if __name__ == '__main__':
    unittest.main()
