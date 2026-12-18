---
name: ask
description: "Orienta o próximo passo no Addy conforme objetivo, contexto e estágio do trabalho. Use para escolher uma skill ou atalho, inclusive quando ainda não sabe por onde começar."
---

# Qual é o próximo passo?

Esta consulta é consultiva. Antes de orientar, aplique integralmente `addy:using-agent-skills`.
P é a raiz do plugin, dois níveis acima da pasta desta skill no catálogo. Expanda aliases.
Execute `python3 "P/tools/read-block" "P/skills/using-agent-skills/SKILL.md" 1`
com caminhos absolutos. O leitor valida e retorna o original. Leia separadamente
os blocos 2 até N, sem filtros, conferindo BEGIN e END i/N. Repita blocos truncados.
Se a leitura integral falhar, informe e pare. Para referências use o mesmo leitor,
com scripts/ e references/ relativos à pasta da skill, skills/ e agents/ relativos a P.
Não releia uma skill já carregada integralmente nesta consulta.

Identifique o objetivo, o que já existe, o estágio e o obstáculo atual usando o
contexto disponível. Se faltar um dado decisivo, faça uma pergunta curta e aguarde.
Não presuma que todo trabalho precisa recomeçar pela especificação.

Recomende um único próximo passo e explique por quê. Mostre um exemplo copiável
com o nome exato do catálogo e os argumentos adaptados ao caso. Prefira o atalho
quando corresponder ao pedido (por exemplo, `$addy:addy-plan docs/pagamento.md`
para decompor uma especificação aprovada). Para uma falha reproduzível, considere
`$addy:debugging-and-error-recovery investigue o teste que falha`.
Só se necessário, consulte o fluxo correspondente pelo mesmo leitor.

Uma consulta não autoriza iniciar o fluxo sugerido, modificar arquivos, instalar,
executar testes, delegar, publicar ou fazer deploy. Não invoque a si mesma.
