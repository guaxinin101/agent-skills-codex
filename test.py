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
print('OK')
