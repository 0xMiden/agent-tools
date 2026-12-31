import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('agent_tools', ROOT / 'scripts/agent_tools.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)

PENDING_DOCS = {
    'version': '0.19', 'channel': 'stable', 'status': 'pending', 'source': None, 'snapshot_commit': None,
    'last_published': {'version': '0.17', 'channel': 'stable', 'source': 'https://github.com/0xMiden/docs/pull/378',
                       'snapshot_commit': '629509d544c8d4015318ece0da20051736959a47'},
}
PUBLISHED_DOCS = {
    'version': '0.19', 'channel': 'stable', 'status': 'published',
    'source': 'https://example.invalid/docs/0.19', 'snapshot_commit': 'a' * 40,
}


def write_lock(path, packages):
    path.write_text(''.join(f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
                            for name, version in packages.items()))


class ConsumerAcceptance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.data = cli.catalog()
        guide = b'Published guide for test fixture\n'
        skill = b'---\nname: web-client-usage\ndescription: Fixture\n---\nTest guidance.\n'
        hashed = lambda b: hashlib.sha256(b).hexdigest()
        self.data['release']['web_packages'] = {'@miden-sdk/miden-sdk': {'version': '0.19.1', 'context': {'AGENTS.md': hashed(guide), 'skills/web-client-usage/SKILL.md': hashed(skill)}}}
        pkg = self.project / 'node_modules/@miden-sdk/miden-sdk'
        (pkg / 'skills/web-client-usage').mkdir(parents=True)
        (pkg / 'package.json').write_text(json.dumps({'name': '@miden-sdk/miden-sdk', 'version': '0.19.1'}))
        (pkg / 'AGENTS.md').write_bytes(guide)
        (pkg / 'skills/web-client-usage/SKILL.md').write_bytes(skill)
        copied = self.project / '.claude/skills/web-client-usage/SKILL.md'
        copied.parent.mkdir(parents=True)
        copied.write_bytes(skill)
        (self.project / 'package.json').write_text(json.dumps({'dependencies': {'@miden-sdk/miden-sdk': '0.19.1'}, 'scripts': {'prepare': 'miden-skills sync || exit 0'}}))
        (self.project / 'package-lock.json').write_text(json.dumps({'lockfileVersion': 3, 'packages': {'node_modules/@miden-sdk/miden-sdk': {'version': '0.19.1'}}}))
        (self.project / 'AGENTS.md').write_text('node_modules/@miden-sdk/miden-sdk/AGENTS.md\n')
        (self.project / 'CLAUDE.md').write_text('@AGENTS.md\n')

    def check(self, profile='web', version='0.19', channel='stable', agent='claude'):
        return cli.check_consumer(self.project, self.data, profile, version, channel, agent)

    def test_installed_context_success_reports_artifact_hashes_and_limits(self):
        result = self.check()
        self.assertTrue(result['valid'])
        self.assertEqual(result['packages']['@miden-sdk/miden-sdk']['version'], '0.19.1')
        self.assertFalse(result['hook_execution_verified'])
        self.assertFalse(result['docs_live_verified'])

    def catalog_with_docs(self, docs):
        # The temporary Claude directory already contains a complete fixture skill.
        bundle = self.project / '.claude'
        (bundle / 'release.json').write_text(json.dumps(self.data['release'] | {'docs': docs}))
        with patch.object(cli, 'ROOT', bundle):
            return cli.catalog()

    def test_docs_context_before_and_after_publication(self):
        for docs in (PENDING_DOCS, PUBLISHED_DOCS):
            with self.subTest(status=docs['status']):
                self.data = self.catalog_with_docs(docs)
                result = self.check()
                self.assertEqual(result['docs'], docs)
                self.assertFalse(result['docs_live_verified'])
                context = cli.context(self.data, self.data['entries'], 'codex')
                self.assertIn('Documentation target: 0.19 stable.', context)
                if docs['status'] == 'pending':
                    self.assertIn('Publication pending. Last published stable docs: 0.17.', context)
                else:
                    self.assertNotIn('Publication pending.', context)
                    self.assertNotIn('Last published stable docs:', context)

    def test_wrong_docs_channel_is_not_accepted_as_release_context(self):
        with self.assertRaisesRegex(ValueError, 'docs channel'):
            self.check(channel='current')

    def test_wrong_docs_version_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, 'docs version'):
            self.check(version='0.17')

    def test_installed_package_version_mismatch_is_actionable(self):
        path = self.project / 'node_modules/@miden-sdk/miden-sdk/package.json'
        path.write_text(json.dumps({'name': '@miden-sdk/miden-sdk', 'version': '0.19.0'}))
        with self.assertRaisesRegex(ValueError, 'version mismatch'):
            self.check()

    def test_installed_guide_must_match_published_artifact_not_just_exist(self):
        (self.project / 'node_modules/@miden-sdk/miden-sdk/AGENTS.md').write_text('stale guide')
        with self.assertRaisesRegex(ValueError, 'context mismatch'):
            self.check()

    def test_missing_published_context_fails(self):
        (self.project / 'node_modules/@miden-sdk/miden-sdk/skills/web-client-usage/SKILL.md').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing context'):
            self.check()

    def test_missing_copied_context_fails_even_with_prepare_declared(self):
        (self.project / '.claude/skills/web-client-usage/SKILL.md').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing synced context'):
            self.check()

    def test_modified_copied_context_fails(self):
        (self.project / '.claude/skills/web-client-usage/SKILL.md').write_text('stale copy')
        with self.assertRaisesRegex(ValueError, 'Synced context mismatch'):
            self.check()

    def test_missing_agent_pointer_is_actionable(self):
        (self.project / 'AGENTS.md').write_text('unrelated instructions')
        with self.assertRaisesRegex(ValueError, 'AGENTS.md pointer'):
            self.check()

    def test_missing_claude_import_is_actionable(self):
        (self.project / 'CLAUDE.md').write_text('unrelated instructions')
        with self.assertRaisesRegex(ValueError, 'CLAUDE.md'):
            self.check()

    def test_optional_adapter_checks_transitive_locks_and_direct_pins(self):
        parent = '@miden-sdk/miden-wallet-adapter-miden'
        base = '@miden-sdk/miden-wallet-adapter-base'
        packages = self.data['release']['web_packages']
        guide = b'Wallet guide\n'
        for name in (parent, base):
            packages[name] = {'version': '0.19.1', 'optional': True,
                              'context': {'AGENTS.md': hashlib.sha256(guide).hexdigest()}}
        self.assertNotIn(base, self.check()['packages'])

        lock = self.project / 'package-lock.json'
        locked = json.loads(lock.read_text())
        direct = self.project / 'package.json'
        manifest = json.loads(direct.read_text())
        manifest['dependencies'][parent] = '0.19.1'
        direct.write_text(json.dumps(manifest))
        for name, dependencies in [(parent, {base: '0.19.1'}), (base, {})]:
            locked['packages']['node_modules/' + name] = {'version': '0.19.1'}
            lock.write_text(json.dumps(locked))
            installed = self.project / 'node_modules' / name
            installed.mkdir()
            (installed / 'package.json').write_text(json.dumps(
                {'name': name, 'version': '0.19.1', 'dependencies': dependencies}))
            (installed / 'AGENTS.md').write_bytes(guide)
            if name == parent:
                with self.assertRaisesRegex(ValueError, 'Missing lock entry'):
                    self.check()
        self.assertIn(base, self.check()['packages'])
        manifest['dependencies'][base] = '^0.19.1'
        direct.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'must pin'):
            self.check()

        # optionalDependencies overrides dependencies, even for an installed adapter.
        del manifest['dependencies'][base]
        for manager in ('npm', 'yarn'):
            if manager == 'yarn':
                lock.unlink()
                (self.project / 'yarn.lock').write_text('# yarn lockfile v1\n' + ''.join(
                    f'"{name}@0.19.1":\n  version "0.19.1"\n' for name in packages))
            for direct_pin, optional_pin in [(None, '^0.19.1'), ('0.19.1', '^0.19.1'), ('^0.19.1', '0.19.1')]:
                with self.subTest(manager=manager, direct=direct_pin, optional=optional_pin):
                    manifest['dependencies'].pop(parent, None)
                    if direct_pin:
                        manifest['dependencies'][parent] = direct_pin
                    manifest['optionalDependencies'] = {parent: optional_pin}
                    direct.write_text(json.dumps(manifest))
                    if optional_pin.startswith('^'):
                        with self.assertRaisesRegex(ValueError, 'must pin'):
                            self.check()
                    else:
                        self.assertIn(parent, self.check()['packages'])

        (self.project / 'node_modules' / parent / 'package.json').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing .*installed package'):
            self.check()

    def test_missing_prepare_is_actionable(self):
        (self.project / 'package.json').write_text(json.dumps({'dependencies': {'@miden-sdk/miden-sdk': '0.19.1'}}))
        with self.assertRaisesRegex(ValueError, 'prepare'):
            self.check()

    def test_lock_mismatch_is_not_hidden_by_installed_package(self):
        (self.project / 'package-lock.json').write_text(json.dumps({'lockfileVersion': 3, 'packages': {'node_modules/@miden-sdk/miden-sdk': {'version': '0.19.0'}}}))
        with self.assertRaisesRegex(ValueError, 'Lock version mismatch'):
            self.check()

    def test_npm_shrinkwrap_takes_precedence(self):
        lock = self.project / 'package-lock.json'
        shrinkwrap = self.project / 'npm-shrinkwrap.json'
        current = json.loads(lock.read_text())
        stale = json.loads(lock.read_text())
        stale['packages']['node_modules/@miden-sdk/miden-sdk']['version'] = '0.19.0'
        shrinkwrap.write_text(json.dumps(stale))
        with self.assertRaisesRegex(ValueError, 'Lock version mismatch'):
            self.check()
        shrinkwrap.write_text(json.dumps(current))
        lock.write_text(json.dumps(stale))
        self.assertTrue(self.check()['valid'])
        lock.unlink()
        self.assertTrue(self.check()['valid'])

    def test_rust_tuple_from_actual_locked_packages(self):
        (self.project / 'Cargo.lock').write_text('version = 4\n\n[[package]]\nname = "miden-client"\nversion = "0.19.1"\n\n[[package]]\nname = "miden-protocol"\nversion = "0.19.0"\n\n[[package]]\nname = "miden-core"\nversion = "0.36.7"\n')
        for toolchain, valid in [
            ('[toolchain]\nchannel = "0.19.0"\n', True),
            ("[toolchain]\n  channel = '0.19.0' # release pin\n", True),
            ('[metadata]\nchannel = "0.16.0"\n[toolchain]\nchannel = "0.19.0"\n', True),
            ('[metadata]\nchannel = "0.19.0"\n[toolchain]\nchannel = "0.16.0"\n', False),
            ('[toolchain]\nchannel = "beta"\n', False),
            ('[toolchain]\nchannel = "0.17.0"\n', False),
            ('channel = "0.19.0"\n', False),
        ]:
            with self.subTest(toolchain=toolchain):
                (self.project / 'miden-toolchain.toml').write_text(toolchain)
                if valid:
                    result = self.check(profile='rust')
                    self.assertTrue(result['valid'])
                    self.assertEqual(result['toolchain'], '0.19.0')
                    self.assertEqual(result['network_toolchain_status'], 'published')
                    self.assertFalse(result['toolchain_components_verified'])
                    self.assertFalse(result['compiler_execution_verified'])
                else:
                    with self.assertRaisesRegex(ValueError, 'toolchain channel mismatch'):
                        self.check(profile='rust')

    def test_contract_toolchain_is_separate_from_the_host(self):
        host = {'miden-client': '0.19.1', 'miden-client-sqlite-store': '0.19.1',
                'miden-protocol': '0.19.0', 'miden-core': '0.36.7'}
        write_lock(self.project / 'Cargo.lock', host)
        pin = self.project / 'miden-toolchain.toml'
        tools = ('[toolchain]\nchannel = "0.17.0"\nprofile = "empty"\n'
                 'components = ["midenc", "cargo-miden", "core", "protocol"]\n')
        pin.write_text(tools)
        self.assertEqual(self.check(profile='rust')['toolchain'], '0.17.0')
        pin.write_text(tools.replace('0.17.0', '0.19.0'))
        with self.assertRaisesRegex(ValueError, 'expected 0.17.0 for contract compilation'):
            self.check(profile='rust')
        contract = self.project / 'contracts/counter-account'
        contract.mkdir(parents=True)
        (contract / 'Cargo.toml').write_text('[dependencies]\nmiden = "0.15.0"\n')
        (contract / 'miden-project.toml').write_text('[package]\nname = "counter-account"\n')
        pin.write_text('[toolchain]\nchannel = "0.19.0"\n')
        with self.assertRaisesRegex(ValueError, 'expected 0.17.0 for contract compilation'):
            self.check(profile='rust')
        pin.write_text('[toolchain]\nchannel = "0.17.0"\n')
        self.assertEqual(self.check(profile='rust')['packages'], host)
        pin.write_text(tools)
        for name, extra in [('counter-account', {'miden-sdk-build-script-support': '0.15.0'}), ('bank-account', {})]:
            with self.subTest(contract=name), tempfile.TemporaryDirectory(dir=self.project / 'contracts') as directory:
                lock = Path(directory) / 'Cargo.lock'
                guest = {'miden': '0.15.0', 'miden-protocol': '0.17.1', 'miden-core': '0.35.0'} | extra
                write_lock(lock, guest)
                result = self.check(profile='rust')
                self.assertEqual(result['packages'], host | {'miden': '0.15.0'} | extra)
                self.assertFalse(result['compiler_execution_verified'])
                for crate, version in [('miden', '0.14.0'), ('midenc', '0.10.0'), ('cargo-miden', '0.10.0')]:
                    write_lock(lock, guest | {crate: version})
                    with self.assertRaisesRegex(ValueError, f'Cargo version mismatch for {crate} '):
                        self.check(profile='rust')

    def template_contracts(self):
        write_lock(self.project / 'Cargo.lock', {'miden-client': '0.19.1', 'miden-protocol': '0.19.0',
                                                 'miden-core': '0.36.7'})
        (self.project / 'miden-toolchain.toml').write_text('[toolchain]\nchannel = "0.17.0"\n')
        contracts = self.project / 'contracts'
        for name in ('counter-account', 'increment-note'):
            directory = contracts / name
            directory.mkdir(parents=True)
            (directory / 'miden-project.toml').write_text(f'[package]\nname = "{name}"\n')
            (directory / 'Cargo.toml').write_text(
                '[dependencies]\nmiden = "0.15.0"\n[build-dependencies]\n'
                'miden-sdk-build-script-support = { version = "0.15.0" }\n')
        return contracts

    def test_contract_channel_follows_the_nearest_toolchain_file(self):
        contracts = self.template_contracts()
        root = self.project / 'miden-toolchain.toml'
        shared = contracts / root.name
        guest = root.read_text()
        client = '[toolchain]\nchannel = "0.19.0"\ncomponents = ["client"]\n'
        shared.write_text(client)
        with self.assertRaisesRegex(ValueError, 'contracts/miden-toolchain.toml'):
            self.check(profile='rust')
        root.write_text(client)
        shared.write_text(guest)
        self.assertEqual(self.check(profile='rust')['toolchain'], '0.17.0')
        root.write_text(client.replace('0.19.0', '0.17.0'))
        with self.assertRaisesRegex(ValueError, 'client and network tools'):
            self.check(profile='rust')
        root.unlink()
        self.assertEqual(self.check(profile='rust')['toolchain'], '0.17.0')
        (contracts / 'counter-account' / root.name).write_text(guest)
        (contracts / 'increment-note' / root.name).write_text(client)
        with self.assertRaisesRegex(ValueError, 'increment-note/miden-toolchain.toml'):
            self.check(profile='rust')

    def test_contract_locks_are_checked_independently(self):
        contracts = self.template_contracts()
        guest = {'miden': '0.15.0', 'miden-sdk-build-script-support': '0.15.0'}
        self.assertEqual(self.check(profile='rust')['unverified_contracts'],
                         ['contracts/counter-account', 'contracts/increment-note'])
        write_lock(contracts / 'counter-account/Cargo.lock', guest)
        self.assertEqual(self.check(profile='rust')['unverified_contracts'], ['contracts/increment-note'])
        lock = contracts / 'increment-note/Cargo.lock'
        for crate in guest:
            with self.subTest(crate=crate):
                write_lock(lock, {key: value for key, value in guest.items() if key != crate})
                with self.assertRaisesRegex(ValueError, 'increment-note/Cargo.lock'):
                    self.check(profile='rust')
                write_lock(lock, guest | {crate: '0.14.0'})
                with self.assertRaisesRegex(ValueError, f'Cargo version mismatch for {crate} '):
                    self.check(profile='rust')
        write_lock(lock, guest)
        self.assertEqual(self.check(profile='rust')['unverified_contracts'], [])

    def masm_host(self, direct=True):
        lock = self.project / 'Cargo.lock'
        write_lock(lock, {'miden-client': '0.19.1', 'miden-protocol': '0.19.0',
                          'miden-core': '0.36.7', 'miden-assembly': '0.36.7'})
        with lock.open('a') as f:
            f.write('[[package]]\nname = "host"\nversion = "0.1.0"\ndependencies = ["miden-assembly"]\n')
            if not direct:
                f.write('source = "registry+https://example.invalid/index"\n')
        for name in ('account', 'note'):
            directory = self.project / 'contracts' / name
            directory.mkdir(parents=True)
            (directory / 'miden-project.toml').write_text('[lib]\npath = "main.masm"\n')
            (directory / 'main.masm').write_text('pub proc run()\n    push.1\nend\n')
        return self.project / 'contracts/note'

    def test_native_masm_uses_the_host_without_a_guest_compiler(self):
        note = self.masm_host()
        result = self.check(profile='rust')
        self.assertIsNone(result['toolchain'])
        self.assertEqual(result['masm_manifests'], ['contracts/account/miden-project.toml',
                                                    'contracts/note/miden-project.toml'])
        self.assertFalse(result['assembly_execution_verified'])
        write_lock(note / 'Cargo.lock', {'miden': '0.14.0'})
        self.assertEqual(self.check(profile='rust'), result)
        (note / 'Cargo.toml').write_text('[dependencies]\nmiden = "0.15.0"\n')
        with self.assertRaisesRegex(ValueError, 'Cargo version mismatch for miden '):
            self.check(profile='rust')

    def test_native_masm_requires_locked_assembler_and_source(self):
        note = self.masm_host()
        lock = self.project / 'Cargo.lock'
        original = lock.read_text()
        lock.write_text(original.replace('name = "miden-assembly"', 'name = "other"'))
        with self.assertRaisesRegex(ValueError, 'miden-assembly'):
            self.check(profile='rust')
        lock.write_text(original)
        (note / 'main.masm').unlink()
        with self.assertRaisesRegex(ValueError, 'main.masm'):
            self.check(profile='rust')

    def test_native_masm_preserves_explicit_pins_and_rust_guests(self):
        note = self.masm_host()
        pin = self.project / 'miden-toolchain.toml'
        pin.write_text('[toolchain]\nchannel = "beta"\n')
        with self.assertRaisesRegex(ValueError, 'client and network tools'):
            self.check(profile='rust')
        pin.unlink()
        (note / 'Cargo.toml').write_text('[dependencies]\nmiden = "0.15.0"\n')
        with self.assertRaisesRegex(ValueError, 'Missing miden-toolchain'):
            self.check(profile='rust')

    def test_transitive_assembler_and_masm_examples_do_not_exempt_a_client(self):
        self.masm_host(direct=False)
        with self.assertRaisesRegex(ValueError, 'Missing miden-toolchain'):
            self.check(profile='rust')
        (self.project / 'miden-toolchain.toml').write_text('[toolchain]\nchannel = "0.19.0"\n')
        self.assertNotIn('masm_manifests', self.check(profile='rust'))

    def test_rust_tuple_mismatch_fails(self):
        (self.project / 'Cargo.lock').write_text('version = 4\n\n[[package]]\nname = "miden-client"\nversion = "0.16.4"\n')
        (self.project / 'miden-toolchain.toml').write_text('[toolchain]\nchannel = "0.19.0"\n')
        with self.assertRaisesRegex(ValueError, 'Cargo version mismatch'):
            self.check(profile='rust')

    def test_rust_client_patch_and_node_have_independent_versions(self):
        (self.project / 'miden-toolchain.toml').write_text('[toolchain]\nchannel = "0.19.0"\n')
        packages = {'miden-client': '0.19.1', 'miden-client-sqlite-store': '0.19.1',
                    'miden-client-proto': '0.19.1', 'miden-client-cli': '0.19.1',
                    'miden-node-proto-build': '0.18.4', 'miden-protocol': '0.19.0',
                    'miden-standards': '0.19.0', 'miden-testing': '0.19.0',
                    'miden-core': '0.36.7', 'miden-assembly': '0.36.7', 'miden-mast-package': '0.36.7'}
        lock = self.project / 'Cargo.lock'
        for crate in packages:
            with self.subTest(crate=crate):
                write_lock(lock, packages | {crate: '0.0.1'})
                with self.assertRaisesRegex(ValueError, f'Cargo version mismatch for {crate} '):
                    self.check(profile='rust')
        write_lock(lock, packages)
        self.assertEqual(self.check(profile='rust')['packages'], packages)

    def test_missing_cargo_lock_is_actionable(self):
        with self.assertRaisesRegex(ValueError, 'Cargo.lock'):
            self.check(profile='rust')

    def test_yarn_v1_actual_resolved_version_is_supported(self):
        (self.project / 'package-lock.json').unlink()
        for selector in ['"@miden-sdk/miden-sdk@0.19.1"',
                         '"@miden-sdk/miden-sdk@^0.19.1", "@miden-sdk/miden-sdk@0.19.1"']:
            with self.subTest(selector=selector):
                (self.project / 'yarn.lock').write_text(
                    f'# yarn lockfile v1\n\n{selector}:\n  version "0.19.1"\n'
                    '\n"@miden-sdk/miden-sdk@^0.16.0":\n  version "0.16.4"\n')
                self.assertTrue(self.check()['valid'])

    def test_yarn_v1_mismatch_fails(self):
        (self.project / 'package-lock.json').unlink()
        for selector, version in [('0.19.1', '0.19.0'), ('^0.19.1', '0.19.1')]:
            with self.subTest(selector=selector, version=version):
                (self.project / 'yarn.lock').write_text(
                    f'# yarn lockfile v1\n\n"@miden-sdk/miden-sdk@{selector}":\n  version "{version}"\n')
                with self.assertRaisesRegex(ValueError, 'Lock version mismatch'):
                    self.check()

    def test_codex_consumer_does_not_require_claude_import(self):
        (self.project / 'CLAUDE.md').unlink()
        self.assertTrue(self.check(agent='codex')['valid'])

    def test_docs_require_distinct_pending_and_published_metadata(self):
        for change in [{'snapshot_commit': PENDING_DOCS['last_published']['snapshot_commit']},
                       {'source': PENDING_DOCS['last_published']['source']}, {'last_published': None}]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'release.json docs'):
                self.catalog_with_docs(PENDING_DOCS | change)
        for change in [{'version': '0.19'}, {'version': None}, {'channel': 'current'},
                       {'source': None}, {'snapshot_commit': 'abc'}]:
            with self.subTest(last_published=change), self.assertRaisesRegex(ValueError, 'release.json docs'):
                self.catalog_with_docs(PENDING_DOCS | {'last_published': PENDING_DOCS['last_published'] | change})
        for change in [{'snapshot_commit': None}, {'snapshot_commit': 'abc'}, {'source': None}, {'status': 'draft'}]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'release.json docs'):
                self.catalog_with_docs(PUBLISHED_DOCS | change)

    def test_bundle_rejects_missing_docs_context(self):
        release = json.loads((ROOT / 'release.json').read_text())
        del release['docs']
        fixture = self.project / 'broken-bundle'
        fixture.mkdir()
        (fixture / 'release.json').write_text(json.dumps(release))
        (fixture / 'skills').mkdir()
        with patch.object(cli, 'ROOT', fixture):
            with self.assertRaisesRegex(ValueError, 'release.json.*docs'):
                cli.catalog()

if __name__ == '__main__':
    unittest.main()
