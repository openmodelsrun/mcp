import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from validate import McpValidator


class RegistryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        shutil.copytree(Path(__file__).resolve().parents[1] / 'schemas', root / 'schemas')
        self.validator = McpValidator(root)
        self.servers = root / 'servers'
        self.servers.mkdir()
        self.entry = {
            'id': 'sample', 'name': 'Sample', 'description': 'Example server',
            'author': {'name': 'Example', 'github': 'example'},
            'repository': 'https://github.com/example/sample',
            'transport': ['stdio', 'http-streaming'], 'category': 'Development',
            'tags': ['sample'], 'created_at': '2026-12-01T00:00:00Z',
            'updated_at': '2026-12-01T00:00:00Z',
        }

    def write(self, filename='sample.yaml', **overrides):
        (self.servers / filename).write_text(yaml.safe_dump({**self.entry, **overrides}))

    def test_empty_registry_and_templates_cannot_pass(self):
        self.assertFalse(self.validator.validate_all().success)
        self.write('_template.yaml')
        self.assertFalse(self.validator.validate_all().success)

    def test_metadata_only_and_explicit_connections_are_valid(self):
        self.write()
        self.assertTrue(self.validator.validate_all().success)
        for install in [
            {'url': 'https://example.org/mcp?read-only=true'},
            {'url': 'https://example.org/tenants/{tenant_id}/mcp'},
            {'command': 'sample'},
            {'command': 'npx', 'args': ['-y', '@example/server']},
        ]:
            with self.subTest(install=install):
                self.write(install=install)
                self.assertTrue(self.validator.validate_all().success)

    def test_invalid_connection_details_fail(self):
        for install in [
            {'url': 'http://example.org/mcp'}, {'url': 'https://user@example.org/mcp'},
            {'url': 'https://example.org/{tenant_id'},
            {'url': 'https://example.org/a b'}, {'command': '  '},
            {'args': ['sample']}, {'command': 'sample', 'args': [42]},
            {'command': 'uvx'}, {'command': 'npx', 'args': []},
        ]:
            with self.subTest(install=install):
                self.write(install=install)
                self.assertFalse(self.validator.validate_all().success)

    def test_all_ingested_extensions_are_checked(self):
        self.write()
        self.write('another.yml')
        report = self.validator.validate_all()
        self.assertFalse(report.success)
        self.assertEqual(report.total_files, 2)
        self.assertTrue(report.duplicate_ids)
        self.assertTrue(report.filename_errors)

    def test_invalid_timestamp_and_yaml_fail(self):
        self.write(created_at='not a timestamp')
        self.assertFalse(self.validator.validate_all().success)
        (self.servers / 'sample.yaml').write_text('id: [')
        self.assertFalse(self.validator.validate_all().success)
