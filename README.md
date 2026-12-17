# Addy para Codex

Marketplace independente com dez fluxos em português, 26 skills originais de engenharia, cinco personas e integração Chrome DevTools MCP. Tudo que vem do Agent Skills está versionado aqui. A execução dispensa o plugin anterior e o checkout do upstream. Projeto comunitário sem afiliação oficial.

## Instalação

Testado com Codex CLI 0.177.4 em Linux x86_64. Use Git, Python 3.11+ e Bash. Revise as instruções e os comandos do plugin antes de ativá-lo. Evite manter duas instalações com as mesmas personas ou servidor MCP.

```bash
codex plugin marketplace add https://github.com/guaxinin101/agent-skills-codex.git --ref main
codex plugin add addy@agent-skills-codex
codex plugin list
codex mcp list
```

Abra uma sessão nova. O catálogo contém, por exemplo, `$addy:addy-plan`. Use o nome qualificado mostrado pelo Codex. A seleção de um nome curto antigo como `$addy-plan` pode variar entre clientes.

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

## Componentes adicionais

Use o caminho **Installed plugin root** informado por `codex plugin add` como P. Para a versão 1.0.0, na instalação padrão do CLI testado, os comandos são estes.

```bash
P="${CODEX_HOME:-$HOME/.codex}/plugins/cache/agent-skills-codex/addy/1.0.0"
bash "$P/tools/personas" install
bash "$P/tools/browser"
```

- **Personas**. O CLI testado não registrou os TOMLs internos como tipos nativos. O primeiro script copia as cinco definições para o diretório agents do Codex e recusa conflitos. Sem essa etapa o plugin pede agentes genéricos com as mesmas instruções. Ship, a11y e webperf pedem delegação automática em contexto novo quando chamados explicitamente. Escreva “sem delegar” para vetar. Sem suporte, permissão ou retorno, a análise passa à sessão principal com ressalva. Contextos compartilham arquivos. A instrução de somente leitura depende das restrições do ambiente.
- **Navegador**. O plugin registra chrome-devtools, mas o servidor falha ao iniciar até instalar suas dependências. O segundo script exige Node.js 24, npm, rede e bibliotecas do Chrome em Linux x86_64. Executa npm ci sem scripts de instalação e baixa Chrome Headless Shell e ChromeDriver 159.0.8154.6 em `~/.local/share/addy-codex/1`. Usa perfil isolado, sem telemetria do MCP ou consulta CrUX. Não altera seu PATH. As versões fixadas exigem revisão periódica. Use apenas alvos autorizados.
- **Permissões**. Abra nova sessão após instalar. O modo não interativo pode recusar navegação por falta de aprovação. Testes de laboratório dependem da página e da máquina. Sem medidas, trate os achados como potenciais. Auditoria automática não comprova conformidade WCAG.

Para executar os dois motores em uma URL local autorizada, defina URL e rode o comando abaixo. Confira se ambos indicam completed. O gate axe requer o array bruto gerado por axe, sem o relatório combinado.

```bash
PATH="$P/tools/audit-bin:$PATH" bash "$P/skills/accessibility-engineering/scripts/audit-a11y.sh" url "$URL" --json
bash "$P/tools/run" axe "$URL" --dir "$PWD" --save axe.json
node "$P/skills/constraint-driven-development/scripts/quality-gate.mjs" axe "$PWD/axe.json"
```

## Atualização e remoção

Depois de encerrar trabalhos que usam a versão antiga, faça backup de personalizações. Se instalou os TOMLs, execute `bash "$P/tools/personas" remove` com o P antigo. O script exige que os cinco arquivos coincidam. Se editados, compare manualmente. Para atualizar, execute os comandos abaixo e repita as etapas adicionais com o novo P.

```bash
codex plugin marketplace upgrade agent-skills-codex
codex plugin remove addy@agent-skills-codex
codex plugin add addy@agent-skills-codex
```

Para desinstalar, remova os TOMLs como acima, execute `codex plugin remove addy@agent-skills-codex` e `codex plugin marketplace remove agent-skills-codex`. Arquive separadamente a pasta do navegador. O CLI não gerencia os arquivos adicionais.

## Proveniência e manutenção

[Agent Skills 0.6.19](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488) de Addy Osmani, [MIT](LICENSE). Os originais em plugins/addy incluem skills, agents em Markdown, references, .claude/commands e a licença. Os dez atalhos adaptam esses comandos para Codex. Os TOMLs, leitor e adaptadores são mantidos separadamente dos originais.

Em checkout limpo, `./sync` baixa apenas a revisão fixada e reextrai os originais. Rode `python3 test.py` e `git diff --exit-code` para verificar a reprodução. Ao mudar a revisão, confira também arquivos removidos no upstream, referências, versões dos auditores e alterações de licença. Atualize a versão do plugin e repita os fluxos em projeto descartável com HOME e CODEX_HOME novos.

Consulte a documentação de [plugins](https://developers.openai.com/codex/plugins/build), [subagentes](https://developers.openai.com/codex/subagents/) e [MCP](https://developers.openai.com/codex/mcp/).
