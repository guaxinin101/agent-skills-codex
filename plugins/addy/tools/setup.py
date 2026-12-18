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

VERSION = "1.2.0"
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
    require(len(skills) == 38, "Catálogo incompleto")
    require(all(f.stat().st_size <= 8000 for f in skills), "Skill acima de 8000 bytes")
    require((root / "skills/ask/SKILL.md").is_file(), "Skill ask ausente")
    mcp = cli("mcp", "get", "chrome-devtools")
    expected = json.loads((root / ".mcp.json").read_text())["mcpServers"]["chrome-devtools"]
    require(mcp["enabled"] and all(mcp["transport"][k] == v for k, v in expected.items()),
            "MCP chrome-devtools ausente ou em conflito")
    check_runtime(RUNTIME)
    print(f"OK Addy {VERSION}: {root}\n38 skills, 5 personas, chrome-devtools e binários. Abra nova sessão.")


def remove(state, plugin, market, config):
    if plugin:
        options = config.get("plugins", {}).get(PLUGIN, {})
        require(options == {"enabled": True}, "Preservada configuração personalizada do plugin")
        subprocess.run(["codex", "plugin", "remove", PLUGIN], check=True)
    for name, sha in state.get("agents", {}).items():
        path = HOME / "agents" / name
        require(path.parent == HOME / "agents" and name.endswith(".toml"), "Recibo inválido")
        if not path.is_symlink() and path.is_file() and checksum(path) == sha:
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
        old = HOME / "plugins/cache" / MARKET / "addy/1.1.0"
        resumed = (plugin["version"] == VERSION and state.get("root") == str(old)
                   and not old.exists() and market is not None)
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
    agents = list((source / "agents").glob("*.toml"))
    require(len(agents) == 5, "Personas incompletas")
    dest = HOME / "agents"
    require(not dest.is_symlink(), f"Diretório compartilhado preservado: {dest}")
    replacements = {}
    for agent in agents:
        path = dest / agent.name
        require(not path.is_symlink(), f"Link preservado: {path}")
        if path.exists() and checksum(path) != checksum(agent):
            previous = state.get("agents", {}).get(path.name)
            require(not diagnostic and checksum(path) == previous,
                    f"Conflito preservado: {path}. Compare com {agent} e execute install novamente.")
            replacements[path] = previous
        require(not diagnostic or path.is_file(), f"Persona ausente: {path}")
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
            stage.rename(RUNTIME)
            save(state)
    if not diagnostic:
        if not plugin or plugin["version"] != VERSION or digest(root) != digest(source):
            result = cli("plugin", "add", PLUGIN)
            root = Path(result["installedPath"])
        require(digest(root) == digest(source), "Cache divergente. Confira codex plugin list.")
        state.update(root=str(root), digest=digest(root))
        save(state)
        dest.mkdir(exist_ok=True)
        for agent in agents:
            path = dest / agent.name
            if path in replacements or not path.exists():
                if path in replacements:
                    require(not path.is_symlink() and checksum(path) == replacements[path],
                            f"Persona alterada durante a instalação: {path}")
                    with tempfile.NamedTemporaryFile(dir=dest, delete=False) as out:
                        out.write(agent.read_bytes())
                    os.replace(out.name, path)
                else:
                    with path.open("xb") as out:
                        out.write(agent.read_bytes())
                state.setdefault("agents", {})[path.name] = checksum(agent)
                save(state)
    check(root)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Falha: {error}. Confira dependências e rede, repita install e execute doctor.")
