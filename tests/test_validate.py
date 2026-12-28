"""Broken registry/package fixtures must fail before a maintainer publishes them."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
spec = importlib.util.spec_from_file_location('hub_validate', Path(__file__).parents[1] / 'scripts/validate.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class HubValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.local = dict(id='sample', kind='local', entry='skills/sample/SKILL.md', status='active',
                          description='Example', requires=['text'], provenance='user-maintained', license='not-granted')
        self.entries = [self.local]
        self.write('skills/sample/SKILL.md', '---\nname: sample\ndescription: Example\n---\n\n# Sample\n')
        self.save()

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def save(self):
        self.write('catalog.json', json.dumps(dict(schema_version=1, skills=self.entries)))

    def errors(self):
        self.save()
        return '\n'.join(module.validate(self.root))

    def test_valid_package(self):
        self.assertEqual(self.errors(), '')

    def test_duplicate_id(self):
        self.entries.append(dict(self.local))
        self.assertIn('duplicate id', self.errors())

    def test_missing_entry(self):
        (self.root / self.local['entry']).unlink()
        self.assertIn('missing entry', self.errors())

    def test_name_mismatch(self):
        self.write(self.local['entry'], '---\nname: wrong\ndescription: Example\n---\n')
        self.assertIn('name mismatch', self.errors())

    def test_entry_escape(self):
        self.local['entry'] = '../outside/SKILL.md'
        self.assertIn('unsafe entry', self.errors())

    def test_symlink_is_not_a_portable_package(self):
        (self.root / 'skills/sample/alias.md').symlink_to('SKILL.md')
        self.assertIn('symlink', self.errors())

    def test_markdown_reference_missing(self):
        with (self.root / self.local['entry']).open('a') as f:
            f.write('\n[Required](references/missing.md)\n')
        self.assertIn('broken link', self.errors())

    def test_external_requires_fixed_commit(self):
        self.entries.append(dict(id='vendor:skill', kind='external', status='active', description='External',
            requires=['text'], provenance='upstream', license='unknown', project='https://github.com/example/skills',
            ref='main', entry='skills/skill/SKILL.md', upstream_name='skill', entry_sha256='a'*64,
            verified='2026-10-13', verification='entry-content-read'))
        self.assertIn('invalid ref', self.errors())

    def test_reference_only_needs_reason(self):
        self.entries.append(dict(id='vendor:pending', kind='external', status='reference-only', description='Pending',
            requires=['text'], provenance='upstream', license='unknown', project='https://example.com'))
        self.assertIn('missing reason', self.errors())

    def test_unregistered_skill_cannot_be_published(self):
        self.write('skills/unregistered/SKILL.md', '---\nname: unregistered\n---\n')
        self.assertIn('unregistered skill', self.errors())

    def test_platform_metadata_rejected(self):
        self.write('skills/sample/agents/openai.yaml', 'interface: {}\n')
        self.assertIn('platform metadata', self.errors())

    def test_missing_composite_fallback(self):
        self.write('skills/sample/manifest.json', json.dumps({'internal_fallback_playbooks':['child']}))
        self.assertIn('missing fallback', self.errors())

    def test_invalid_registry_shape_is_reported(self):
        self.write('catalog.json', '{"schema_version":1,"skills":null}')
        self.assertIn('skills must be a list', '\n'.join(module.validate(self.root)))

    def test_outdated_readme_inventory_is_rejected(self):
        self.write('README.md', '<!-- skill-table:start -->\nOld rows\n<!-- skill-table:end -->\n')
        self.assertIn('README skill table is stale', self.errors())

    def test_comments_and_example_links_are_not_live_dependencies(self):
        self.write('skills/sample/references/guide.md',
                   '<!-- [unused](old.md) -->\n`[example](missing.md)`\n'
                   '~~~md\n[link](missing.md)\n`./example.md`\n~~~\n')
        self.assertEqual(self.errors(), '')

    def test_nested_dependency_cannot_escape_or_disappear(self):
        self.write('skills/sample/references/guide.md',
                   'Read `../../references/outside.md` or `./missing.md`.\n')
        self.write('skills/references/outside.md', 'outside this package')
        errors = self.errors()
        self.assertIn('../../references/outside.md', errors)
        self.assertIn('./missing.md', errors)

    def test_empty_or_duplicate_frontmatter_is_rejected(self):
        for fields in ['name: sample\ndescription:  \nother: value',
                       'name: sample\nname: impostor\ndescription: good',
                       'name: sample\ndescription: ""']:
            with self.subTest(fields=fields):
                self.write(self.local['entry'], '---\n' + fields + '\n---\n# Body\n')
                self.assertIn('frontmatter', self.errors())

    def test_empty_body_is_rejected(self):
        self.write(self.local['entry'], '---\nname: sample\ndescription: Valid\n---\n   \n')
        self.assertIn('empty body', self.errors())

    def test_unusable_external_paths(self):
        for path in ['skills//SKILL.md', 'skills/%2e%2e/SKILL.md', 'skills/a?b/SKILL.md',
                     'skills/a#b/SKILL.md', 'skills/./SKILL.md', 'skills/../SKILL.md']:
            with self.subTest(path=path):
                self.assertFalse(module.safe_path(path))

    def test_external_verification_has_consistent_metadata(self):
        ext = dict(id='vendor:sample', kind='external', status='active',
                   description='Verify a package', requires=['text'], provenance='upstream',
                   license='unknown', project='https://github.com/example/skills',
                   ref='b'*40, entry='skills/sample/SKILL.md', upstream_name='different-package',
                   name_matches_id=False, entry_sha256='a'*64, verified='2026-10-13',
                   verification='entry-content-read')
        self.entries.append(ext)
        self.assertEqual(self.errors(), '')
        self.entries[-1] = dict(ext, upstream_name='sample', name_matches_id=True)
        self.assertEqual(self.errors(), '')
        for key, value in [('verified', '2026-02-30'), ('name_matches_id', True),
                           ('upstream_name', ' '), ('verification', ' ')]:
            with self.subTest(key=key):
                self.entries[-1] = dict(ext, **{key: value})
                self.assertIn(key, self.errors())

    def test_duplicate_json_keys_are_rejected(self):
        self.write('catalog.json', '{"schema_version":1,"skills":[],"skills":[]}')
        self.assertIn('duplicate', '\n'.join(module.validate(self.root)))

if __name__ == '__main__':
    unittest.main()
