"""MCP servers (protocol and tools), SSN masking, To Do, health and dashboard."""
import io
import json

from aitools import comms, health, importer, jobs, search, todo
from aitools.mcp_servers import SERVERS

from tests.helpers import KitTestCase


def call(srv, name, **args):
    r = srv.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": name, "arguments": args}})
    res = r["result"]
    return res["isError"], res["content"][0]["text"]


class McpTests(KitTestCase):
    def test_protocol_over_stdio(self):
        srv = SERVERS["wiki-lookup"]()
        lines = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                         "clientInfo": {"name": "t", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "nope"},
        ]
        out = io.StringIO()
        srv.run(io.StringIO("\n".join(json.dumps(x) for x in lines) + "\n"), out)
        resp = [json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in resp], [1, 2, 3])
        self.assertEqual(resp[0]["result"]["protocolVersion"], "2025-06-18")
        names = {t["name"] for t in resp[1]["result"]["tools"]}
        self.assertTrue({"wiki_page", "find_article", "source_pages", "key_dates", "check_quote"} <= names)
        self.assertEqual(resp[2]["error"]["code"], -32601)

    def test_all_three_servers_list_tools(self):
        for name, make in SERVERS.items():
            r = make().handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            self.assertTrue(r["result"]["tools"], name)

    def test_tools_on_synthetic_local_and_ssn_mask(self):
        self.add_documents()
        self.add_comms()
        importer.scan()
        search.index()
        comms.update()
        ws_srv, wl, cl = (SERVERS[n]() for n in ("workspace-search", "wiki-lookup", "comms-log"))
        err, text = call(ws_srv, "search", query="arbitration written notice")
        self.assertFalse(err)
        self.assertIn("page", text)
        err, text = call(wl, "source_pages", source_id="S0001", pages="3")
        self.assertIn("GRIEVANCE PROCEDURE", text)
        err, text = call(wl, "check_quote", source_id="S0001", page=3, quote="within five (5) working days")
        self.assertTrue(json.loads(text)["found"])
        err, text = call(wl, "wiki_page", path="../AGENTS.md")
        self.assertTrue(err)  # can't leave wiki/
        err, text = call(cl, "search", query="warning Rivera", kinds=["email"])
        self.assertFalse(err)
        rid = json.loads(text)[0]["id"]
        err, text = call(cl, "get", id=rid)
        self.assertIn("[SSN on file]", text)
        self.assertNotIn("123-45-6789", text)
        err, text = call(cl, "overview")
        kinds = {r["kind"] for r in json.loads(text)}
        self.assertTrue({"email", "sms", "call", "transcript"} <= kinds)


class OutputTests(KitTestCase):
    def test_jobs_todo_health_dashboard(self):
        self.add_documents()
        self.add_comms()
        (self.ws / "wiki" / "cases" / "rivera.md").write_text(
            '---\ntitle: "Case: Rivera v. Acme"\ncase_status: open\nnext_step: "File step 2 by Friday"\n---\n', encoding="utf-8")
        (self.ws / "NEEDS-YOU.md").write_text("# Needs you\n\n- [ ] Finish the calendar flow\n", encoding="utf-8")
        venv_py = self.root / ".venv" / "Scripts" / "python.exe"
        venv_py.parent.mkdir(parents=True)
        venv_py.write_text("")
        for job in ("import", "comms", "todo-brief", "health"):
            r = jobs.JOBS[job]()
            self.assertNotIn("error", r, job)
        lists = list((self.ws / "Daily To Do").glob("????-??-??.md"))
        self.assertEqual(len(lists), 1)
        text = lists[0].read_text(encoding="utf-8")
        self.assertIn("- [ ] Finish the calendar flow", text)
        self.assertIn("File step 2 by Friday", text)
        self.assertIn("2 new document(s)", text)
        rep = health.report(check_tasks=False)
        self.assertEqual([i for i in rep["items"] if i["status"] == "fail"], [])
        names = {i["name"] for i in rep["items"]}
        self.assertIn("Documents", names)
        html = (self.ws / "Dashboard" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Finish the calendar flow", html)
        self.assertNotIn("<script", html)
        brief = todo.brief()
        self.assertTrue(brief["list"].endswith(".md"))
