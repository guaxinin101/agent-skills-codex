"""Decisão sem credenciais e publicação explícita em etapas distintas do Actions."""
import json
import os
import subprocess
import sys
import re
from pathlib import Path

import upstream as up

REPO = "guaxinin101/agent-skills-codex"
WEB = "https://github.com/" + REPO
API = "repos/" + REPO


TRANSIENT_TITLE = "Addy • releases/latest • falha transitória"
MARKER = "<!-- addy-monitor:releases-latest:transient:v1 -->"
RUN_URL = WEB + "/actions/runs/"
BOT = "github-actions[bot]"


class Transient(up.Invalid):
    pass


def latest():
    kind, _, value = os.environ.get("UPSTREAM_RESULT", "").partition(":")
    if kind == "tag":
        up.version(value)
        return value
    if kind in ("transient", "error") and re.fullmatch(
            r"HTTP [1-5][0-9]{2}|rede ou timeout|resposta inválida|credencial ausente", value):
        raise (Transient if kind == "transient" else up.Invalid)(value)
    raise up.Invalid("Resultado da consulta inválido")


def inventory(old, new):
    return {
        "inclusões": sorted(new.keys() - old.keys()),
        "alterações": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
        "remoções": sorted(old.keys() - new.keys()),
    }


def report(delta):
    paths = sum(delta.values(), [])
    impacts = {"adaptadores e TOMLs": (".claude/", "agents/"),
               "auditores e dependências": ("skills/accessibility-", "skills/performance-",
                                             "skills/constraint-", "agents/", "skills/web-"),
               "licença": ("LICENSE",)}
    lines = [f"- {label} ({len(items)}): " + ", ".join(f"`{p}`" for p in items)
             for label, items in delta.items()]
    for label, prefixes in impacts.items():
        lines.append(f"- Revisar {label}: " + ("sim" if any(p.startswith(prefixes) for p in paths)
                                              else "sem alteração direta"))
    return "\n".join(lines)


def validate():
    run = subprocess.run([sys.executable, "-B", "test.py"], capture_output=True)
    up.require(run.returncode == 0, "Falha no catálogo, referências, personas ou auditores. Rode python3 test.py")


def inspect(plan):
    history = json.loads(up.HISTORY.read_text())
    old = history[-1]
    plan.update(tag=old["tag"], body=f"Base: {up.SOURCE}/tree/{old['sha']}\n")
    plan["stage"] = "releases/latest"
    tag = latest()
    plan["stage"] = "tag fixada"
    up.require(up.resolve(old["tag"]) == {k: old[k] for k in ("sha", "tag", "object")},
               "Tag fixada movida")
    if up.version(tag) < up.version(old["tag"]):
        return "Release anterior ignorada"
    plan["confirmed"] = True
    if tag == old["tag"]:
        return "Sem mudanças"
    up.require(up.version(tag) > up.version(old["tag"]), "Tags distintas com a mesma versão")
    plan["tag"] = tag
    plan["stage"] = "tag candidata"
    pin = up.resolve(tag)
    plan["body"] += f"Diff: {up.SOURCE}/compare/{old['sha']}...{pin['sha']}\n\n"
    plan["stage"] = "originais da base"
    before = up.snapshot(old["sha"])
    plan["stage"] = "originais candidatos"
    after = up.snapshot(pin["sha"])
    plan["stage"] = "inventário"
    delta = inventory(before, after)
    plan["body"] += report(delta)
    if not any(delta.values()):
        return "Sem mudanças nos componentes"
    up.require(not delta["remoções"], "Remoções exigem migração manual")
    up.require("LICENSE" not in delta["alterações"], "Licença alterada")
    plan["stage"] = "geração do catálogo"
    base, candidate = up.render(before), up.render(after)
    up.materialize(candidate, base)
    history.append(dict(pin, **delta))
    up.HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n")
    readme = Path("README.md")
    text = readme.read_text().replace(f"Agent Skills {old['tag']}", f"Agent Skills {tag}")
    text = text.replace(old["sha"], pin["sha"])
    for label, offset in [("skills,", 0), ("originais", -12), ("skills continuam", -12)]:
        n, m = [len(json.loads(out[up.PLUGIN / "catalog.json"][0])) for out in (base, candidate)]
        text = text.replace(f"{n+offset} {label}", f"{m+offset} {label}")
    readme.write_text(text)
    plan["stage"] = "compatibilidade"
    validate()
    plan["stage"] = "revalidação da tag"
    up.require(up.resolve(tag) == pin, "Tag movida durante a execução")
    plan["stage"] = "preparação do diff"
    up.git("add", "--", up.HISTORY, readme, *sorted(base.keys() | candidate.keys()))
    major, minor, patch = up.version(json.loads(Path("package.json").read_text())["version"])
    suggested = f"{major}.{minor+1}.0" if delta["inclusões"] else f"{major}.{minor}.{patch+1}"
    plan.update(kind="pr", branch="sync/addy-" + tag + "-" + pin["sha"][:12])
    plan["body"] += (f"\n\nVersão sugerida: **{suggested}**. Catálogo, leitor, hashes, limite de "
                     "8.000 bytes, referências e testes de compatibilidade passaram.\n\n"
                     "Revisão humana obrigatória. Confira o diff completo, instruções, scripts, "
                     "atalhos, TOMLs, licença e versões dos auditores. Teste a instalação isolada "
                     "e prepare versões e notas antes da publicação.")
    return "Proposta pronta"


def prepare():
    plan = {"stage": "histórico", "kind": "none", "tag": "upstream", "body": ""}
    try:
        result = inspect(plan)
    except (up.Invalid, ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        if isinstance(error, up.Invalid):
            reason = str(error)
        elif isinstance(error, subprocess.CalledProcessError):
            reason = f"Git retornou código {error.returncode}"
        elif isinstance(error, OSError):
            reason = "erro de entrada ou saída"
        else:
            reason = "conteúdo ou metadados inválidos"
        result = f"{plan['stage']} · {reason}"
        if isinstance(error, Transient):
            plan["transient"] = reason
        plan["kind"] = "issue"
        plan["body"] += "\n\n" + result + ". Verifique a origem e repita a execução manual."
    print(result)
    plan["body"] += "\n\n" + result if plan["kind"] == "none" else ""
    return plan


def api(route, payload=None, method="POST"):
    args = ["gh", "api", API + "/" + route]
    if payload is None:
        args.extend(["--paginate", "--slurp"])
        return sum(json.loads(subprocess.check_output(args)), [])
    args.extend(["-X", method, "--input", "-"])
    return json.loads(subprocess.check_output(args, input=json.dumps(payload).encode()))


def push(branch):
    ref = "refs/heads/" + branch
    git = up.git
    auth = ("-c", "credential.helper=!gh auth git-credential")
    if git(*auth, "ls-remote", "origin", ref):
        git(*auth, "fetch", "--depth=1", "origin", ref)
        up.require(git("rev-parse", "FETCH_HEAD^{tree}") == git("write-tree"),
                   "Branch existente divergente. Revise manualmente.")
        return
    git("-c", "user.name=github-actions[bot]", "-c",
        "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit", "-qm", "Sincroniza " + branch)
    git(*auth, "push", "origin", "HEAD:" + ref)


def transient_body(status, run):
    return f"{MARKER}\n\nreleases/latest · {status}\n\nEvidências: {run}"


def owned(row):
    user = row.get("user", {})
    return ("pull_request" not in row and user.get("login") == BOT
            and user.get("id") == 41898282 and user.get("type") == "Bot")


def transient_issue(row):
    if not owned(row) or row["title"] != TRANSIENT_TITLE:
        return False
    pattern = transient_body(r"(?:HTTP [45][0-9]{2}|rede ou timeout)", re.escape(RUN_URL) + "[0-9]+")
    return bool(re.fullmatch(pattern, row.get("body") or ""))


def recover():
    for row in api("issues?state=open&creator=github-actions%5Bbot%5D&per_page=100"):
        if row["state"] == "open" and transient_issue(row):
            api("issues/" + str(row["number"]), dict(state="closed", state_reason="completed"), "PATCH")
            print("Consulta recuperada, diagnóstico transitório encerrado", row["number"])


def publish(plan, run):
    tag = plan["tag"]
    title = "Addy • " + tag
    body = plan["body"][:58000] + "\n\nEvidências: " + run
    if plan["kind"] == "issue":
        title += " • sincronização bloqueada"
        if "transient" in plan:
            title = TRANSIENT_TITLE
            body = transient_body(plan["transient"], run)
        rows = api("issues?state=all&creator=github-actions%5Bbot%5D&per_page=100")
        for row in rows:
            if owned(row) and row["title"] == title and ("transient" not in plan or transient_issue(row)):
                api("issues/" + str(row["number"]), dict(body=body, state="open"), "PATCH")
                return
        api("issues", dict(title=title, body=body))
    elif plan["kind"] == "pr":
        branch = plan["branch"]
        if api(f"pulls?state=all&head={REPO.split('/')[0]}:{branch}&base=main"):
            print("Proposta já registrada")
        else:
            push(branch)
            api("pulls", dict(title=title, body=body, head=branch, base="main",
                              maintainer_can_modify=False))
    if plan["kind"] in ("none", "pr") and plan.get("confirmed"):
        recover()


if __name__ == "__main__":
    target = Path(os.environ["RUNNER_TEMP"]) / "plan.json"
    if sys.argv[1] == "prepare":
        plan = prepare()
        target.write_text(json.dumps(plan))
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("kind=" + plan["kind"], file=out)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            print(plan["kind"], plan["tag"], plan["body"], file=out)
    elif sys.argv[1] == "publish":
        publish(json.loads(target.read_text()), WEB + "/actions/runs/" + os.environ["GITHUB_RUN_ID"])
