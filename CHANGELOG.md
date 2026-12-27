# Histórico de versões

## 1.4.0

- Integra Agent Skills 0.6.21, incluindo 0.6.20. Os 16 originais atualizados incluem o auditor de acessibilidade, a persona de desempenho e orientações de testes, segurança, migração e APIs. Permanecem 38 skills, dez atalhos, cinco personas e licença MIT.
- Os atalhos respeitam a política de testes do projeto, apresentam plano e tarefas juntos e usam traces do DevTools para desempenho. A pontuação de desempenho requer relatório Lighthouse com essa categoria.
- O monitor usa um job de leitura autenticado para consultar releases. Falhas transitórias têm até três tentativas, com diagnóstico por etapa e recuperação seletiva. Toda incorporação continua sujeita à revisão humana.
- Em instalações que acompanham main, rode `npx --yes github:guaxinin101/agent-skills-codex update`, depois `npx --yes github:guaxinin101/agent-skills-codex doctor` e abra nova sessão.

## 1.3.0

- Sincronização diária às 08h de São Paulo e execução manual no GitHub Actions. O monitor fixa a origem por SHA, registra diferenças e propõe mudanças para revisão humana. Incompatibilidades geram diagnóstico sem merge ou release automáticos.
- Catálogo gerado com conferência dos nomes durante o diagnóstico e testes de referências e compatibilidade. A base continua em Agent Skills 0.6.19, com 38 skills e cinco personas.
- Para instalações em main, execute `npx --yes github:guaxinin101/agent-skills-codex update` e depois `npx --yes github:guaxinin101/agent-skills-codex doctor`. Abra uma nova sessão.

## 1.2.1

- A atualização reconhece as cinco personas originais da 1.1.0 por nome e SHA-256 mesmo sem recibo. Salva backups antes de substituí-las e retoma instalações com o cache já atualizado.
- A verificação de conflitos ocorre antes de atualizar o marketplace. Cópias idênticas preexistentes e arquivos de terceiros continuam protegidos na remoção.
- Em instalações que acompanham main, execute `npx --yes github:guaxinin101/agent-skills-codex update`, depois `doctor` e abra nova sessão.

## 1.2.0

- `$addy:ask` consulta o guia completo de descoberta e recomenda o próximo passo com um exemplo adaptado ao projeto. Pode pedir esclarecimentos e aguarda uma solicitação para executar o fluxo.
- As 26 skills originais mantêm seus nomes e conteúdo. As 25 maiores agora têm entradas curtas e originais integrais ao lado delas. O catálogo tem 38 entradas.
- O leitor confere SHA-256 e entrega blocos numerados nas invocações diretas, nos dez atalhos, nas cinco personas e nas referências entre skills.
- O instalador atualiza personas intactas identificadas pelo recibo da 1.1.0 e preserva personalizações. Em instalações que acompanham main, use `npx github:guaxinin101/agent-skills-codex update` e abra nova sessão.

## 1.1.0

Instalador compartilhado por NPX, Bash e setup, diagnóstico e remoção com recibo.
