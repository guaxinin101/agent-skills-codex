---
name: setup
description: Complete ou verifique a instalação do Addy quando o usuário solicitar $addy:setup.
---

Localize esta pasta pelo catálogo ativo e expanda aliases. A raiz P do plugin fica dois níveis acima de skills/setup. Use o caminho absoluto real de P.

Explique que a instalação usa rede, npm ci com lock sem scripts, Chrome Headless Shell, ChromeDriver, MCP, axe, pa11y e cinco personas em CODEX_HOME. Respeite permissões e escopo. Se a instalação foi solicitada execute `python3 "P/tools/setup.py" install`. Se o pedido for somente diagnóstico execute `python3 "P/tools/setup.py" doctor`. Nunca interprete argumentos do usuário como shell. Não altere aprovações nem remova conflitos. Em erro informe a saída relevante e como retomar. Sem terminal, dê o comando NPX do README. Após sucesso, peça para abrir nova sessão e conferir o catálogo e chrome-devtools. Não afirme que o navegador navegou só com o diagnóstico.
