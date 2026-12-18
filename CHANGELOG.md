# Histórico de versões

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
