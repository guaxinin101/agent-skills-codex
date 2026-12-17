# Addy para Codex

Dez fluxos em português para especificar, construir, revisar e auditar software com o Codex. Marketplace comunitário independente, sem afiliação oficial.

## Instalação completa com NPX

```bash
npx github:guaxinin101/agent-skills-codex
```

O NPX baixa do GitHub e executa o binário declarado em `package.json`. Não há publicação no registro npm. Confira a origem antes de aceitar a instalação. Execute como usuário normal em um diretório confiável.

**Requisitos** — Linux x86_64 com bibliotecas do Chrome e sandbox funcional, Bash, Git, Python 3.11+, Node.js 24+, npm com npx e Codex CLI com suporte a plugins e saída JSON. Referência de teste em Linux com CLI 0.177.4 e Node 24. O instalador detecta plataforma e versões, recusa plataformas sem os binários previstos e precisa de rede para GitHub, npm e Chrome for Testing. Não instala pacotes do sistema. É preciso autenticar o Codex para conversar.

**Componentes** — Os três métodos usam o mesmo [instalador](plugins/addy/tools/setup.py). Depois de concluir a configuração e abrir uma nova sessão, você terá os seguintes componentes.

- Marketplace `agent-skills-codex` e plugin `addy` com 37 skills, incluindo 26 originais, dez fluxos e setup.
- Cinco personas em `agents` na raiz do Codex. São `code-reviewer`, `security-auditor`, `test-engineer`, `accessibility-auditor` e `web-performance-auditor`.
- Chrome Headless Shell e ChromeDriver 159.0.8154.6, servidor MCP chrome-devtools 1.16.0 com perfil isolado, axe 4.13.0 e pa11y 9.1.1. Usa `npm ci --ignore-scripts` com lock, sem alterar PATH global nem aprovações.
- O Codex gerencia o cache do plugin. As ferramentas e o recibo ficam em `addy-tools` dentro de `CODEX_HOME` (padrão `~/.codex`). Use o mesmo ambiente ao iniciar o Codex. Para separar instalações, use raízes diferentes.

## Alternativas

### Bash com curl

```bash
curl -fsSL https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/main/install.sh | bash
```

O comando executa código remoto e segue main. Para fixar a versão e inspecionar os dois scripts em uma pasta vazia, use os comandos abaixo. O segundo comando de execução usa diretamente a cópia inspecionada. Escolha apenas uma forma de execução.

```bash
base=https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/v1.1.0
curl -fsSL "$base/install.sh" -o install.sh
curl -fsSL "$base/plugins/addy/tools/setup.py" -o setup.py
less install.sh setup.py
ADDY_REF=v1.1.0 bash install.sh
# Ou, sem baixar novamente o Python
ADDY_REF=v1.1.0 python3 setup.py
```

Com NPX, fixe também a referência do marketplace com `ADDY_REF=v1.1.0 npx github:guaxinin101/agent-skills-codex#v1.1.0`. A atualização respeita a referência já configurada. Para experimentar outra revisão, use um novo CODEX_HOME.

### Marketplace do Codex e setup

```bash
codex plugin marketplace add https://github.com/guaxinin101/agent-skills-codex.git --ref main
codex plugin add addy@agent-skills-codex
```

Abra uma sessão nova e peça **`$addy:setup instale os componentes do Addy`**. Autorize a instalação se o cliente solicitar. O manifesto declara [onboardingSkill](https://developers.openai.com/plugins/build/plugins#add-an-onboarding-skill). Se o cliente oferecer a ação de configuração, ela chama a mesma skill. O CLI registra a skill, mas os comandos acima sozinhos não executam a configuração. Até concluir o setup o MCP pode falhar ao iniciar. Sem terminal no cliente, execute o comando NPX. A oferta automática no Orca não foi verificada.

## Diagnóstico e uso

```bash
npx github:guaxinin101/agent-skills-codex doctor
codex plugin list -m agent-skills-codex
codex mcp get chrome-devtools
```

`check` equivale a `doctor`. O diagnóstico confere arquivos, registro MCP, personas e versões dos executáveis. Para verificar uma sessão real, peça “Use chrome-devtools para listar as páginas” e confira a resposta da ferramenta. Use nomes qualificados do catálogo.

| Invocação | Resultado esperado |
|---|---|
| `$addy:addy-spec filtro por categoria` | Proposta para revisão, com delta quando aplicável |
| `$addy:addy-plan SPEC.md` | Plano e lista em tasks/ com vínculo à origem |
| `$addy:addy-build auto` | Confere origem e alterações locais, aguarda aprovação e implementa com testes |
| `$addy:addy-test estoque zero` | Reprodução, correção e regressão |
| `$addy:addy-review diff staged` | Revisão e recomendação |
| `$addy:addy-code-simplify catalog.js` | Simplificação incremental verificada |
| `$addy:addy-constraints check` | Verificações de qualidade |
| `$addy:addy-ship alterações preparadas` | Três revisões e decisão GO ou NO-GO, sem lançamento |
| `$addy:addy-a11y index.html` | Auditoria de acessibilidade |
| `$addy:addy-webperf index.html` | Análise de desempenho |

O plugin lê os originais em blocos numerados com Python. Os caminhos de referências partem da skill ou da persona indicada. As instruções são interpretadas pelo modelo. Confira resultados e permissões antes de aprovar ações.

Ship, a11y e webperf pedem delegação automática em contexto novo quando chamados explicitamente. Escreva “sem delegar” para vetar. Sem tipos nativos, o fluxo pode tentar agentes genéricos. Sem permissão ou retorno, a sessão principal relata a limitação e aplica as instruções localmente. Os agentes compartilham arquivos e o isolamento depende do ambiente.

Para auditar uma URL local autorizada, defina URL e use o caminho registrado pelo instalador.

```bash
P=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["root"])' "${CODEX_HOME:-$HOME/.codex}/addy-tools/install.json")
PATH="$P/tools/audit-bin:$PATH" bash "$P/skills/accessibility-engineering/scripts/audit-a11y.sh" url "$URL" --json
bash "$P/tools/run" axe "$URL" --dir "$PWD" --save axe.json
node "$P/skills/constraint-driven-development/scripts/quality-gate.mjs" axe "$PWD/axe.json"
```

Confira se ambos os motores indicam completed. O gate requer o array bruto de axe. O modo não interativo pode recusar navegação. Medidas de laboratório dependem da página e do equipamento. Auditoria automática não comprova conformidade WCAG.

## Atualização e remoção

Encerre sessões que usam a instalação e faça backup das personalizações. Escolha a ação desejada.

```bash
npx github:guaxinin101/agent-skills-codex update
npx github:guaxinin101/agent-skills-codex uninstall
```

No Bash, use `curl -fsSL https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/main/install.sh | bash -s -- doctor`. Troque doctor por install, check, update ou uninstall. Para a versão fixada, passe a ação a `ADDY_REF=v1.1.0 bash install.sh`.

- A atualização usa o marketplace configurado e aceita o cache original da 1.0.0. Personas preexistentes idênticas são reutilizadas. O navegador antigo em `~/.local/share/addy-codex/1` e lançadores pessoais continuam disponíveis. Revise usos compartilhados antes de arquivá-los.
- A remoção desinstala o plugin e apaga ferramentas e personas criadas com recibo se ainda coincidirem. Preserva componentes preexistentes, arquivos personalizados de personas e ferramentas, além de marketplaces adicionados manualmente ou compartilhados. Para retirar um catálogo manual sem outros usuários, execute `codex plugin marketplace remove agent-skills-codex`.
- Se houver conflito, compare o caminho indicado com a distribuição e arquive suas mudanças fora do cache. Verifique configurações locais, plugins duplicados e servidores globais de mesmo nome. O instalador pode interromper a operação para preservar alterações. Em falha de rede ou dependência, corrija a causa, repita a instalação e rode doctor. Evite operações simultâneas sobre a mesma raiz.

## Proveniência e manutenção

[Agent Skills 0.6.19](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488) de Addy Osmani, [MIT](LICENSE). Os originais em plugins/addy incluem skills, agents em Markdown, references, .claude/commands e a licença. Os dez atalhos adaptam esses comandos para Codex. Os TOMLs, leitor e adaptadores são mantidos separadamente dos originais.

Em checkout limpo, `./sync` baixa apenas a revisão fixada e reextrai os originais. Rode `python3 test.py` e `git diff --exit-code` para verificar a reprodução. Ao mudar a revisão, confira também arquivos removidos no upstream, referências, versões dos auditores e alterações de licença. Atualize a versão do plugin e repita os fluxos em projeto descartável com HOME e CODEX_HOME novos.

Consulte a documentação de [plugins](https://developers.openai.com/codex/plugins/build), [subagentes](https://developers.openai.com/codex/subagents/) e [MCP](https://developers.openai.com/codex/mcp/).
