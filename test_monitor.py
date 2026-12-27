"""Simula releases, branches e API sem acessar o GitHub."""
import json
import os
import urllib.error
import lookup
import shutil
import tempfile
from pathlib import Path
from contextlib import chdir
from unittest.mock import patch

import monitor as bot
import upstream as up


BOT = dict(login="github-actions[bot]", id=41898282, type="Bot")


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
        with patch.object(bot, "api", side_effect=[[], {}, [], [{}], []]) as api:
            bot.publish(plan, "run")
            bot.publish(plan, "run")
            assert api.call_count == 5 and api.call_args_list[1].args[0] == "pulls"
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
            api.side_effect = [[dict(title=title, number=4, user=BOT)], {}]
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


def http(code, headers=None):
    return urllib.error.HTTPError("private", code, "private", headers or {}, None)


def probe(effects, expected, waits):
    with patch.object(lookup, "fetch", side_effect=effects) as fetch, patch.object(lookup.time, "sleep") as sleep:
        assert lookup.lookup("private") == expected
        assert fetch.call_count == len(waits) + 1
        assert [call.args[0] for call in sleep.call_args_list] == waits


probe([http(503), TimeoutError("private"), "0.6.21"], "tag:0.6.21", [2, 4])
probe([http(429, {"Retry-After": "5"})] * 3, "transient:HTTP 429", [5, 5])
probe([http(403, {"X-RateLimit-Remaining": "0"})] * 3, "transient:HTTP 403", [60, 120])
probe([http(403)], "error:HTTP 403", [])
probe([http(401)], "error:HTTP 401", [])
probe([http(404)], "error:HTTP 404", [])
probe([ValueError("private")], "error:resposta inválida", [])
probe([urllib.error.URLError("private")] * 3, "transient:rede ou timeout", [2, 4])
assert lookup.lookup(None) == "error:credencial ausente"
with patch.object(lookup.urllib.request, "build_opener") as opener:
    import io
    opener.return_value.open.return_value = io.BytesIO(b'{"tag_name":"0.6.21","draft":false,"prerelease":false}')
    assert lookup.lookup("private") == "tag:0.6.21"
    request = opener.return_value.open.call_args.args[0]
    assert request.full_url == lookup.URL and request.get_header("Authorization") == "Bearer private"

with patch.dict(os.environ, UPSTREAM_RESULT="transient:HTTP 503"):
    failure = bot.prepare()
    assert failure["kind"] == "issue" and "releases/latest · HTTP 503" in failure["body"]
    run = bot.RUN_URL + "1234"
    with patch.object(bot, "api", side_effect=[[], {}]) as api:
        bot.publish(failure, run)
        row = dict(api.call_args.args[1], number=7, user=BOT, state="open")
    with patch.object(bot, "api", side_effect=[[row], {}]) as api:
        bot.publish(failure, run)
        assert api.call_args.args[0] == "issues/7" and api.call_args.args[1]["state"] == "open"
    os.environ["UPSTREAM_RESULT"] = "error:HTTP 401"
    assert "transient" not in bot.prepare()
    os.environ["UPSTREAM_RESULT"] = "tag:0.6.21\nprivate"
    assert "private" not in bot.prepare()["body"]
    pin = json.loads(up.HISTORY.read_text())[-1]
    os.environ["UPSTREAM_RESULT"] = "tag:" + pin["tag"]
    with patch.object(up, "resolve", return_value={k: pin[k] for k in ("sha", "tag", "object")}):
        success = bot.prepare()
    assert success["kind"] == "none" and success["confirmed"]
    unsafe = [dict(row, number=9, **change) for change in [
        dict(title="Addy • 0.6.19 • sincronização bloqueada"), dict(user=dict(BOT, id=1)),
        dict(user=dict(BOT, type="User")), dict(state="closed"), dict(pull_request={}),
        dict(body="falha permanente"), dict(body=row["body"] + "\nmodificação manual"),
        dict(body=row["body"].replace(bot.WEB, "https://example.com")),
    ]]
    with patch.object(bot, "api", side_effect=[unsafe + [row], {}]) as api:
        bot.publish(success, run)
        assert api.call_count == 2 and api.call_args.args == (
            "issues/7", {"state": "closed", "state_reason": "completed"}, "PATCH")
    with patch.object(bot, "api") as api:
        bot.publish(dict(success, confirmed=False), run)
        api.assert_not_called()
print("OK simulações isoladas")
