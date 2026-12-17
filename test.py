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
    assert ''.join(parts) == f.read_text(), f
audit = (skills / 'accessibility-engineering/scripts/audit-a11y.sh').read_text()
deps = json.loads((p / 'tools/package.json').read_text())['dependencies']
for tool, var in [('@axe-core/cli', 'AXE_VERSION'), ('pa11y', 'PA11Y_VERSION')]:
    assert f'{var}="{deps[tool]}"' in audit
    assert f'{tool}@{deps[tool]}' in (p / 'tools/audit-bin/npx').read_text()

# Os três pontos de entrada devem executar a mesma implementação.
package = json.loads((root / 'package.json').read_text())
assert package['private'] and package['version'] == meta['version'] == '1.1.0'
installer = root / package['bin']['agent-skills-codex']
assert installer == p / 'tools/setup.py' and installer.stat().st_mode & 0o111
assert package['bin']['agent-skills-codex'] in (root / 'install.sh').read_text()
subprocess.run(['bash', '-n', root / 'install.sh'], check=True)
onboarding = meta['extensions']['com.openai']['onboardingSkill']
assert p / onboarding == skills / 'setup/SKILL.md'
assert len(list(skills.glob('*/SKILL.md'))) == 37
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
print('OK')
