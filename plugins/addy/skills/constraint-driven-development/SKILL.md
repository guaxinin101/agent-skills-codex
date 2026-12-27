---
name: constraint-driven-development
description: Establishes a project's quality bar as a written contract and stops agents quietly lowering it. Interviews the user on which dimensions matter, supplies sane default thresholds when they have no number in mind, records everything in CONSTRAINTS.md, and watches the diff for a weakened bar — new @ts-ignore or eslint-disable suppressions, skipped or deleted tests, assertions stripped out, unimplemented stubs, thresholds edited down. Use when no quality bar is written down, when the user says "set up constraints" or "define our standards", when the user wants dimensions they care about — accessibility, web performance, coverage — set up as enforced constraints, when an agent keeps silencing checks or skipping tests to get to green, when you need a coverage or performance threshold and don't know what number to pick, or when an agent writes more code than anyone will read.
---

<!-- ORIGINAL.md sha256=d0828c321be248912c0475b596b2270b6cdbb5d6c06988e54f8639e3033f34cf -->
Original de Addy Osmani, licença MIT em ../../LICENSE.

Primeira ação obrigatória: execute o leitor abaixo e aplique o original integral.
Não use cat ou leitura direta, pois isso ignora a conferência de integridade.
P é a raiz do plugin, dois níveis acima da pasta desta skill no catálogo.
Expanda aliases e use caminhos absolutos. Execute uma chamada por bloco, sem filtros,
começando com `python3 "P/tools/read-block" "P/skills/constraint-driven-development/SKILL.md" 1`.
O leitor valida o SHA-256 e entrega diretamente o original, sem reabrir esta entrada.
Continue com 2 até N conforme BEGIN. Confira BEGIN e END i/N de cada saída.
Se faltar um bloco, houver erro ou truncamento, repita separadamente. Se persistir,
informe a falha e suspenda a etapa. Nunca execute uma leitura parcial como completa.

Resolva scripts/, references/ e ../ a partir da pasta do original, skills/ e agents/
a partir de P. Para outras skills use o mesmo leitor em P/skills/nome/SKILL.md,
inclusive em referências cruzadas. Não recarregue skills já lidas nesta consulta.
Respeite o escopo solicitado e as permissões vigentes.
