"""Simula releases, branches e API sem acessar o GitHub."""
import json
import shutil
import tempfile
from pathlib import Path
from contextlib import chdir
from unittest.mock import patch

import monitor as bot
import upstream as up


def fixture(path):
    shutil.copytree("plugins", path / "plugins")
    shutil.copytree(".agents", path / ".agents")
    for name in ("test.py", "generate.py", "README.md", "LICENSE", "package.json", "install.sh"):
        shutil.copy(name, path)
    up.git("init", "-q", "-b", "main", cwd=path)
    up.git("add", ".", cwd=path)
    commit(path)
    up.git("fetch", "-q", str(Path.cwd()), "refs/tags/v1.1.0:refs/tags/v1.1.0", cwd=path)


def commit(path):
    up.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
           "commit", "-qam", "fixture", cwd=path)


def test(root):
    origin = root / "source"
    origin.mkdir()
    up.git("init", "-q", cwd=origin)
    for name in up.SECTIONS:
        src = up.PLUGIN / name
        (origin / name).parent.mkdir(exist_ok=True)
        if src.is_file():
            shutil.copy(src, origin / name)
        else:
            shutil.copytree(src, origin / name,
                            ignore=shutil.ignore_patterns("*.toml", "addy-*", "ask", "setup"))
    for original in origin.glob("skills/*/ORIGINAL.md"):
        original.replace(original.with_name("SKILL.md"))
    (origin / "docs").mkdir()
    (origin / "docs/agents.md").write_text("doc")
    up.git("add", ".", cwd=origin)
    commit(origin)
    up.git("tag", "0.6.19", cwd=origin)
    pin = up.resolve("0.6.19")
    checkout = root / "checkout"
    checkout.mkdir()
    fixture(checkout)
    remote = root / "remote"
    up.git("init", "--bare", "-q", remote)
    up.git("remote", "add", "origin", remote, cwd=checkout)
    with chdir(checkout), patch.object(bot, "latest") as latest:
        up.HISTORY.write_text(json.dumps([pin]))
        latest.return_value = "0.6.19"
        assert bot.prepare()["kind"] == "none"
        latest.return_value = "0.5.20"
        assert bot.prepare()["kind"] == "none"
        latest.return_value = "0.6.20\n@all"
        assert bot.prepare()["kind"] == "issue"
        latest.return_value = "0.6.20"
        up.git("tag", "0.6.20", cwd=origin)
        assert bot.prepare()["kind"] == "none"
        up.git("tag", "-d", "0.6.20", cwd=origin)
        demo = origin / "skills/demo/SKILL.md"
        demo.parent.mkdir()
        demo.write_text("---\nname: demo\ndescription: demo\n---\n" + "x" * 8200)
        doc = origin / "references/testing-patterns.md"
        doc.write_text(doc.read_text() + "\n@all\n")
        up.git("add", ".", cwd=origin)
        commit(origin)
        up.git("tag", "0.6.20", cwd=origin)
        plan = bot.prepare()
        assert plan["kind"] == "pr" and "demo" in plan["body"] and "@all" not in plan["body"], plan
        assert (up.PLUGIN / "skills/demo/ORIGINAL.md").read_bytes() == demo.read_bytes()
        with patch.object(bot, "api", side_effect=[[], {}, [{}]]) as api:
            bot.publish(plan, "run")
            bot.publish(plan, "run")
            assert api.call_count == 3 and api.call_args_list[1].args[0] == "pulls"
            assert up.git("branch", "--show-current").strip() == b"main"
            bot.push(plan["branch"])  # recuperação após criação da branch
        latest.return_value = "0.6.21"
        doc.unlink()
        commit(origin)
        up.git("tag", "0.6.21", cwd=origin)
        issue = bot.prepare()
        assert issue["kind"] == "issue" and "Remoções" in issue["body"]
        assert (up.PLUGIN / "references/testing-patterns.md").exists()
        with patch.object(bot, "api", side_effect=[[], {}, [], {}]) as api:
            bot.publish(issue, "run")
            title = api.call_args_list[1].args[1]["title"]
            api.side_effect = [[dict(title=title, number=4)], {}]
            bot.publish(issue, "run")
            assert api.call_args.args[0] == "issues/4" and api.call_args.args[2] == "PATCH"
        up.git("tag", "-f", "0.6.20", cwd=origin)
        assert "movida" in bot.prepare()["body"]
        up.git("tag", "-f", "0.6.20", "HEAD~", cwd=origin)
        up.git("restore", "--source=HEAD~", "references/testing-patterns.md", cwd=origin)
        doc.write_text("[erro](missing.md)")
        up.git("add", ".", cwd=origin)
        commit(origin)
        up.git("tag", "0.6.22", cwd=origin)
        latest.return_value = "0.6.22"
        assert "Falha no catálogo" in bot.prepare()["body"]
        latest.side_effect = OSError("private")
        failure = bot.prepare()
        assert failure["kind"] == "issue" and "private" not in failure["body"]


with tempfile.TemporaryDirectory() as tmp, patch.object(up, "SOURCE", tmp + "/source"):
    test(Path(tmp))
for name in ("skills/ask/SKILL.md", "skills/demo/../../setup.py", "agents/x.toml",
             "skills/demo/.git/config", "skills/demo/@all", "tools/run"):
    try:
        up.validate_path(name)
    except up.Invalid:
        continue
    raise AssertionError(name)
print("OK simulações isoladas")
