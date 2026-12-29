#!/usr/bin/env python3
"""Discover, validate and copy release-scoped Miden prompts. No network or SDK execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- miden-agent-tools:start -->'
END = '<!-- miden-agent-tools:end -->'
AGENTS = {'codex': '.agents', 'claude': '.claude', 'cursor': '.cursor'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def catalog():
    release = json.loads((ROOT / 'release.json').read_text())
    required = ('miden', 'toolchain', 'toolchain_status', 'contract_toolchain', 'contract_sdk', 'compiler', 'protocol', 'rust_client', 'node', 'vm', 'masm_core', 'masm_protocol', 'package_format', 'knowledge_baseline', 'migration_source')
    if not isinstance(release, dict) or any(not isinstance(release.get(key), str) or not release[key].strip() for key in required):
        raise ValueError('Invalid release.json: required release versions and source identifiers must be nonempty strings.')
    docs = release.get('docs')
    if not isinstance(docs, dict) or docs.get('version') != release['miden'] or docs.get('channel') != 'stable':
        raise ValueError('Invalid release.json docs: declare the matching stable release target.')
    if docs.get('status') == 'pending':
        published = docs.get('last_published')
        if (docs.get('source') is not None or docs.get('snapshot_commit') is not None
                or not isinstance(published, dict) or not published.get('version')
                or published['version'] == docs['version'] or published.get('channel') != 'stable'
                or not published.get('source') or not re.fullmatch('[0-9a-f]{40}', str(published.get('snapshot_commit', '')))):
            raise ValueError('Invalid release.json docs: keep the last published stable snapshot separate from the pending target.')
    elif (docs.get('status') != 'published' or not docs.get('source')
          or not re.fullmatch('[0-9a-f]{40}', str(docs.get('snapshot_commit', '')))):
        raise ValueError('Invalid release.json docs: declare the reviewed source and published snapshot SHA.')
    web = release.get('web_packages')
    if not isinstance(web, dict) or not web:
        raise ValueError('Invalid release.json web_packages: record tested published versions and context hashes.')
    for name, package in web.items():
        if not re.fullmatch(r'@miden-sdk/[a-z0-9-]+', name) or not isinstance(package, dict) or not re.fullmatch(r'\d+\.\d+\.\d+', str(package.get('version', ''))):
            raise ValueError('Invalid release.json web package name/version.')
        hashes = package.get('context')
        if not isinstance(hashes, dict) or 'AGENTS.md' not in hashes:
            raise ValueError(f'Invalid release.json context for {name}: AGENTS.md is required.')
        for relative, checksum in hashes.items():
            if Path(relative).is_absolute() or '..' in Path(relative).parts or not re.fullmatch('[0-9a-f]{64}', str(checksum)):
                raise ValueError(f'Invalid release.json context path/hash for {name}.')
    entries = []
    for directory in sorted((ROOT / 'skills').iterdir()):
        if directory.is_symlink() or not directory.is_dir() or not (directory / 'SKILL.md').is_file():
            raise ValueError(f'Expected a real skill directory with SKILL.md: {directory}')
    for kind, pattern in [('skill', 'skills/*/SKILL.md'), ('command', 'commands/*.md')]:
        for path in sorted(ROOT.glob(pattern)):
            text = path.read_text()
            if not text.startswith('---\n') or '\n---\n' not in text[4:]:
                raise ValueError(f'Invalid frontmatter: {path.relative_to(ROOT)}')
            header, body = text[4:].split('\n---\n', 1)
            metadata = dict(line.split(': ', 1) for line in header.splitlines() if ': ' in line)
            name = path.parent.name if kind == 'skill' else path.stem
            if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', name):
                raise ValueError(f'Invalid name: {name}')
            if kind == 'skill' and (metadata.get('name') != name or not metadata.get('description')):
                raise ValueError(f'Skill name/description missing or mismatched: {path.relative_to(ROOT)}')
            if not body.strip():
                raise ValueError(f'Empty prompt: {path.relative_to(ROOT)}')
            files = [path] if kind == 'command' else sorted(p for p in path.parent.rglob('*') if p.is_file())
            for file in files:
                if file.is_symlink():
                    raise ValueError(f'Source symlink is unsupported: {file}')
            entries.append({'name': name, 'kind': kind, 'effect': 'prompt',
                            'description': metadata.get('description', body.strip().splitlines()[0]),
                            'path': path.relative_to(ROOT).as_posix(),
                            'files': {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in files}})
    if not entries:
        raise ValueError('No prompts found; use a complete agent-tools checkout.')
    return {'schema_version': 1, 'release': release, 'entries': entries}


def safe_path(project, path):
    # Resolve the user-selected project once, but never follow symlinks below it.
    for parent in [path, *path.parents]:
        if parent == project:
            break
        if parent.is_symlink():
            raise ValueError(f'Refusing symlink destination: {parent}. Choose a real project directory.')
        if parent.exists() and parent != path and not parent.is_dir():
            raise ValueError(f'Expected directory: {parent}. Move the conflicting file aside first.')
    if not path.is_relative_to(project):
        raise ValueError(f'Destination escapes project: {path}')


def selected(data, names, commands):
    available = {x['name'] for x in data['entries'] if x['kind'] == 'skill'}
    unknown = set(names) - available
    if unknown:
        raise ValueError(f'Unknown skill: {", ".join(sorted(unknown))}. Run list to see available skills.')
    return [x for x in data['entries'] if (x['kind'] == 'command' and commands) or
            (x['kind'] == 'skill' and (not names or x['name'] in names))]


def context(data, entries, agent):
    release = data['release']
    docs = release['docs']
    docs_target = f"Documentation target: {docs['version']} {docs['channel']}."
    if docs.get('status') == 'pending':
        docs_target += f" Publication pending. Last published stable docs: {docs['last_published']['version']}."
    lines = [START, '## Miden agent context',
             f"Knowledge target: Miden {release['miden']} with protocol {release['protocol']}, Rust client {release['rust_client']}, node {release['node']} and VM {release['vm']}.",
             'For the MASM counter, read both contracts/*/miden-project.toml files and integration/src/packages.rs. '
             'Assemble both packages with `cargo run --release --locked --bin assemble` from the workspace root. No miden-toolchain.toml is needed.',
             f"Use channel {release['contract_toolchain']} for Rust guest contracts (guest SDK {release['contract_sdk']}, compiler {release['compiler']}). "
             f"Use midenup channel {release['toolchain']} ({release['toolchain_status']}) for client and network tools. "
             f"Check the bundled CLI with `miden +{release['toolchain']} client --version`. Test packages in MockChain.",
             'Confirm Cargo.lock and installed tools match before using these APIs. Preserve lockfiles; rebuild incompatible artifacts.',
             'Read rust-sdk-source-guide for release sources, rust-sdk-pitfalls before contract edits, and rust-sdk-testing-patterns for MockChain tests.',
             'MockChain success does not verify RPC, proving services, submission, or inclusion. Use local-node-validation only with explicitly disposable test state.',
             'These are knowledge prompts, not executable tools or permission grants. Inspect requested effects; protect keys and stores; report tested and untested steps separately.',
             'Web/React context belongs to installed @miden-sdk packages; do not substitute these Rust/MASM skills for their API documentation.',
             docs_target + ' The current/Next channel is unstable. Use installed package context for Web/React APIs.',
             'Installed skill index:']
    for item in entries:
        if item['kind'] == 'skill':
            path = f"{AGENTS[agent]}/skills/{item['name']}/SKILL.md"
            lines.append(f"- [{item['name']}]({path})")
    lines.append(END)
    return '\n'.join(lines) + '\n'


def merge_context(existing, block):
    if START not in existing and END not in existing:
        return existing + ('\n' if existing and not existing.endswith('\n\n') else '') + block
    if existing.count(START) != 1 or existing.count(END) != 1 or existing.index(END) < existing.index(START):
        raise ValueError('Malformed AGENTS.md markers. Repair the miden-agent-tools marker pair before retrying.')
    begin = existing.index(START)
    end = existing.index(END) + len(END)
    if existing[end:end + 1] == '\n':
        end += 1
    return existing[:begin] + block + existing[end:]


def plan_install(args, data):
    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        raise ValueError(f'Project directory does not exist: {project}. Create it first.')
    if args.commands and args.agent != 'claude':
        raise ValueError('--commands requires --agent claude; other agents can read commands/*.md as prompts.')
    entries = selected(data, args.skill, args.commands)
    writes = {}
    for item in entries:
        for source in item['files']:
            relative = Path(source)
            target = project / AGENTS[args.agent] / relative
            writes[target] = (ROOT / source).read_bytes()
    # Reject different content anywhere in a selected skill, including unknown extra files.
    for item in entries:
        if item['kind'] != 'skill':
            continue
        directory = project / AGENTS[args.agent] / 'skills' / item['name']
        safe_path(project, directory)
        if directory.exists():
            if not directory.is_dir():
                raise ValueError(f'Install collision: {directory}. Move it aside and retry.')
            for path in directory.rglob('*'):
                safe_path(project, path)
                if path.is_file() and path not in writes:
                    raise ValueError(f'Install collision: extra file {path}. Preserve it outside the selected skill before retrying.')
    operations = []
    for path, content in writes.items():
        safe_path(project, path)
        if path.exists() and (not path.is_file() or path.read_bytes() != content):
            raise ValueError(f'Install collision: {path}. Preserve your copy, then move it aside before retrying. Nothing was written.')
        operations.append({'path': str(path), 'action': 'unchanged' if path.exists() else 'create', 'sha256': digest(content)})
    agents = project / 'AGENTS.md'
    safe_path(project, agents)
    original = agents.read_bytes() if agents.exists() else None
    merged = merge_context(original.decode('utf-8') if original is not None else '', context(data, entries, args.agent)).encode()
    operations.append({'path': str(agents), 'action': 'unchanged' if original == merged else ('update-context' if original is not None else 'create'), 'sha256': digest(merged)})
    writes[agents] = merged
    return project, writes, operations, agents, original


def apply_plan(project, writes, operations, agents, original):
    created_files, created_dirs = [], []
    temporary = None
    try:
        for op in operations:
            path = Path(op['path'])
            if op['action'] == 'unchanged':
                continue
            safe_path(project, path)
            missing = []
            parent = path.parent
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for directory in reversed(missing):
                directory.mkdir()
                created_dirs.append(directory)
            if path == agents:
                # Recheck the original so a concurrent editor's changes are not overwritten.
                current = path.read_bytes() if path.exists() else None
                if current != original:
                    raise ValueError('AGENTS.md changed during installation. Retry after the other writer finishes.')
                with tempfile.NamedTemporaryFile(dir=project, prefix='.miden-context-', delete=False) as stream:
                    temporary = Path(stream.name)
                    stream.write(writes[path])
                if path.exists():
                    os.chmod(temporary, path.stat().st_mode & 0o777)
                os.replace(temporary, path)
                temporary = None
            else:
                with path.open('xb') as stream:
                    created_files.append(path)
                    stream.write(writes[path])
    except (OSError, ValueError):
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        for path in reversed(created_files):
            path.unlink()
        for path in reversed(created_dirs):
            path.rmdir()
        raise


def read_required(path, label):
    if not path.is_file():
        raise ValueError(f'Missing {label}: {path}. Restore the locked consumer artifacts before checking.')
    return path.read_text()


def locked_rust_versions(path, expected, release):
    packages = tomllib.loads(read_required(path, 'Cargo.lock')).get('package', [])
    if not isinstance(packages, list) or any(not isinstance(pkg, dict) or not isinstance(pkg.get('name'), str) for pkg in packages):
        raise ValueError(f'Invalid package list in {path}.')
    versions = {}
    for package in packages:
        name = package.get('name')
        if name not in expected:
            continue
        wanted = release[expected[name]]
        if package.get('version') != wanted:
            raise ValueError(f'Cargo version mismatch for {name} in {path}. Expected {wanted}. Check the lockfile before building.')
        versions[name] = package['version']
    return versions


def guest_dependencies(manifest):
    cargo = tomllib.loads(manifest.read_text())
    return {spec.get('package', name) if isinstance(spec, dict) else name
            for section in ('dependencies', 'build-dependencies')
            for name, spec in cargo.get(section, {}).items()}


def check_masm_library(project, path, kind, namespace, filename, dependencies):
    safe_path(project, path)
    try:
        manifest = tomllib.loads(read_required(path, 'MASM manifest'))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f'Invalid MASM manifest {path}: {error}') from error
    name = path.parent.name
    package = manifest.get('package')
    number = r'(?:0|[1-9][0-9]*)'
    if (not isinstance(package, dict) or package.get('name') != name
            or not isinstance(package.get('version'), str) or not re.fullmatch(rf'{number}\.{number}\.{number}', package['version'])):
        raise ValueError(f'Invalid [package] in {path}. Expected {name} and a release version.')
    lib = manifest.get('lib')
    if (not isinstance(lib, dict) or lib.get('kind') != kind
            or lib.get('namespace') != namespace or lib.get('path') != filename):
        raise ValueError(f'Invalid [lib] in {path}. Expected {kind} {namespace} at {filename}.')
    source = path.with_name(filename)
    safe_path(project, source)
    if not source.is_file() or not source.stat().st_size:
        raise ValueError(f'Missing or empty MASM source: {source}. Restore both counter projects.')
    declared = manifest.get('dependencies')
    for dependency, spec in dependencies.items():
        if not isinstance(declared, dict) or declared.get(dependency) != spec:
            raise ValueError(f'Invalid {dependency} dependency in {path}. Expected {spec}.')
    return package['version']


def masm_counter_manifests(project, release):
    # Legacy Rust guests can use the same names, but have their own Cargo manifests.
    account = project / 'contracts/counter-account/miden-project.toml'
    note = project / 'contracts/increment-note/miden-project.toml'
    # A single unrelated MASM example must not turn a client into a counter project.
    paired = account.is_file() and note.is_file()

    def native(path, source):
        return not path.with_name('Cargo.toml').is_file() and (paired or path.with_name(source).is_file())

    if not (native(account, 'counter_account.masm') or native(note, 'increment_note.masm')):
        return []

    # The host supplies MASM libraries whose versions differ from their Cargo crates.
    version = check_masm_library(project, account, 'account-component', 'counter_account::counter_contract',
                                 'counter_account.masm', {
                                     'miden-core': {'version': release['masm_core'], 'linkage': 'dynamic'},
                                     'miden-protocol': {'version': release['masm_protocol'], 'linkage': 'dynamic'},
                                 })
    check_masm_library(project, note, 'note', 'increment_note', 'increment_note.masm', {
        'counter-account': {'path': '../counter-account', 'version': '=' + version, 'linkage': 'dynamic'},
    })
    return [path.relative_to(project).as_posix() for path in (account, note)]


def rust_toolchain(project, contracts, root_guest, release, masm):
    root = project / 'miden-toolchain.toml'
    if masm and not contracts and not root_guest and not root.exists() and not root.is_symlink():
        return None
    shared = project / 'contracts' / root.name
    # midenup searches upwards from the build directory. Stop at the project boundary.
    contract_pins = {next((p for p in (contract / root.name, shared) if p.exists()), root)
                     for contract in contracts}
    paths = contract_pins | {root} if not contract_pins or root.exists() else contract_pins
    for path in sorted(paths):
        toolchain = tomllib.loads(read_required(path, root.name)).get('toolchain', {})
        components = toolchain.get('components', []) if isinstance(toolchain, dict) else None
        if not isinstance(components, list) or not all(isinstance(c, str) for c in components):
            raise ValueError(f'Invalid toolchain components in {path}.')
        channel = toolchain.get('channel')
        if not contracts and (root_guest or {'midenc', 'cargo-miden'}.intersection(components)):
            contract_pins.add(root)
        if path in contract_pins and channel != release['contract_toolchain']:
            raise ValueError(f'Miden toolchain channel mismatch in {path}; expected {release["contract_toolchain"]} for contract compilation.')
        # A host library dependency alone does not request the network CLI.
        network = {'client', 'node', 'remote-prover', 'validator'}.intersection(components)
        host_pin = not contract_pins or (masm and root not in contract_pins)
        if path == root and (host_pin or network) and channel != release['toolchain']:
            raise ValueError(f'Miden toolchain channel mismatch in {path}; expected {release["toolchain"]} for client and network tools.')
    return release['contract_toolchain'] if contract_pins else release['toolchain']


def locked_web_versions(project, names):
    lock = project / 'npm-shrinkwrap.json'
    if not lock.exists():
        lock = project / 'package-lock.json'
    if lock.is_file():
        data = json.loads(lock.read_text())
        packages = data.get('packages', {})
        return {name: packages.get('node_modules/' + name, {}).get('version') for name in names}
    lock = project / 'yarn.lock'
    text = read_required(lock, 'npm-shrinkwrap.json/package-lock.json (v2/v3) or yarn.lock (v1)')
    if '# yarn lockfile v1' not in text:
        raise ValueError('Unsupported yarn.lock format. Use the project package manager; this check supports npm v2/v3 or Yarn v1 locks.')
    versions = {}
    selectors = []
    for line in text.splitlines():
        if line and not line.startswith((' ', '#')) and line.endswith(':'):
            selectors = [s.strip().strip('"') for s in line[:-1].split(', ')]
        elif line.startswith('  version '):
            match = re.fullmatch(r'  version "([^"]+)"', line)
            if not match:
                raise ValueError('Malformed version in yarn.lock.')
            for name, baseline in names.items():
                if f'{name}@{baseline["version"]}' in selectors:
                    if name in versions and versions[name] != match[1]:
                        raise ValueError(f'Conflicting lock versions for {name}. Resolve dependency context explicitly.')
                    versions[name] = match[1]
    return {name: versions.get(name) for name in names}


def check_consumer(project, data, profile, docs_version, docs_channel, agent='codex'):
    project = Path(project).expanduser().resolve()
    release = data['release']
    docs = release['docs']
    if docs_version != docs['version']:
        raise ValueError(f'Mismatched docs version {docs_version}; this bundle targets {docs["version"]}. Select the matching release docs.')
    if docs_channel != docs['channel']:
        raise ValueError(f'Mismatched docs channel {docs_channel}; use stable {docs["version"]}, not current/Next unstable context.')
    result = {'schema_version': 1, 'valid': True, 'profile': profile, 'agent': agent, 'docs': docs, 'docs_live_verified': False,
              'scope': 'read-only consumer versions and context; no compiler, browser, RPC, or transaction execution'}
    if profile == 'rust':
        guest = {'miden': 'contract_sdk', 'miden-sdk-build-script-support': 'contract_sdk',
                 'midenc': 'compiler', 'cargo-miden': 'compiler'}
        expected = {**guest, 'miden-client': 'rust_client', 'miden-client-sqlite-store': 'rust_client',
                    'miden-client-proto': 'rust_client', 'miden-client-cli': 'rust_client',
                    'miden-node-proto-build': 'node',
                    'miden-protocol': 'protocol', 'miden-standards': 'protocol', 'miden-testing': 'protocol',
                    'miden-core': 'vm', 'miden-assembly': 'vm', 'miden-mast-package': 'vm'}
        masm = masm_counter_manifests(project, release)
        if masm:
            expected.update({'miden-core-lib': 'vm', 'miden-package-registry': 'vm'})
        versions = locked_rust_versions(project / 'Cargo.lock', expected, release)
        if masm:
            host = {'miden-client', 'miden-protocol', 'miden-core', 'miden-assembly',
                    'miden-core-lib', 'miden-package-registry', 'miden-mast-package'}
            missing = host - versions.keys()
            if missing:
                raise ValueError(f'Cargo.lock lacks native MASM host packages: {", ".join(sorted(missing))}. Restore the host lock.')
            result.update(masm_manifests=masm, assembly_execution_verified=False)
        if not {'miden-protocol', 'miden-core'} <= versions.keys() or not {'miden', 'miden-client'} & versions.keys():
            raise ValueError('Cargo.lock lacks a complete Miden guest/host, protocol and VM tuple. Generate it with the project package manager.')
        root_guest = not guest.keys().isdisjoint(versions)
        # Fresh template contracts have both manifests but no lock until the first build.
        contracts = {path.parent for path in project.glob('contracts/*/miden-project.toml')
                     if path.with_name('Cargo.toml').is_file()}
        # Contract workspaces resolve their own protocol and VM through the guest SDK.
        for lock in sorted(project.glob('contracts/*/Cargo.lock')):
            locked = locked_rust_versions(lock, guest, release)
            manifest = lock.with_name('Cargo.toml')
            if manifest.is_file():
                missing = (guest_dependencies(manifest) & guest.keys()) - locked.keys()
                if missing:
                    raise ValueError(f'{lock} lacks declared dependencies: {", ".join(sorted(missing))}. Rebuild this contract and check again.')
            if locked:
                contracts.add(lock.parent)
            versions.update(locked)
        channel = rust_toolchain(project, contracts, root_guest, release, masm)
        unverified = sorted(p.relative_to(project).as_posix() for p in contracts if not (p / 'Cargo.lock').is_file())
        result.update(packages=versions, toolchain=channel, unverified_contracts=unverified,
                      network_toolchain_target=release['toolchain'], network_toolchain_status=release['toolchain_status'],
                      toolchain_components_verified=False, compiler_execution_verified=False)
        return result
    manifest = json.loads(read_required(project / 'package.json', 'package.json'))
    names = release['web_packages']
    locks = locked_web_versions(project, names)
    declarations = {**manifest.get('dependencies', {}), **manifest.get('devDependencies', {}),
                    **manifest.get('optionalDependencies', {})}
    agents = read_required(project / 'AGENTS.md', 'AGENTS.md context')
    claude = read_required(project / 'CLAUDE.md', 'CLAUDE.md context import') if agent == 'claude' else ''
    packages = {}
    guide_pointers = []
    for name, baseline in names.items():
        directory = project / 'node_modules' / name
        # The umbrella wallet adapter pulls in other adapters transitively.
        indirect = baseline.get('optional') and name not in declarations
        if indirect and locks[name] is None and not directory.exists():
            continue
        installed = json.loads(read_required(directory / 'package.json', name + ' installed package'))
        if installed.get('name') != name or installed.get('version') != baseline['version']:
            raise ValueError(f'Installed version mismatch for {name}; expected tested {baseline["version"]}. Restore the lockfile installation; no automatic patch bump.')
        if locks[name] != baseline['version']:
            raise ValueError(f'Lock version mismatch for {name}; expected tested {baseline["version"]}, got {locks[name]}. Install from the validated project lock.')
        if not indirect and declarations.get(name) != baseline['version']:
            raise ValueError(f'package.json must pin tested {name}@{baseline["version"]}; got {declarations.get(name)}. Keep consumer pins and context in agreement.')
        for dependency in installed.get('dependencies', {}):
            if dependency in names and locks[dependency] is None:
                raise ValueError(f'Missing lock entry for {dependency} required by {name}. Restore the locked dependencies.')
        hashes = {}
        has_skills = False
        for relative, expected_hash in baseline['context'].items():
            path = directory / relative
            if not path.is_file():
                raise ValueError(f'Missing context {path}. Restore the exact package artifact from the lockfile.')
            actual = digest(path.read_bytes())
            if actual != expected_hash:
                raise ValueError(f'Published context mismatch: {path}. Expected the tested artifact bytes; restore before using its API guidance.')
            hashes[relative] = actual
            if relative.startswith('skills/'):
                has_skills = True
                target = project / '.claude' / relative
                if not target.is_file():
                    raise ValueError(f'Missing synced context {target}. Run the reviewed miden-skills initializer/prepare hook, then check again.')
                if digest(target.read_bytes()) != actual:
                    raise ValueError(f'Synced context mismatch: {target}. Run the reviewed prepare hook and verify its output, not only its exit code.')
        if has_skills and f'node_modules/{name}/AGENTS.md' not in agents:
            raise ValueError(f'Missing AGENTS.md pointer for {name}. Run the reviewed initializer before relying on automatic context.')
        if has_skills:
            guide_pointers.append(f'node_modules/{name}/AGENTS.md')
        packages[name] = {'version': installed['version'], 'context_hashes': hashes}
    if agent == 'claude' and '@AGENTS.md' not in claude and any(pointer not in claude for pointer in guide_pointers):
        raise ValueError('CLAUDE.md needs @AGENTS.md or the package-guide pointers. Run the reviewed initializer before using Claude discovery.')
    prepare = manifest.get('scripts', {}).get('prepare', '')
    if not re.search(r'\bmiden-skills\s+sync\b', prepare):
        raise ValueError('Missing prepare hook: miden-skills sync. Wire the reviewed initializer into installation, then verify generated context.')
    result.update(packages=packages, prepare=prepare, hook_execution_verified=False,
                  note='Hook declaration and resulting bytes were checked. Only the opt-in published-artifact acceptance test executes the hook.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('list', help='Read-only JSON catalog with release and file hashes')
    for command in ['install', 'check']:
        p = sub.add_parser(command)
        p.add_argument('--project', help='Existing project directory (required for install)')
        p.add_argument('--agent', choices=AGENTS, default='codex')
        p.add_argument('--skill', action='append', default=[], help='Repeat to select skills; default all')
        p.add_argument('--commands', action='store_true', help='Include Claude Code command prompts')
        if command == 'install':
            p.add_argument('--apply', action='store_true', help='Write the displayed plan; default is preview only')
    consumer = sub.add_parser('check-consumer', help='Read-only check of a locked consumer and installed context')
    consumer.add_argument('--project', required=True)
    consumer.add_argument('--profile', choices=['web', 'rust'], required=True)
    consumer.add_argument('--agent', choices=AGENTS, default='codex', help='Agent whose root context import is checked')
    consumer.add_argument('--docs-version', required=True, help='Explicit documentation target, e.g. 0.19')
    consumer.add_argument('--docs-channel', choices=['stable', 'current'], required=True)
    args = parser.parse_args()
    try:
        data = catalog()
        if args.command == 'list':
            result = data
        elif args.command == 'check-consumer':
            result = check_consumer(args.project, data, args.profile, args.docs_version, args.docs_channel, args.agent)
        elif args.command == 'check' and not args.project:
            result = {'valid': True, 'release': data['release'], 'entries': len(data['entries']), 'scope': 'repository prompt metadata; no runtime verification'}
        else:
            if not args.project:
                parser.error('install requires --project')
            project, writes, operations, agents, original = plan_install(args, data)
            if args.command == 'check':
                missing = [op for op in operations if op['action'] != 'unchanged']
                if missing:
                    raise ValueError('Install missing or context differs: ' + ', '.join(op['path'] for op in missing) + '. Preview install with the same selection, then use --apply.')
                result = {'valid': True, 'release': data['release'], 'operations': operations}
            else:
                if args.apply:
                    apply_plan(project, writes, operations, agents, original)
                result = {'applied': args.apply, 'release': data['release'], 'operations': operations, 'effects': 'local prompt copies and marked AGENTS.md context only; no network, credentials, or SDK commands'}
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError) as error:
        print(f'agent-tools: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
