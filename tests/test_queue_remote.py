"""Testes da fila remota (API do app) com um servidor HTTP falso local: python -m unittest discover -s tests -v"""
import json, os, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
TOKEN = "token-de-teste"


class FakeQueue(BaseHTTPRequestHandler):
    items = {}
    calls = []
    agents = {}

    def log_message(self, *a): pass

    def _send(self, code, payload=None):
        body = json.dumps(payload or {}).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def _handle(self, method):
        FakeQueue.calls.append((method, self.path, self.headers.get("Authorization")))
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            return self._send(401, {"error": "Não autorizado."})
        parts = self.path.strip("/").split("/")
        if self.path == "/api/queue" and method == "GET":
            return self._send(200, {"items": list(FakeQueue.items.values())})
        if self.path == "/api/queue" and method == "POST":
            b = self._body()
            it = dict(id="q_%d" % (len(FakeQueue.items) + 1), url=b["url"], slug="", note=b.get("note", ""), priority=b.get("priority", 0),
                      assignee=b.get("assignee"), claimedBy=None, stage="na_fila", status="aguardando", log=[],
                      createdAt="2026-12-15T00:00:00.000Z", updatedAt="2026-12-15T00:00:00.000Z", lastHeartbeat=None)
            FakeQueue.items[it["id"]] = it
            return self._send(201, {"item": it})
        if self.path == "/api/queue/claim" and method == "POST":
            agent = self._body()["agent"]
            for it in FakeQueue.items.values():
                if not it["claimedBy"] and it["status"] not in ("pronto", "falhou"):
                    it.update(claimedBy=agent, status="trabalhando")
                    FakeQueue.agents[agent] = it["id"]
                    return self._send(200, {"item": it})
            return self._send(200, {"item": None})
        if len(parts) == 3 and parts[:2] == ["api", "queue"] and method == "PATCH":
            it = FakeQueue.items.get(parts[2])
            if not it: return self._send(404, {"error": "Item não encontrado."})
            b = self._body()
            for k in ("stage", "status", "slug"):
                if k in b: it[k] = b[k]
            if it["status"] == "pronto" or it["stage"] == "entregue": it["claimedBy"] = None
            return self._send(200, {"item": it})
        if len(parts) == 4 and parts[3] == "heartbeat" and method == "POST":
            it = FakeQueue.items.get(parts[2])
            if not it or it["claimedBy"] != self._body()["agent"]: return self._send(404, {"error": "não está com este agente"})
            it["lastHeartbeat"] = "2026-12-15T00:01:00.000Z"
            return self._send(200, {"item": it})
        if self.path == "/api/agents" and method == "GET":
            return self._send(200, {"agents": [dict(id=a, name=a, online=a in FakeQueue.agents, lastHeartbeat=None, currentItem=None) for a in ("grok", "antigravity")]})
        return self._send(404, {"error": "rota"})

    def do_GET(self): self._handle("GET")
    def do_POST(self): self._handle("POST")
    def do_PATCH(self): self._handle("PATCH")


class RemoteQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeQueue)
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True); cls.thread.start()
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()

    def setUp(self):
        FakeQueue.items = {}; FakeQueue.calls = []; FakeQueue.agents = {}
        self.saved = {k: os.environ.get(k) for k in ("FACTORY_QUEUE_TOKEN", "FACTORY_QUEUE_URL", "FACTORY_QUEUE_AGENT", "TSF_WORKER", "TSF_QUEUE_DIR", "TSF_NO_DOTENV")}
        self.tmp = tempfile.mkdtemp()
        os.environ.update(FACTORY_QUEUE_TOKEN=TOKEN, FACTORY_QUEUE_URL=self.url, TSF_QUEUE_DIR=self.tmp, TSF_NO_DOTENV="1")
        os.environ.pop("FACTORY_QUEUE_AGENT", None); os.environ.pop("TSF_WORKER", None)
        from tsf import config as C; C.load(reload=True)

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

    def test_remote_when_token_set_local_otherwise(self):
        from tsf import queue as Q
        self.assertEqual(Q.backend_name(), "remote")
        os.environ.pop("FACTORY_QUEUE_TOKEN")
        self.assertEqual(Q.backend_name(), "local")
        it = Q.add("https://vt.tiktok.com/LOCAL/")
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "queue.json")))
        self.assertEqual(Q.claim()["id"], it["id"])
        self.assertEqual(FakeQueue.calls, [])

    def test_full_cycle_maps_to_local_shape(self):
        from tsf import queue as Q
        a = Q.add("https://vt.tiktok.com/AAA/", slug="aaa", priority=3, note="sofá")
        self.assertEqual((a["link"], a["status"], a["slug"], a["priority"]), ("https://vt.tiktok.com/AAA/", "pending", "aaa", 3))
        self.assertEqual([i["id"] for i in Q.list_items("pending")], [a["id"]])
        c = Q.claim(worker="grok-bot")
        self.assertEqual((c["id"], c["status"], c["claimedBy"]), (a["id"], "in_progress", "grok"))
        self.assertIsNone(Q.claim(worker="grok-bot"))
        h = Q.heartbeat(a["id"], worker="grok-bot")
        self.assertEqual(h["lastHeartbeat"], "2026-12-15T00:01:00.000Z")
        self.assertTrue(Q.agents()[0]["online"])
        d = Q.finish(a["id"], slug="aaa", note="entregue")
        self.assertEqual(d["status"], "done")
        self.assertEqual([i["id"] for i in Q.list_items("done")], [a["id"]])
        self.assertTrue(all(auth == "Bearer " + TOKEN for _, _, auth in FakeQueue.calls))

    def test_fail_and_agent_detection(self):
        from tsf import queue as Q
        from tsf import queue_remote as R
        a = Q.add("https://vt.tiktok.com/BBB/")
        Q.claim(worker="gemini-antigravity")
        self.assertEqual(FakeQueue.items[a["id"]]["claimedBy"], "antigravity")
        self.assertEqual(Q.finish(a["id"], failed=True, note="erro")["status"], "failed")
        self.assertEqual(R.agent_id("grok-bot"), "grok")
        os.environ["FACTORY_QUEUE_AGENT"] = "antigravity"
        self.assertEqual(R.agent_id("grok-bot"), "antigravity")

    def test_errors_do_not_leak_token(self):
        from tsf import queue as Q
        from tsf import queue_remote as R
        os.environ["FACTORY_QUEUE_TOKEN"] = "token-errado-secreto"
        with self.assertRaises(R.RemoteQueueError) as cm:
            Q.list_items()
        self.assertIn("401", str(cm.exception)); self.assertNotIn("token-errado-secreto", str(cm.exception))
        os.environ["FACTORY_QUEUE_TOKEN"] = TOKEN
        with self.assertRaises(KeyError):
            Q.finish("q_nao_existe")
        with self.assertRaises(R.RemoteQueueError):
            Q.release("q_1")
        with self.assertRaises(R.RemoteQueueError):
            Q.claim(item_id="q_1")

    def test_cli_remote(self):
        env = dict(os.environ, FACTORY_QUEUE_TOKEN=TOKEN, FACTORY_QUEUE_URL=self.url, TSF_NO_DOTENV="1")
        env.pop("FACTORY_QUEUE_AGENT", None)
        def run(*args, e=env):
            return subprocess.run([sys.executable, os.path.join(REPO, "factory.py"), "queue", *args], capture_output=True, text=True, env=e, encoding="utf-8")
        self.assertEqual(run("backend").stdout.strip(), "remote")
        p = run("add", "https://vt.tiktok.com/CCC/", "--note", "cli")
        self.assertEqual(p.returncode, 0, p.stderr)
        iid = json.loads(p.stdout)["id"]
        self.assertIn(iid, run("list").stdout)
        c = json.loads(run("claim", "--worker", "grok-bot").stdout)
        self.assertEqual(c["id"], iid)
        self.assertEqual(run("heartbeat", iid).returncode, 0)
        self.assertIn("grok", run("agents").stdout)
        self.assertEqual(json.loads(run("done", iid).stdout)["status"], "done")
        bad = run("list", e=dict(env, FACTORY_QUEUE_TOKEN="errado"))
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn("errado", bad.stdout + bad.stderr)
        local = run("backend", e={k: v for k, v in env.items() if k != "FACTORY_QUEUE_TOKEN"})
        self.assertEqual(local.stdout.strip(), "local")


if __name__ == "__main__":
    unittest.main()
