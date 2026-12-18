"""Gera as entradas do catálogo a partir do arquivo Git extraído por sync."""
from hashlib import sha256
from pathlib import Path
import re
import sys

LIMIT = 8000
ROOT = Path(__file__).resolve().parent / "plugins/addy"


def entry(data):
    text = data.decode("utf-8")
    header = re.match(r"---\r?\n.*?\r?\n---\r?\n", text, re.S)
    if not header or not all(f"\n{k}:" in header[0] for k in ("name", "description")):
        raise ValueError("Metadados ausentes")
    if len(data) <= LIMIT:
        return data
    name = re.search(r"^name: (.+)$", header[0], re.M)[1].strip()
    result = f"""{header[0]}
<!-- ORIGINAL.md sha256={sha256(data).hexdigest()} -->
Original de Addy Osmani, licença MIT em ../../LICENSE.

Primeira ação obrigatória: execute o leitor abaixo e aplique o original integral.
Não use cat ou leitura direta, pois isso ignora a conferência de integridade.
P é a raiz do plugin, dois níveis acima da pasta desta skill no catálogo.
Expanda aliases e use caminhos absolutos. Execute uma chamada por bloco, sem filtros,
começando com `python3 "P/tools/read-block" "P/skills/{name}/SKILL.md" 1`.
O leitor valida o SHA-256 e entrega diretamente o original, sem reabrir esta entrada.
Continue com 2 até N conforme BEGIN. Confira BEGIN e END i/N de cada saída.
Se faltar um bloco, houver erro ou truncamento, repita separadamente. Se persistir,
informe a falha e suspenda a etapa. Nunca execute uma leitura parcial como completa.

Resolva scripts/, references/ e ../ a partir da pasta do original, skills/ e agents/
a partir de P. Para outras skills use o mesmo leitor em P/skills/nome/SKILL.md,
inclusive em referências cruzadas. Não recarregue skills já lidas nesta consulta.
Respeite o escopo solicitado e as permissões vigentes.
""".encode()
    if len(result) > LIMIT:
        raise ValueError("Metadados excedem o limite da entrada")
    return result


def generate(source, dest):
    for path in source.glob("*/SKILL.md"):
        target = dest / path.relative_to(source)
        data = path.read_bytes()
        short = entry(data)
        original = target.with_name("ORIGINAL.md")
        if short != data:
            original.write_bytes(data)
        elif original.exists():
            if entry(original.read_bytes()) != target.read_bytes():
                raise ValueError(f"Original local divergente em {original}")
            original.unlink()
        target.write_bytes(short)
    for path in dest.rglob("SKILL.md"):
        data = path.read_bytes()
        if len(data) > LIMIT or entry(data) != data:
            raise ValueError(f"Entrada inválida em {path}")


if __name__ == "__main__":
    generate(Path(sys.argv[1]), ROOT / "skills")
