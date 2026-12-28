"""Exercise the bundled suite validator against complete and broken packages."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class SuiteValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        source = Path(__file__).parents[1] / 'skills/ui-ux-design-suite'
        self.root = Path(self.tmp.name) / source.name
        shutil.copytree(source, self.root, ignore=shutil.ignore_patterns('__pycache__'))

    def run_validator(self):
        return subprocess.run([sys.executable, str(self.root / 'scripts/validate_suite.py')], capture_output=True, text=True)

    def test_complete_suite_accepts_existing_wildcard_references(self):
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_declared_fallback_is_rejected(self):
        manifest = json.loads((self.root / 'manifest.json').read_text())
        child = manifest['internal_fallback_playbooks'][0]
        (self.root / 'references' / f'fallback-{child}.md').unlink()
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('missing fallback', result.stdout)

    def test_reference_inside_a_playbook_is_checked_relative_to_that_file(self):
        ref = self.root / 'references/fallback-ui-ux-qa.md'
        with ref.open('a') as out:
            out.write('\nRead `../../references/quality-bar.md`.\n')
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('broken reference', result.stdout)

    def test_index_cannot_omit_a_declared_playbook(self):
        index = self.root / 'references/capability-routing.md'
        index.write_text('# Empty routing table\n')
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('index', result.stdout)

    def test_commented_or_example_only_route_is_missing(self):
        index = self.root / 'references/capability-routing.md'
        original = index.read_text()
        route = next(line for line in original.splitlines() if '](fallback-' in line)
        for example in ['<!--\n' + route + '\n-->', '~~~md\n' + route + '\n~~~',
                        '`' + route + '`']:
            with self.subTest(example=example):
                index.write_text(original.replace(route, example))
                result = self.run_validator()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('index', result.stdout)

    def test_example_paths_do_not_require_real_files(self):
        ref = self.root / 'references/fallback-ui-ux-qa.md'
        with ref.open('a') as out:
            out.write('\n```md\n[example](missing.md)\n`./demo.md`\n```\n'
                      '<!-- [unused](old.md) -->\n`[sample](missing.md)`\n')
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_manifest_cannot_silently_drop_or_duplicate_playbooks(self):
        path = self.root / 'manifest.json'
        data = json.loads(path.read_text())
        names = data['internal_fallback_playbooks']
        for invalid in [[], names[1:], names + names[:1], None]:
            with self.subTest(invalid=invalid):
                path.write_text(json.dumps(dict(data, internal_fallback_playbooks=invalid)))
                result = self.run_validator()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('fallback', result.stdout)

if __name__ == '__main__':
    unittest.main()
