#!/usr/bin/env python3
"""Instalador compartilhado pelo marketplace, npx e install.sh."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

if sys.version_info < (3, 11):
    sys.exit("Requer Python 3.11+")
import tomllib

VERSION = "1.4.0"
MARKET = "agent-skills-codex"
PLUGIN = "addy@" + MARKET
URL = "https://github.com/guaxinin101/agent-skills-codex.git"
HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
BASE = HOME / "addy-tools"
RUNTIME = BASE / VERSION
STATE = BASE / "install.json"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(root, *, runtime=False):
    result = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            content = b"link:" + os.fsencode(os.readlink(path))
        elif runtime and path.relative_to(root).match(
                "browser/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome_debug.log"):
            # ChromeDriver pode criar este log ao iniciar o navegador.
            continue
        elif path.is_file():
            content = path.read_bytes()
        else:
            continue
        result.update(os.fsencode(path.relative_to(root)) + b"\0")
        result.update(hashlib.sha256(content).digest())
    return result.hexdigest()

LEGACY = "f1ac31a5d8c6768629924dd38049924604c0d144c297d776e4ea068149129f48"


# SHA-256 de v1.1.0 por nome, disponíveis antes de alterar o marketplace.
LEGACY_AGENTS = {
    "accessibility-auditor.toml": "a8a68a965cf27f84f6f91345457a36bf9bf26c12d6ecac667c29923450f31309",
    "code-reviewer.toml": "7b11e4898802d52362b79cd53704ef2ae5716e376f4f23ea4138a701741abc07",
    "security-auditor.toml": "637e41bc61787051e5d9f803a4d3e06939964e0f5ef05e6c40e643fb19be857f",
    "test-engineer.toml": "05c9a22b21cecf9dc03e0ea76bf05d29c1f5d40edbdd8ac63f6e3210fc8977d4",
    "web-performance-auditor.toml": "527cc2e26ce3ba552ba1056eaeaae0e9ca86bec811b40933aa1cc063671a3d31"
}


# SHA-256 de v1.2.0 por nome, disponíveis antes de alterar o marketplace.
CURRENT = {
    "accessibility-auditor.toml": "e3eaecd5be93939ebf137600795169d5c88a009eade26ffc74c798652e9c0818",
    "code-reviewer.toml": "d8dbc6b19d1fb40956e0e458c9fa62f4c616b6d85658a06ba6f8f3cfb426d2f8",
    "security-auditor.toml": "b879dbcd6ec2de60ddc3c556393f0a62107bbe32517e9c73841206abc38d94e9",
    "test-engineer.toml": "886f086883f05a4df8d936495a3d3a05bc4ad6ade482a56c1d49e016bb59f647",
    "web-performance-auditor.toml": "832f26385da1c88ab6d657fa4cafa6d6ce5c858eb552e120d128543647addd94"
}


def cli(*args):
    return json.loads(subprocess.check_output(["codex", *args, "--json"], text=True))


def save(state):
    BASE.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=BASE, mode="w", delete=False) as tmp:
        json.dump(state, tmp)
    os.replace(tmp.name, STATE)


def installed():
    return next((p for p in cli("plugin", "list", "--marketplace", MARKET)["installed"]
                 if p["pluginId"] == PLUGIN), None)


def marketplace():
    return next((m for m in cli("plugin", "marketplace", "list")["marketplaces"]
                 if m["name"] == MARKET), None)


def cache_root(plugin, state):
    # A primeira execução via marketplace ainda não tem recibo do plugin add.
    version = plugin["version"]
    path = Path(state["root"]) if state.get("root") else HOME / "plugins/cache" / MARKET / "addy" / version
    require(path.is_dir() and not path.is_symlink(), f"Cache ausente ou link: {path}")
    require(path.is_relative_to(HOME) and path.name == version and path.parent.name == "addy",
            "Raiz inválida. Confira o recibo em " + str(STATE))
    return path


def check_runtime(base):
    for name in ("axe", "pa11y", "chrome-devtools-mcp"):
        subprocess.run([base / "node_modules/.bin" / name, "--version"], check=True)
    for name in ("chrome-headless-shell", "chromedriver"):
        binary, = (base / "browser" / name).glob(f"*/*/{name}")
        subprocess.run([binary, "--version"], check=True)


def check(root):
    plugin = installed()
    require(plugin and plugin["enabled"] and plugin["version"] == VERSION,
            "Plugin inativo ou desatualizado. Execute update.")
    skills = list((root / "skills").glob("*/SKILL.md"))
    require(sorted(f.parent.name for f in skills) == json.loads((root / "catalog.json").read_text()), "Catálogo incompleto")
    require(all(f.stat().st_size <= 8000 for f in skills), "Skill acima de 8000 bytes")
    require((root / "skills/ask/SKILL.md").is_file(), "Skill ask ausente")
    mcp = cli("mcp", "get", "chrome-devtools")
    expected = json.loads((root / ".mcp.json").read_text())["mcpServers"]["chrome-devtools"]
    require(mcp["enabled"] and all(mcp["transport"][k] == v for k, v in expected.items()),
            "MCP chrome-devtools ausente ou em conflito")
    check_runtime(RUNTIME)
    print(f"OK Addy {VERSION}: {root}\n{len(skills)} skills, 5 personas, chrome-devtools e binários. Abra nova sessão.")


def remove(state, plugin, market, config):
    if plugin:
        options = config.get("plugins", {}).get(PLUGIN, {})
        require(options == {"enabled": True}, "Preservada configuração personalizada do plugin")
        subprocess.run(["codex", "plugin", "remove", PLUGIN], check=True)
    for name, sha in state.get("agents", {}).items():
        path = HOME / "agents" / name
        require(path.parent == HOME / "agents" and name.endswith(".toml"), "Recibo inválido")
        if (name in CURRENT and sha in (CURRENT[name], LEGACY_AGENTS[name])
                and not path.is_symlink() and path.is_file() and checksum(path) == sha):
            path.unlink()
        elif path.exists() or path.is_symlink():
            print("Preservado:", path)
    if state.get("runtime") and RUNTIME.exists():
        if not RUNTIME.is_symlink() and digest(RUNTIME, runtime=True) == state["runtime"]:
            shutil.rmtree(RUNTIME)
        else:
            print("Preservado:", RUNTIME)
    if market and state.get("market") == market["root"]:
        entries = config.get("plugins", {})
        shared = any(k != PLUGIN and k.endswith("@" + MARKET) for k in entries)
        if not shared and clean(market):
            subprocess.run(["codex", "plugin", "marketplace", "remove", MARKET], check=True)
        else:
            print("Marketplace compartilhado ou alterado preservado")
    STATE.unlink(missing_ok=True)
    print("Remoção concluída. Componentes preexistentes ou sem recibo foram preservados.")


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scan_agents(diagnostic, *, report=True):
    dest = HOME / "agents"
    require(not dest.is_symlink() and (not dest.exists() or dest.is_dir()),
            f"Diretório compartilhado ou inválido preservado: {dest}")
    found = {}
    conflicts = []
    for name, expected in CURRENT.items():
        path = dest / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            conflicts.append(f"Link ou arquivo especial preservado: {path}")
            continue
        sha = checksum(path) if path.exists() else None
        found[name] = sha
        if diagnostic and sha is None:
            conflicts.append(f"Persona ausente: {path}")
        elif sha != expected and (diagnostic or sha not in (None, LEGACY_AGENTS[name])):
            conflicts.append(f"Conflito preservado: {path}")
    for path in dest.glob("*.toml"):
        if report and path.name not in CURRENT:
            print("Persona externa preservada:", path)
    require(not conflicts, "\n".join(conflicts + ["Compare com a distribuição antes de repetir update."]))
    return found


def install_agents(source, state, plan):
    dest = HOME / "agents"
    dest.mkdir(exist_ok=True)
    require(scan_agents(False, report=False) == plan, "Personas alteradas durante a instalação. Repita update.")
    managed = state.setdefault("agents", {})
    for name, previous in plan.items():
        path = dest / name
        target = CURRENT[name]
        if previous == target:
            if state.get("pending_agent") != name:
                if managed.get(name) != target:
                    managed.pop(name, None)
                continue
        else:
            if previous:
                backups = BASE / "backups"
                require(not backups.is_symlink(), f"Link preservado: {backups}")
                backups.mkdir(mode=0o700, parents=True, exist_ok=True)
                backup = Path(tempfile.mkdtemp(dir=backups)) / name
                shutil.copyfile(path, backup)
                require(checksum(backup) == previous, f"Backup divergente: {backup}")
                print("Backup:", backup, flush=True)
            # O recibo pendente cobre interrupção entre a troca atômica e save.
            state["pending_agent"] = name
            save(state)
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                staged = Path(tmp) / name
                staged.write_bytes((source / "agents" / name).read_bytes())
                require(checksum(staged) == target, f"Origem alterada: {name}")
                if previous:
                    require(not path.is_symlink() and path.is_file() and checksum(path) == previous,
                            f"Persona alterada durante a instalação: {path}")
                    os.replace(staged, path)
                else:
                    os.link(staged, path)
        managed[name] = target
        state.pop("pending_agent", None)
        save(state)
    state["installed_agents"] = scan_agents(True, report=False)
    save(state)


def clean(market):
    status = subprocess.check_output(["git", "-C", market["root"], "status", "--porcelain",
                                      "--ignored", "--untracked-files=all"], text=True)
    return all(line == "?? .codex-marketplace-install.json" for line in status.splitlines())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", default="install",
                        choices=["install", "update", "doctor", "check", "uninstall"])
    action = parser.parse_args().action
    diagnostic = action in ("doctor", "check")
    system = platform.system(), platform.machine()
    print(*system, "CODEX_HOME =", HOME, flush=True)
    require(system == ("Linux", "x86_64"), "Suporte atual: Linux x86_64")
    require(HOME.is_absolute() and HOME != Path("/"), "Use CODEX_HOME absoluto")
    os.environ["CODEX_HOME"] = str(HOME)
    for binary in ("git", "codex", "bash", "node", "npm"):
        if action == "uninstall" and binary in ("node", "npm"):
            continue
        require(shutil.which(binary), f"Instale {binary}")
        version = subprocess.check_output([binary, "--version"], text=True).splitlines()[0]
        if binary == "node":
            require(int(version.split(".")[0].strip("v")) >= 24, "Requer Node.js 24+")
        print(binary, version)
    HOME.mkdir(parents=True, exist_ok=True)
    require(not BASE.is_symlink() and not STATE.is_symlink(), "Link em " + str(BASE))
    config_path = HOME / "config.toml"
    config = tomllib.loads(config_path.read_text()) if config_path.exists() else {}
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    market = marketplace()
    plugin = installed()
    ref = os.getenv("ADDY_REF", "main")
    require(ref in ("main", "v" + VERSION), "ADDY_REF inválida")
    if market:
        source = market["marketplaceSource"]
        require(source["sourceType"] == "git" and source["source"].removesuffix(".git") == URL[:-4],
                "Marketplace homônimo preservado. Confira codex plugin marketplace list.")
        current = config["marketplaces"][MARKET].get("ref", "main")
        require("ADDY_REF" not in os.environ or current == ref,
                f"Marketplace já configurado em {current}. Use outro CODEX_HOME para outra revisão.")
    if plugin:
        # O CLI pode trocar o cache ao atualizar o marketplace, antes de
        # concluirmos ferramentas e personas. Só retome com a nova cópia íntegra.
        cache = HOME / "plugins/cache" / MARKET / "addy"
        old = Path(state.get("root", "."))
        resumed = (market is not None and old.parent == cache
                   and old.name in ("1.1.0", "1.2.0", "1.2.1", "1.3.0")
                   and plugin["version"] in ("1.2.0", "1.2.1", "1.3.0", VERSION)
                   and tuple(map(int, old.name.split("."))) < tuple(map(int, plugin["version"].split("."))))
        root = cache_root(plugin, {} if resumed else state)
        expected = state.get("digest")
        if resumed:
            require(clean(market), "Marketplace modificado durante atualização")
            expected = digest(Path(market["root"]) / "plugins/addy")
        if plugin["version"] == "1.0.0":
            expected = LEGACY
        elif not expected and market:
            expected = digest(Path(market["root"]) / "plugins/addy")
        require(digest(root) == expected, f"Cache alterado. Preserve e compare antes de continuar: {root}")
        require(plugin["enabled"], "Plugin desativado. Verifique a configuração antes de prosseguir.")
    if action == "uninstall":
        require(not (HOME / "agents").is_symlink(), "Diretório de agentes compartilhado preservado")
        return remove(state, plugin, market, config)
    require("chrome-devtools" not in config.get("mcp_servers", {}),
            "MCP global chrome-devtools preservado. Resolva a duplicidade antes de instalar.")
    plan = scan_agents(diagnostic)
    if diagnostic:
        require(plugin and market and STATE.exists(), "Instalação incompleta. Execute install.")
    elif not market:
        result = cli("plugin", "marketplace", "add", URL, "--ref", ref)
        state["market"] = result["installedRoot"]
        save(state)
        market = marketplace()
    elif action == "update" or (plugin and plugin["version"] != VERSION):
        require(clean(market), "Marketplace modificado. Faça backup e reconcilie as mudanças.")
        result = cli("plugin", "marketplace", "upgrade", MARKET)
        require(not result["errors"], f"Falha de atualização: {result}")
    source = Path(market["root"]) / "plugins/addy"
    require(clean(market), "Marketplace modificado. Confira o checkout antes de continuar.")
    require((source / "tools/setup.py").is_file() and
            checksum(source / "tools/setup.py") == checksum(Path(__file__)),
            "Versões divergentes. Use o instalador da mesma revisão e update.")
    require({f.name: checksum(f) for f in (source / "agents").glob("*.toml")} == CURRENT,
            "Personas divergentes da distribuição")
    require(not RUNTIME.is_symlink(), "Link preservado: " + str(RUNTIME))
    if RUNTIME.exists():
        require(state.get("runtime") == digest(RUNTIME, runtime=True),
                f"Ferramentas alteradas. Arquive {RUNTIME} e repita install.")
    elif diagnostic:
        sys.exit("Ferramentas ausentes. Execute install.")
    else:
        BASE.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BASE) as tmp:
            stage = Path(tmp) / "tools"
            subprocess.run(["bash", source / "tools/browser", stage], check=True)
            check_runtime(stage)
            state["runtime"] = digest(stage, runtime=True)
            save(state)
            stage.rename(RUNTIME)
    if not diagnostic:
        if not plugin or plugin["version"] != VERSION or digest(root) != digest(source):
            result = cli("plugin", "add", PLUGIN)
            root = Path(result["installedPath"])
        require(digest(root) == digest(source), "Cache divergente. Confira codex plugin list.")
        state.update(root=str(root), digest=digest(root))
        save(state)
        install_agents(source, state, plan)
    check(root)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Falha: {error}. Confira dependências e rede, repita install e execute doctor.")
