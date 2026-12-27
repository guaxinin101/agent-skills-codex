"""Consulta pública autenticada no job de leitura. Só exporta dados validados."""
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request

from upstream import Invalid, version

URL = "https://api.github.com/repos/addyosmani/agent-skills/releases/latest"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(token):
    req = urllib.request.Request(URL, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
    })
    with urllib.request.build_opener(NoRedirect).open(req, timeout=30) as response:
        data = json.load(response)
    if data["draft"] is not False or data["prerelease"] is not False:
        raise Invalid("release instável")
    version(data["tag_name"])
    return data["tag_name"]


def seconds(headers, key):
    value = headers.get(key, "")
    return int(value) if re.fullmatch("[0-9]{1,12}", value) else 0


def lookup(token):
    if not token:
        return "error:credencial ausente"
    for attempt in range(1, 4):
        delay = 2 ** attempt
        try:
            return "tag:" + fetch(token)
        except urllib.error.HTTPError as error:
            status = f"HTTP {error.code}"
            headers = error.headers or {}
            limited = headers.get("X-RateLimit-Remaining") == "0"
            if error.code == 403 and (limited or "Retry-After" in headers) or error.code == 429:
                reset = seconds(headers, "X-RateLimit-Reset") - int(time.time()) if limited else 0
                retry = seconds(headers, "Retry-After")
                delay = max(delay, reset, retry or (0 if reset > 0 else 60 * attempt))
            elif error.code in (408, 500, 502, 503, 504):
                delay = max(delay, seconds(headers, "Retry-After"))
            else:
                return "error:" + status
        except (TimeoutError, urllib.error.URLError, ConnectionError, http.client.HTTPException):
            status = "rede ou timeout"
        except (ValueError, TypeError, KeyError):
            return "error:resposta inválida"
        print(f"releases/latest · tentativa {attempt}/3 · {status}")
        if attempt == 3 or delay > 150:
            return "transient:" + status
        time.sleep(delay)


if __name__ == "__main__":
    result = lookup(os.environ.get("GITHUB_TOKEN"))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("result=" + result, file=output)
