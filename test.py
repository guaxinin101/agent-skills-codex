"""Verifica o contrato local, sem rede ou credenciais."""
import json
import re
import subprocess
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parent
p = root / 'plugins/addy'
skills = p / 'skills'
meta = json.loads((p / '.codex-plugin/plugin.json').read_text())
entry = json.loads((root / '.agents/plugins/marketplace.json').read_text())['plugins'][0]
assert root / entry['source']['path'] == p and entry['name'] == meta['name']
assert (p / 'LICENSE').read_bytes() == (root / 'LICENSE').read_bytes()
commands = {f.stem for f in (p / '.claude/commands').glob('*.md')}
assert len(commands) == 10
for name in commands:
    s = (skills / f'addy-{name}/SKILL.md').read_text()
    assert f'name: addy-{name}\n' in s and 'MIT License' in s
    assert ('delegue automaticamente' in s) == (name in ('ship', 'a11y', 'webperf'))
    for target in re.findall(r'addy:([a-z0-9-]+)', s):
        if target != 'nome':
            assert (skills / target / 'SKILL.md').exists(), target
for name in ('test', 'build'):
    assert 'política de testes' in (skills / f'addy-{name}/SKILL.md').read_text()
assert 'plano e a lista de tarefas juntos' in (skills / 'addy-plan/SKILL.md').read_text()
webperf = (skills / 'addy-webperf/SKILL.md').read_text()
assert 'performance_start_trace' in webperf and 'performance_analyze_insight' in webperf
assert 'lighthouse_audit` ou' not in webperf
for name in ('build', 'plan'):
    assert 'Source spec:' in (skills / f'addy-{name}/SKILL.md').read_text()
roles = list((p / 'agents').glob('*.toml'))
assert len(roles) == 5
for f in roles:
    role = tomllib.loads(f.read_text())
    assert role['name'] == f.stem and role['sandbox_mode'] == 'read-only'
    assert f.with_suffix('.md').is_file() and 'sem delegar' in role['developer_instructions']
for f in [*skills.glob('*/SKILL.md'), *(p / 'agents').glob('*.md')]:
    def block(i):
        return subprocess.check_output(['python3', p / 'tools/read-block', f, str(i)], text=True)
    first = block(1)
    count = int(first.splitlines()[0].split('/')[-1])
    parts = []
    for i in range(1, count + 1):
        data = first if i == 1 else block(i)
        start, end = f'BEGIN {f} {i}/{count}\n', f'\nEND {i}/{count}\n'
        assert data.startswith(start) and data.endswith(end)
        parts.append(data[len(start):-len(end)])
    original = f.with_name('ORIGINAL.md')
    expected = original if original.exists() else f
    assert ''.join(parts).encode() == expected.read_bytes(), f
audit = (skills / 'accessibility-engineering/scripts/audit-a11y.sh').read_text()
deps = json.loads((p / 'tools/package.json').read_text())['dependencies']
for tool, var in [('@axe-core/cli', 'AXE_VERSION'), ('pa11y', 'PA11Y_VERSION')]:
    assert f'{var}="{deps[tool]}"' in audit
    assert f'{tool}@{deps[tool]}' in (p / 'tools/audit-bin/npx').read_text()

# Os três pontos de entrada devem executar a mesma implementação.
package = json.loads((root / 'package.json').read_text())
assert package['private'] and package['version'] == meta['version'] == '1.4.0'
installer = root / package['bin']['agent-skills-codex']
assert installer == p / 'tools/setup.py' and installer.stat().st_mode & 0o111
assert package['bin']['agent-skills-codex'] in (root / 'install.sh').read_text()
subprocess.run(['bash', '-n', root / 'install.sh'], check=True)
onboarding = meta['extensions']['com.openai']['onboardingSkill']
assert p / onboarding == skills / 'setup/SKILL.md'
assert sorted(f.parent.name for f in skills.glob('*/SKILL.md')) == json.loads((p / 'catalog.json').read_text())
mcp = json.loads((p / '.mcp.json').read_text())['mcpServers']['chrome-devtools']
assert 'CODEX_HOME' in mcp['env_vars']
for path in [p / '.mcp.json', p / 'tools/run', p / 'tools/audit-bin/npx']:
    assert 'addy-tools/' + package['version'] in path.read_text()

import runpy
import tempfile
from unittest.mock import patch

with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ', CODEX_HOME=tmp):
    setup = runpy.run_path(str(installer))
    assert setup['VERSION'] == package['version']
    with patch.object(subprocess, 'check_output', return_value='{"installed": []}') as query:
        assert setup['installed']() is None
        query.assert_called_once_with(
            ['codex', 'plugin', 'list', '--marketplace', 'agent-skills-codex', '--json'], text=True)
    runtime = Path(tmp) / 'runtime'
    chrome = runtime / 'browser/chrome-headless-shell/linux-test/chrome-headless-shell-linux64'
    chrome.mkdir(parents=True)
    original = setup['digest'](runtime, runtime=True)
    (chrome / 'chrome_debug.log').write_text('log')
    assert setup['digest'](runtime, runtime=True) == original
    assert setup['digest'](runtime) != original
    (chrome / 'custom').touch()
    assert setup['digest'](runtime, runtime=True) != original
    dest = Path(tmp) / 'agents'
    dest.mkdir()
    state = {'agents': {}}
    for role in roles:
        (dest / role.name).write_bytes(role.read_bytes())
        state['agents'][role.name] = setup['checksum'](role)
    (dest / roles[0].name).write_text('custom')
    (dest / roles[1].name).unlink()
    (dest / roles[1].name).symlink_to(roles[1])
    (dest / 'other.toml').write_text('other')
    for _ in range(2):
        setup['remove'](state, None, None, {})
    assert (dest / roles[0].name).read_text() == 'custom'
    assert (dest / roles[1].name).is_symlink()
    assert (dest / 'other.toml').read_text() == 'other'
    assert len(list(dest.iterdir())) == 3
# Migração sem recibo, interrupção e preservação de componentes externos.
with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ', CODEX_HOME=tmp):
    setup = runpy.run_path(str(installer))
    dest = Path(tmp) / 'agents'
    dest.mkdir()
    roles = sorted(roles)
    current = {r.name: setup['checksum'](r) for r in roles}
    assert setup['CURRENT'] == current
    legacy = setup['LEGACY_AGENTS']
    for role in roles:
        data = subprocess.check_output(['git', 'show', 'v1.1.0:' + str(role.relative_to(root))])
        (dest / role.name).write_bytes(data)
        assert setup['checksum'](dest / role.name) == legacy[role.name]
    first, same, missing, custom, last = [dest / r.name for r in roles]
    same.write_bytes(roles[1].read_bytes())
    missing.unlink()
    custom.write_text('local')
    last.unlink()
    last.symlink_to(roles[-1])
    other = dest / 'third.toml'
    other.write_text('other')
    scan = setup['scan_agents']
    try:
        scan(False)
    except SystemExit as error:
        assert str(custom) in str(error) and str(last) in str(error)
    else:
        raise AssertionError('Conflitos aceitos')
    assert setup['checksum'](first) == legacy[first.name] and not missing.exists()
    last.unlink()
    custom.unlink()
    plan = scan(False)
    install = setup['install_agents']
    import os
    replace = os.replace
    def interrupt(src, dst):
        replace(src, dst)
        if dst == first:
            raise InterruptedError
    with patch.object(os, 'replace', interrupt):
        try:
            install(p, {}, plan)
        except InterruptedError:
            pass
        else:
            raise AssertionError('Interrupção não exercitada')
    state = json.loads(setup['STATE'].read_text())
    install(p, state, scan(False))
    assert scan(True) == current == state['installed_agents']
    assert set(state['agents']) == set(current) - {same.name}
    backups = list(setup['BASE'].glob('backups/*/*.toml'))
    assert len(backups) == 1 and setup['checksum'](backups[0]) == legacy[first.name]
    install(p, state, scan(False))
    assert list(setup['BASE'].glob('backups/*/*.toml')) == backups
    state['agents'][other.name] = setup['checksum'](other)
    custom.write_text('edit')
    setup['remove'](state, None, None, {})
    assert set(dest.iterdir()) == {other, same, custom} and backups[0].exists()
    assert custom.read_text() == 'edit'


# Fronteira em bytes, inclusive UTF-8 multibyte, CRLF e linha longa.
import sys
sys.dont_write_bytecode = True
from generate import entry as catalog_entry, generate

with tempfile.TemporaryDirectory() as tmp:
    source, dest = (Path(tmp) / n for n in ('source', 'dest'))
    for folder in (source, dest):
        (folder / 'demo').mkdir(parents=True)
    path = source / 'demo/SKILL.md'
    short = dest / 'demo/SKILL.md'
    original = short.with_name('ORIGINAL.md')
    header = b'---\r\nname: demo\r\ndescription: Demo\r\n---\r\n'
    for size in (7999, 8000, 8001, 18000, 8000):
        data = header + b'x' * (size - len(header) - 2) + 'á'.encode()
        path.write_bytes(data)
        generate(source, dest)
        before = short.read_bytes()
        generate(source, dest)
        assert before == short.read_bytes() and len(before) <= 8000
        assert before.startswith(header) and original.exists() == (size > 8000)
        assert (original if original.exists() else short).read_bytes() == data
        reader = ['python3', p / 'tools/read-block', short]
        parts = []
        count = int(subprocess.check_output(reader).splitlines()[0].split(b"/")[-1])
        for i in range(1, count + 1):
            output = subprocess.check_output([*reader, str(i)])
            parts.append(output.split(b'\n', 1)[1].rsplit(b'\nEND ', 1)[0])
        assert b''.join(parts) == data
        if original.exists():
            for bad in (b'broken', None):
                if bad:
                    original.write_bytes(bad)
                else:
                    original.unlink()
                result = subprocess.run(reader, capture_output=True)
                assert result.returncode and not result.stdout and result.stderr
            original.write_bytes(data)
    extra = dest / 'extra/SKILL.md'
    extra.parent.mkdir()
    extra.write_bytes(header + b'x' * 8000)
    try:
        generate(source, dest)
    except ValueError:
        pass
    else:
        raise AssertionError('Entrada local grande aceita')

for path in skills.rglob('SKILL.md'):
    data = path.read_bytes()
    original = path.with_name('ORIGINAL.md')
    assert len(data) <= 8000 and catalog_entry(data) == data
    assert f'name: {path.parent.name}\n' in data.decode()
    if original.exists():
        assert catalog_entry(original.read_bytes()) == data
        assert f'P/skills/{path.parent.name}/SKILL.md' in data.decode()
    text = (original if original.exists() else path).read_text()
    for prefix, name in re.findall(r'(\.\./|skills/)([a-z-]+)/SKILL.md', text):
        if name == 'nome':
            continue
        target = path.parent / prefix if prefix == '../' else skills
        assert (target / name / 'SKILL.md').is_file()
for f in [*roles, *skills.glob('addy-*/SKILL.md'), skills / 'ask/SKILL.md']:
    assert 'tools/read-block' in f.read_text() and 'SKILL.md' in f.read_text()
assert (skills / 'using-agent-skills/references/shared/definition-of-done.md').is_file()

# Links locais de conteúdo e caminhos literais usados nas instruções.
for folder in ('skills', 'agents', 'references', '.claude/commands'):
    for doc in (p / folder).rglob('*.md'):
        text = doc.read_text()
        for link in re.findall(r'\]\(([^)\s]+)', text):
            target = link.split('#')[0]
            if not target or re.match(r'^[a-z]+:', target):
                continue
            if folder == 'agents' and target == '../docs/agents.md':
                continue  # conferido na árvore de origem pelo importador
            path = (doc.parent / target).resolve()
            assert path.is_relative_to(p) and path.exists(), (doc, link)
        for link in re.findall(r'\x60((?:\.\./|skills/|agents/|references/|scripts/)[\w./-]+\.(?:md|sh|mjs))\x60', text):
            parent = p if link.startswith(('skills/', 'agents/')) or folder in ('agents', '.claude/commands') else doc.parent
            path = (parent / link).resolve()
            assert path.is_relative_to(p) and path.is_file(), (doc, link)
print('OK catálogo, integridade, referências e sincronização')
