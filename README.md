# Addy para Codex

[![Release](https://img.shields.io/github/v/release/guaxinin101/agent-skills-codex)](https://github.com/guaxinin101/agent-skills-codex/releases/latest) [![Sincronização](https://github.com/guaxinin101/agent-skills-codex/actions/workflows/upstream.yml/badge.svg?branch=main)](https://github.com/guaxinin101/agent-skills-codex/actions/workflows/upstream.yml)

Dez fluxos em português para especificar, construir, revisar e auditar software com o Codex. Marketplace comunitário independente, sem afiliação oficial.

Depois de instalar, experimente **`$addy:ask tenho uma SPEC.md aprovada e ainda não planejei o trabalho. Como avançar?`** A resposta explica a escolha e mostra como chamar `$addy:addy-plan SPEC.md`. Se o objetivo estiver indefinido, a skill pede o contexto que falta. A consulta não inicia o fluxo, não edita arquivos e não delega. Veja as [mudanças da versão 1.4.0](CHANGELOG.md).

## Instalação completa com NPX

```bash
npx github:guaxinin101/agent-skills-codex
```

O NPX baixa do GitHub e executa o binário declarado em `package.json`. Não há publicação no registro npm. Confira a origem antes de aceitar a instalação. Execute como usuário normal em um diretório confiável.

**Requisitos** — Linux x86_64 com bibliotecas do Chrome e sandbox funcional, Bash, Git, Python 3.11+, Node.js 24+, npm com npx e Codex CLI com suporte a plugins e saída JSON. Referência de teste em Linux com CLI 0.177.4 e Node 24. O instalador detecta plataforma e versões, recusa plataformas sem os binários previstos e precisa de rede para GitHub, npm e Chrome for Testing. Não instala pacotes do sistema. É preciso autenticar o Codex para conversar.

**Componentes** — Os três métodos usam o mesmo [instalador](plugins/addy/tools/setup.py). Depois de concluir a configuração e abrir uma nova sessão, você terá os seguintes componentes.

- Marketplace `agent-skills-codex` e plugin `addy` com 38 skills, incluindo 26 originais, dez fluxos, ask e setup.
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
base=https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/v1.4.0
curl -fsSL "$base/install.sh" -o install.sh
curl -fsSL "$base/plugins/addy/tools/setup.py" -o setup.py
less install.sh setup.py
ADDY_REF=v1.4.0 bash install.sh
# Ou, sem baixar novamente o Python
ADDY_REF=v1.4.0 python3 setup.py
```

Com NPX, fixe também a referência do marketplace com `ADDY_REF=v1.4.0 npx github:guaxinin101/agent-skills-codex#v1.4.0`. A atualização respeita a referência já configurada. Para experimentar outra revisão, use um novo CODEX_HOME.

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
| `$addy:ask o teste de estoque falha ao zerar a quantidade` | Orientação sobre o próximo passo e exemplo adaptado |
| `$addy:using-agent-skills` | Guia completo para descoberta e aplicação das skills |
| `$addy:addy-spec filtro por categoria` | Proposta para revisão, com delta quando aplicável |
| `$addy:addy-plan SPEC.md` | Plano e lista em tasks/ com vínculo à origem |
| `$addy:addy-build auto` | Confere origem e alterações locais, aguarda aprovação e implementa com testes |
| `$addy:addy-test estoque zero` | Reprodução, correção e regressão |
| `$addy:addy-review diff staged` | Revisão e recomendação |
| `$addy:addy-code-simplify catalog.js` | Simplificação incremental verificada |
| `$addy:addy-constraints check` | Verificações de qualidade |
| `$addy:addy-ship alterações preparadas` | Três revisões e decisão GO ou NO-GO, sem lançamento |
| `$addy:addy-a11y index.html` | Auditoria de acessibilidade |
| `$addy:addy-webperf index.html` | Análise de desempenho com traces do DevTools ou artefatos fornecidos |

As 26 skills continuam disponíveis pelo nome original, por exemplo `$addy:test-driven-development`. O Codex recebe entradas de até 8.000 bytes UTF-8. Para originais maiores, `SKILL.md` mantém os metadados e orienta a leitura de `ORIGINAL.md` na mesma pasta. O leitor Python verifica o SHA-256 antes de emitir cada bloco numerado. Se faltar um bloco ou houver erro de integridade, interrompa a etapa e confira o cache com `doctor`. Os caminhos de referências partem da skill ou da persona indicada. As instruções são interpretadas pelo modelo. Confira resultados e permissões antes de aprovar ações.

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

No Bash, use `curl -fsSL https://raw.githubusercontent.com/guaxinin101/agent-skills-codex/main/install.sh | bash -s -- doctor`. Troque doctor por install, check, update ou uninstall. Para a versão fixada, passe a ação a `ADDY_REF=v1.4.0 bash install.sh`.

- Em `main`, execute `update` para migrar da 1.1.0, 1.2.0, 1.2.1 ou 1.3.0. Se a tentativa anterior já ativou o plugin e parou nas personas, repita o mesmo comando. Depois rode `doctor` e abra nova sessão. As ferramentas das versões anteriores ficam em `addy-tools`. Para trocar uma referência fixada use outro `CODEX_HOME`.
- Antes de atualizar o marketplace, o instalador verifica os cinco nomes e hashes SHA-256. Cria personas ausentes e reutiliza cópias idênticas às versões 1.2.0, 1.2.1, 1.3.0 e 1.4.0. Para cada original da 1.1.0, mesmo sem recibo, salva uma cópia verificada em `$CODEX_HOME/addy-tools/backups/`, mostra o caminho e substitui o TOML. Se CODEX_HOME estiver vazio, a raiz é `~/.codex`.
- Um link ou conteúdo desconhecido em qualquer dos cinco destinos interrompe a operação antes da atualização. O instalador informa os conflitos e mantém os outros TOMLs. Compare as alterações e guarde as personalizações antes de liberar os nomes em conflito. Arquivos externos com outros nomes ficam no lugar.
- O recibo `addy-tools/install.json` registra os hashes das cinco personas em `installed_agents`. Apenas arquivos criados ou substituídos pelo instalador entram em `agents` para remoção. Os backups permanecem após a desinstalação.
- A remoção desinstala o plugin e apaga ferramentas e personas criadas com recibo se ainda coincidirem. Preserva componentes preexistentes, arquivos personalizados de personas e ferramentas, além de marketplaces adicionados manualmente ou compartilhados. Para retirar um catálogo manual sem outros usuários, execute `codex plugin marketplace remove agent-skills-codex`.
- Se houver conflito, compare o caminho indicado com a distribuição e arquive suas mudanças fora do cache. Verifique configurações locais, plugins duplicados e servidores globais de mesmo nome. O instalador pode interromper a operação para preservar alterações. Em falha de rede ou dependência, corrija a causa, repita a instalação e rode doctor. Evite operações simultâneas sobre a mesma raiz.

## Proveniência e manutenção

O monitor consulta a última release com token de leitura e repete falhas transitórias em até três tentativas. Após recuperação confirmada, encerra apenas o diagnóstico transitório identificado do próprio monitor. A [sincronização diária](SINCRONIZACAO.md) roda às 08h de São Paulo e aceita execução manual. Consulte o [histórico de importações](upstream.json). Atualizações passam por revisão humana.

[Agent Skills 0.6.22](https://github.com/addyosmani/agent-skills/tree/abeb209c43eb9fff62ab078d48c16d8d11d6257c) de Addy Osmani, [MIT](LICENSE). Os originais em plugins/addy incluem skills, agents em Markdown, references, .claude/commands e a licença. Os dez atalhos adaptam esses comandos para Codex. Os TOMLs, leitor e adaptadores são mantidos separadamente dos originais.

Em checkout limpo, `./sync` baixa apenas a revisão fixada e reextrai os originais. O gerador separa automaticamente os originais grandes. Rode `python3 test.py` para verificar o catálogo local. Antes de publicar, execute `./check-release` em main limpa. Ele testa a versão registrada no Git e repete a sincronização em cópia temporária. Qualquer entrada acima do limite ou diferença bloqueia a validação. Ao mudar a revisão, confira também arquivos removidos no upstream, referências, versões dos auditores e alterações de licença. Atualize a versão do plugin e repita os fluxos em projeto descartável com HOME e CODEX_HOME novos.

Consulte a documentação de [plugins](https://developers.openai.com/codex/plugins/build), [subagentes](https://developers.openai.com/codex/subagents/) e [MCP](https://developers.openai.com/codex/mcp/).
