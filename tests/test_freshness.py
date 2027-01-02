from io import BytesIO
import unittest
from unittest.mock import patch

import yaml

import freshness as f


class FreshnessTests(unittest.TestCase):
    def test_weekly_workflow(self):
        path = f.ROOT / ".github" / "workflows" / "freshness.yml"
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(workflow["on"]["schedule"], [{"cron": "17 5 * * 1"}])
        self.assertIn("workflow_dispatch", workflow["on"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        steps = workflow["jobs"]["freshness"]["steps"]
        self.assertTrue(any(step.get("run") == "python freshness.py" for step in steps))
        self.assertTrue(any(step.get("with", {}).get("path") == "freshness.json" for step in steps))

    def test_pins_and_launchers(self):
        cases = [
            ("npx", ["-y", "@org/name@2.0.0"], ("npm", "@org/name", "2.0.0")),
            ("npx", ["@org/name"], ("npm", "@org/name", "")),
            ("uvx", ["--from", "semgrep==1.190.0", "semgrep", "mcp"], ("pypi", "semgrep", "1.190.0")),
            ("uvx", ["--env-file", "vars", "falcon-mcp"], ("pypi", "falcon-mcp", "")),
            ("npx", ["mcp-remote@0.21.4", "https://example.org"], None),
            ("npx", ["expo", "install", "expo-mcp", "--dev"], ("npm", "expo-mcp", "")),
        ]
        for cmd, args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(f.package({"command": cmd, "args": args}), expected)

    @patch("freshness.request")
    def test_unknown_destinations_never_requested(self, request):
        for key in ["unlisted", "jina"]:
            row = f.check({"id": key, "install": {"url": "https://example.org/mcp"}})
            self.assertIn(row["status"], ("manual", "unavailable"))
        with self.assertRaises(f.Unavailable):
            f.package({"command": "npx", "args": ["https://example.org/pkg"]})
        with self.assertRaises(f.Unavailable):
            f.package({"command": "uvx", "pip": "wrong", "args": ["right"]})
        request.assert_not_called()

    def test_sse_ignores_other_messages(self):
        stream = BytesIO(b': keepalive\n\ndata: {"method":"notify"}\n\n'
                         b'data: {"id":2,\ndata: "result":{}}\n\n')
        self.assertEqual(f.event_result(stream, 2), {"id": 2, "result": {}})

    @patch("freshness.request")
    def test_full_discovery_and_pagination(self, request):
        hello = {"capabilities": {"tools": {}}, "serverInfo": {"version": "2.0"},
                 "protocolVersion": f.PROTOCOL}
        tool = {"name": "a", "inputSchema": {"type": "object"}}
        request.side_effect = [
            ({"id": 1, "result": hello}, "s123"),
            (None, None),
            ({"id": 2, "result": {"tools": [tool], "nextCursor": "more"}}, None),
            ({"id": 3, "result": {"tools": [dict(tool, name="b")]}}, None),
        ]
        row = f.check({"id": "jina", "version": "1.0", "install": {"url": f.PUBLIC["jina"]},
                       "tools": [{"name": "a", "input_schema": {}}, {"name": "c", "input_schema": {}}]})
        self.assertEqual(row["status"], "review")
        self.assertEqual((row["added"], row["removed"], row["schema"]), (["b"], ["c"], ["a"]))
        self.assertEqual([c.args[1]["method"] for c in request.call_args_list],
                         ["initialize", "notifications/initialized", "tools/list", "tools/list"])
        self.assertEqual(request.call_args.args[1]["params"], {"cursor": "more"})
        self.assertEqual(request.call_args.args[2]["Mcp-Session-Id"], "s123")

    @patch("freshness.request", side_effect=f.Unavailable("HTTP 401"))
    def test_no_false_removals_on_auth_failure(self, request):
        row = f.check({"id": "jina", "install": {"url": f.PUBLIC["jina"]},
                       "tools": [{"name": "existing", "input_schema": {}}]})
        self.assertEqual(row["status"], "unavailable")
        self.assertNotIn("removed", row)

    def test_schema_preserves_property_names(self):
        obj = {"type": "string", "description": "Text"}
        schema = {"properties": {"title": obj, "description": obj}}
        self.assertEqual(f.structure(schema)["properties"],
                         {"title": {"type": "string"}, "description": {"type": "string"}})

    @patch("freshness.request")
    def test_package_change_and_missing_executable(self, request):
        card = {"id": "sample", "version": "1.0.0",
                "install": {"command": "npx", "args": ["-y", "pkg@1.0.0"]}}
        request.return_value = ({"version": "2.0.0", "bin": "run.js"}, None)
        self.assertEqual(f.check(card)["changes"], ["launch pin", "version"])
        request.return_value = ({"version": "2.0.0"}, None)
        self.assertEqual(f.check(card)["status"], "unavailable")

    @patch("freshness.proxy_version", return_value="2.1")
    def test_proxy_version_and_endpoint_are_independent(self, version):
        card = {"id": "sample", "version": "1.0",
                "install": {"url": "https://example.org/v2", "command": "npx",
                            "args": ["-y", "mcp-remote@2.0", "https://example.org/v1"]}}
        row = f.check(card)
        self.assertEqual(row["changes"], ["proxy endpoint", "proxy pin"])
        self.assertEqual(row["proxy"], "2.1")

    @patch("freshness.request")
    def test_pinned_image(self, request):
        request.return_value = ({"tag_name": "v2.4.2"}, None)
        card = {"id": "github", "version": "2.4.2", "install": {
            "command": "docker", "args": ["run", "ghcr.io/github/github-mcp-server:v2.4.0"]}}
        self.assertEqual(f.check(card)["changes"], ["launch pin"])
