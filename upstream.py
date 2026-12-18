"""Materializa blobs de um commit sem checkout, hooks ou extração de tar."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

from generate import entry

SOURCE = "https://github.com/addyosmani/agent-skills"
PLUGIN = Path("plugins/addy")
HISTORY = Path("upstream.json")
LOCAL = {"ask", "setup"}
SECTIONS = ["LICENSE", "agents", "references", "skills", ".claude/commands"]


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def git(*args, cwd="."):
    return subprocess.check_output(["git", *args], cwd=cwd, stderr=subprocess.PIPE)


def version(tag):
    require(re.fullmatch(r"v?(0|[1-9][0-9]{0,8})(\.(0|[1-9][0-9]{0,8})){2}", tag),
            "Tag estável fora do formato esperado")
    return tuple(map(int, tag.lstrip("v").split(".")))


def resolve(tag):
    version(tag)
    ref = "refs/tags/" + tag
    lines = git("ls-remote", SOURCE, ref, ref + "^{}").decode().splitlines()
    refs = {name: value for value, name in map(str.split, lines)}
    require(ref in refs, "Tag ausente")
    obj = refs[ref]
    sha = refs.get(ref + "^{}", obj)
    require(all(re.fullmatch("[a-f0-9]{40}", s) for s in (obj, sha)), "SHA inválido")
    return dict(tag=tag, object=obj, sha=sha)


def validate_path(name):
    parts = name.split("/")
    require(all(re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}", part)
                or (i == 0 and part == ".claude") for i, part in enumerate(parts))
            and len(name) <= 240, "Caminho não permitido")
    if parts[0] == "skills":
        require(len(parts) >= 3 and re.fullmatch("[a-z0-9-]+", parts[1])
                and parts[1] not in LOCAL and not parts[1].startswith("addy-")
                and parts[-1] != "ORIGINAL.md"
                and (len(parts) == 3 or parts[-1] != "SKILL.md"), "Colisão com catálogo")
    else:
        require(re.fullmatch(r"LICENSE|agents/[^/]+\.md|references/.+\.md|\.claude/commands/[^/]+\.md",
                             name), "Componente inesperado")


def snapshot(sha):
    require(re.fullmatch("[a-f0-9]{40}", sha), "SHA inválido")
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        def read(*args):
            return git(*args, cwd=tmp)
        read("init", "-q")
        read("fetch", "-q", "--depth=1", "--no-tags", SOURCE, sha)
        require(read("rev-parse", "FETCH_HEAD^{commit}").decode().strip() == sha, "Commit divergente")
        tree = read("ls-tree", "-rlz", sha, "--", *SECTIONS, "docs/agents.md")
        total = 0
        for record in tree.rstrip(b"\0").split(b"\0"):
            info, raw = record.split(b"\t", 1)
            mode, kind, oid, size = info.split()
            require(mode in (b"100644", b"100755") and kind == b"blob", "Link ou submódulo")
            total += int(size)
            require(total <= 16_000_000 and len(result) < 500, "Volume fora do limite")
            name = raw.decode()
            if name == "docs/agents.md":  # Link externo ao pacote nas cinco personas.
                continue
            validate_path(name)
            data = read("cat-file", "blob", oid)
            data.decode()
            result[name] = (data, int(mode, 8) & 0o777)
        require(b"\tdocs/agents.md\0" in tree, "Documento externo das personas ausente")
    return result


def render(files):
    require("LICENSE" in files and files["LICENSE"][0].strip(), "Licença ausente")
    output = {Path("LICENSE"): files["LICENSE"]}
    names = {name.split("/")[1] for name in files if name.startswith("skills/")}
    require(names and all(f"skills/{n}/SKILL.md" in files for n in names), "Skill incompleta")
    for name, (data, mode) in files.items():
        path = PLUGIN / name
        if path.name == "SKILL.md":
            header = data.split(b"\n---", 1)[0].decode()
            require(re.findall(r"^name: (.+)$", header, re.M) == [path.parent.name],
                    "Nome de skill divergente")
            short = entry(data)
            if short != data:
                output[path.with_name("ORIGINAL.md")] = (data, 0o644)
            data = short
        output[path] = (data, mode)
    local = LOCAL | {p.parent.name for p in PLUGIN.glob("skills/addy-*/SKILL.md")}
    output[PLUGIN / "catalog.json"] = ((json.dumps(sorted(names | local), indent=2) + "\n").encode(), 0o644)
    return output


def materialize(output, previous):
    for path in output.keys() | previous.keys():
        require(not any(p.is_symlink() for p in (path, *path.parents)), "Link local")
        if path in previous:
            require(path.is_file() and (path.read_bytes(), 0o755 if path.stat().st_mode & 0o100 else 0o644)
                    == previous[path], "Original local divergente")
        elif previous:
            require(not path.exists(), "Colisão local")
    for path in previous.keys() - output.keys():
        path.unlink()
    for path, (data, mode) in output.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


if __name__ == "__main__":
    pin = json.loads(HISTORY.read_text())[-1]
    materialize(render(snapshot(pin["sha"])), {})
