"""Compare the registry with release metadata and public MCP discovery.

Read only. Never execute commands from cards or invoke server tools.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import HTTPSConnection, HTTPException
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import quote, urlsplit

import yaml

from validate import McpValidator


ROOT = Path(__file__).resolve().parent
# Explicit opt-in, independent of submitted YAML. Only these exact URLs receive POST.
PUBLIC = {
    "altworthy": "https://altworthy.com/mcp",
    "blockvectra": "https://docs.blockvectra.com/mcp",
    "byteclear": "https://byteclear.dev/mcp",
    "huggingface": "https://huggingface.co/mcp",
    "jina": "https://mcp.jina.ai/v1",
    "mint-free-3d-models": "https://mcp.mint.gg/mcp/library",
    "neverapply": "https://neverapply.co/mcp",
    "openai-developer-docs": "https://developers.openai.com/mcp",
    "shop-nobi": "https://api.nobi.ai/v1/shop/mcp",
    "x402-preflight": "https://x402.chikocorp.com/mcp"
}
# A registry identifier must also match the published endpoint.
REGISTRY = {
    "agentmail": "to.agentmail/agentmail",
    "amplitude": "com.amplitude/mcp-server",
    "atlassian-mcp": "com.atlassian/atlassian-mcp-server",
    "axiom": "co.axiom/mcp",
    "docsy": "io.github.getremcp/docsy",
    "figma": "com.figma.mcp/mcp",
    "gitlab": "com.gitlab/mcp",
    "improvado-mcp": "io.improvado/mcp",
    "jira": "com.atlassian/atlassian-mcp-server",
    "maeve-social": "com.maevesocial/maeve-social",
    "miro": "io.github.miroapp/mcp-server",
    "mux": "com.mux/mcp",
    "postman": "com.postman/postman-mcp-server",
    "prisma": "io.prisma/mcp",
    "sanity": "io.sanity.www/mcp",
    "zapier": "com.zapier/mcp"
}
RELEASES = {
    "github": "github/github-mcp-server",
    "terraform": "hashicorp/terraform-mcp-server",
    "elasticsearch": "elastic/mcp-server-elasticsearch",
}

VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,99}")
PACKAGE = re.compile(r"(?:@[\w.-]+/)?[A-Za-z0-9_][\w.-]*", re.ASCII)
LIMIT = 12 * 1024 * 1024
PROTOCOL = "2025-06-18"


class Unavailable(Exception):
    """Public data could not be safely compared."""


def event_result(response, req_id):
    """Read one JSON-RPC result without waiting for the SSE stream to end."""
    deadline = time.monotonic() + 20
    remaining = LIMIT
    lines = []
    while remaining > 0 and time.monotonic() < deadline:
        line = response.readline(remaining + 1)
        if not line:
            break
        remaining -= len(line)
        if remaining < 0:
            break
        line = line.rstrip(b"\r\n")
        if line.startswith(b"data:"):
            lines.append(line[5:].lstrip())
        elif not line and lines:
            message = json.loads(b"\n".join(lines))
            if message.get("id") == req_id:
                return message
            lines.clear()
    raise Unavailable("SSE result missing or over limit")


def request(url, payload=None, headers=None):
    """No redirects, cookies, system credentials or inherited client sessions."""
    target = urlsplit(url)
    conn = HTTPSConnection(target.netloc, timeout=12)
    fields = {"User-Agent": "OpenModelsRegistry/1.0 (+https://openmodels.run/contact)",
              "Accept": "application/json"}
    data = None
    if payload:
        fields.update(headers)
        fields.update({"Accept": "application/json, text/event-stream",
                       "Content-Type": "application/json"})
        data = json.dumps(payload)
    try:
        path = target.path + ("?" + target.query if target.query else "")
        conn.request("POST" if data else "GET", path or "/", data, fields)
        response = conn.getresponse()
        if response.status not in (200, 202, 204):
            raise Unavailable(f"HTTP {response.status}")
        if payload and "id" not in payload:
            return None, None
        if payload and "text/event-stream" in response.getheader("Content-Type", ""):
            body = event_result(response, payload["id"])
        else:
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise Unavailable("response over limit")
            body = json.loads(raw)
        return body, response.getheader("Mcp-Session-Id")
    finally:
        conn.close()


def discover(key):
    url = PUBLIC[key]
    headers = {"MCP-Protocol-Version": PROTOCOL}

    def rpc(method, req_id=None, **params):
        msg = {"jsonrpc": "2.0", "method": method}
        if req_id is not None:
            msg.update(id=req_id, params=params)
        data, session = request(url, msg, headers)
        if req_id is None:
            return
        if data.get("id") != req_id or not isinstance(data.get("result"), dict):
            raise Unavailable("no matching RPC result")
        if method == "initialize" and session:
            if not re.fullmatch(r"[!-~]{1,1024}", session):
                raise Unavailable("invalid session identifier")
            headers["Mcp-Session-Id"] = session
        return data["result"]

    hello = rpc("initialize", 1, protocolVersion=PROTOCOL, capabilities={},
                clientInfo={"name": "OpenModelsRegistry", "version": "1.0.0"})
    if "tools" not in hello["capabilities"]:
        raise Unavailable("no public tool discovery")
    protocol = hello["protocolVersion"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", protocol):
        raise Unavailable("invalid protocol version")
    headers["MCP-Protocol-Version"] = protocol
    rpc("notifications/initialized")
    tools, cursors, params = {}, set(), {}
    for number in range(2, 12):
        page = rpc("tools/list", number, **params)
        if not isinstance(page["tools"], list):
            raise Unavailable("invalid tools")
        for tool in page["tools"]:
            name = tool["name"]
            if not isinstance(name, str) or not 1 <= len(name) <= 128 or name in tools:
                raise Unavailable("invalid or duplicate tool name")
            if not isinstance(tool["inputSchema"], dict):
                raise Unavailable("invalid tool schema")
            tools[name] = tool["inputSchema"]
        cursor = page.get("nextCursor")
        if not cursor:
            return hello["serverInfo"].get("version"), tools
        if not isinstance(cursor, str) or cursor in cursors or len(cursor) > 4096:
            raise Unavailable("invalid page cursor")
        cursors.add(cursor)
        params = {"cursor": cursor}
    raise Unavailable("too many pages")


def package(install):
    command, args = install.get("command"), list(install.get("args", []))
    if command not in ("npx", "uvx"):
        return
    while args and args[0] in ("--env-file", "--yes", "-y", "--from"):
        args = args[2 if args[0] == "--env-file" else 1:]
    if not args:
        raise Unavailable("missing package")
    spec = args[0]
    kind, label = ("npm", "npm") if command == "npx" else ("pypi", "pip")
    if spec == "expo" and args[1:2] == ["install"]:
        spec = args[2]
    name, sep, pin = spec.rpartition("==" if "==" in spec else "@")
    if not sep or not name:
        name, pin = spec, ""
    if not PACKAGE.fullmatch(name) or (kind == "pypi" and "/" in name):
        raise Unavailable("unsupported package spec")
    if install.get(label, name) != name:
        raise Unavailable("package and launch command disagree")
    if name == "mcp-remote":
        return
    return kind, name, pin if pin != "latest" else ""


@lru_cache(maxsize=1)
def proxy_version():
    meta, _ = request("https://registry.npmjs.org/mcp-remote/latest")
    if not meta.get("bin") or not VERSION.fullmatch(meta["version"]):
        raise Unavailable("invalid mcp-remote metadata")
    return meta["version"]


def check_proxy(install, row):
    if install.get("command") != "npx":
        return
    args = [x for x in install.get("args", []) if x not in ("-y", "--yes")]
    if not args or args[0].split("@")[0] != "mcp-remote":
        return
    if install.get("url") and args[1] != install["url"]:
        row["changes"].append("proxy endpoint")
    pin = args[0].partition("@")[2]
    row["proxy"] = proxy_version()
    if pin and pin not in ("latest", row["proxy"]):
        row["changes"].append("proxy pin")


def release(card):
    key, install = card["id"], card.get("install", {})
    if key in RELEASES:
        link = f"https://api.github.com/repos/{RELEASES[key]}/releases/latest"
        meta, _ = request(link)
        pin = ""
        if install.get("command") == "docker":
            args = [a for a in install["args"] if not a.startswith("-")]
            image = next((a for a in args if "/" in a), "")
            pin = image.rpartition(":")[2].removeprefix("v") if ":" in image else ""
        return link, meta["tag_name"].removeprefix("v"), pin
    spec = package(install)
    if spec:
        kind, name, pin = spec
        escaped = quote(name, safe="@")
        if kind == "npm":
            link = f"https://registry.npmjs.org/{escaped}/latest"
            meta, _ = request(link)
            if not meta.get("bin"):
                raise Unavailable("npm package has no executable")
            version = meta["version"]
        else:
            link = f"https://pypi.org/pypi/{escaped}/json"
            meta, _ = request(link)
            version = meta["info"]["version"]
        return link, version, pin
    if key in REGISTRY:
        name = quote(REGISTRY[key], safe="")
        link = f"https://registry.modelcontextprotocol.io/v0.1/servers/{name}/versions/latest"
        meta, _ = request(link)
        server = meta["server"]
        if server["name"] != REGISTRY[key] or install.get("url") not in {
            x["url"] for x in server.get("remotes", [])
        }:
            raise Unavailable("registry endpoint mismatch")
        return link, server["version"], ""


def structure(value):
    """Compare constraints, ignoring annotations and preserving property names."""
    if isinstance(value, list):
        return [structure(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {}
    for key, child in value.items():
        if key in ("description", "title", "examples", "$schema", "$comment"):
            continue
        if key in ("properties", "patternProperties", "$defs", "definitions", "dependentSchemas"):
            out[key] = {k: structure(v) for k, v in child.items()}
        elif key in ("required", "type") and isinstance(child, list):
            out[key] = sorted(child)
        elif key in ("const", "enum", "default"):
            out[key] = child
        else:
            out[key] = structure(child)
    return out


def check(card):
    key = card["id"]
    old = card.get("version")
    row = {"id": key, "version": old, "status": "manual", "tools": "manual", "changes": []}
    changes = row["changes"]
    try:
        check_proxy(card.get("install", {}), row)
        if key in PUBLIC:
            if card.get("install", {}).get("url") != PUBLIC[key]:
                raise Unavailable("public URL changed")
            row["source"] = PUBLIC[key]
            version, tools = discover(key)
            known = {t["name"]: t["input_schema"] for t in card.get("tools", [])}
            row.update(tools="compared", added=sorted(tools.keys() - known.keys()),
                       removed=sorted(known.keys() - tools.keys()),
                       schema=sorted(k for k in tools.keys() & known.keys()
                                     if structure(tools[k]) != structure(known[k])))
            changes.extend(k for k in ("added", "removed", "schema") if row[k])
        else:
            found = release(card)
            if not found:
                if changes:
                    row["status"] = "review"
                elif "proxy" in row:
                    row["status"] = "proxy only"
                return row
            row["source"], version, pin = found
            if pin and pin != version:
                changes.append("launch pin")
            if key == "aws":
                # The version belongs to the local signing proxy, not the hosted API.
                row["proxy"] = version
                return dict(row, status="review" if changes else "proxy only")
        if version is not None and not VERSION.fullmatch(version):
            raise Unavailable("unsupported release identifier")
        row["latest"] = version
        if old and version and old.removeprefix("v") != version.removeprefix("v"):
            changes.append("version")
        row["status"] = "review" if changes else ("matched" if old and version else "unversioned")
    except (Unavailable, HTTPException, OSError, KeyError, ValueError, TypeError,
            AttributeError, IndexError, RecursionError) as exc:
        row.update(status="unavailable",
                   reason=str(exc) if isinstance(exc, Unavailable) else type(exc).__name__)
    return row


def main():
    paths = McpValidator(ROOT).server_files()
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(check, [yaml.safe_load(p.read_text()) for p in paths]))
    counts = Counter(r["status"] for r in rows)
    totals = dict(servers=len(rows), tool_lists=sum(r["tools"] == "compared" for r in rows),
                  versions=sum(bool(r.get("latest") and r["version"]) for r in rows),
                  statuses=dict(counts))
    report = dict(checked_at=datetime.now(timezone.utc).isoformat(), totals=totals, servers=rows)
    Path("freshness.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = ["## MCP catalog freshness", "",
             f"{len(rows)} cards · {totals['versions']} version comparisons · "
             f"{totals['tool_lists']} public tool lists",
             "", " · ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
             "Manual, proxy-only and unavailable entries still need a server review. "
             "Different release channels may use different version schemes.", "",
             "| Card | Result |", "| --- | --- |"]
    for row in rows:
        if row["status"] in ("review", "unavailable"):
            key = row["id"]
            reason = row.get("reason") or ", ".join(row["changes"])
            lines.append(f"| {key} | {reason} |")
            print(f"::warning file=servers/{key}.yaml::{reason}")
    print(json.dumps(totals))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
            out.write("\n".join(lines) + "\n")
    if not totals["versions"] or not totals["tool_lists"] or counts["unavailable"] > len(rows) / 5:
        raise SystemExit("Insufficient coverage. Inspect freshness.json and retry.")


if __name__ == "__main__":
    main()
