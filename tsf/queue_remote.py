"""Fila remota: API HTTP do app (Upstash Redis). Veja docs/QUEUE_API.md no repositório do app.

Ativa quando FACTORY_QUEUE_TOKEN está definido. FACTORY_QUEUE_URL (padrão https://tiktok-shop-app-eta.vercel.app).
Os itens remotos são convertidos para o formato da fila local (link, status pending/in_progress/done/failed),
para o CLI e o 'factory run --next' funcionarem igual. O token nunca é impresso nem registrado."""
import json, os, urllib.error, urllib.request

DEFAULT_URL = "https://tiktok-shop-app-eta.vercel.app"


class RemoteQueueError(RuntimeError):
    pass


def remote_enabled():
    return bool((os.environ.get("FACTORY_QUEUE_TOKEN") or "").strip())


def base_url():
    return (os.environ.get("FACTORY_QUEUE_URL") or DEFAULT_URL).strip().rstrip("/")


def agent_id(worker=None):
    """A API só aceita 'grok' ou 'antigravity'. FACTORY_QUEUE_AGENT manda; senão deduz do worker/TSF_WORKER."""
    forced = (os.environ.get("FACTORY_QUEUE_AGENT") or "").strip().lower()
    if forced:
        if forced not in ("grok", "antigravity"):
            raise RemoteQueueError("FACTORY_QUEUE_AGENT deve ser 'grok' ou 'antigravity'")
        return forced
    w = (worker or os.environ.get("TSF_WORKER") or "").lower()
    if any(k in w for k in ("antigravity", "gemini")): return "antigravity"
    return "grok"


def request(method, path, body=None, timeout=30):
    token = (os.environ.get("FACTORY_QUEUE_TOKEN") or "").strip()
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base_url() + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/json")
    if data is not None: req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
            return r.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try: payload = json.loads(raw)
        except Exception: payload = {"error": raw[:300]}
        if e.code == 404: return 404, payload
        msg = payload.get("error") if isinstance(payload, dict) else None
        raise RemoteQueueError("fila remota: %s %s -> HTTP %s%s" % (method, path, e.code, (": " + str(msg)) if msg else ""))
    except urllib.error.URLError as e:
        raise RemoteQueueError("fila remota inacessível (%s): %s" % (base_url(), e.reason))


def to_local(it):
    if it is None: return None
    finished = it.get("stage") == "entregue" or it.get("status") == "pronto"
    if finished: status = "done"
    elif it.get("status") == "falhou": status = "failed"
    elif it.get("claimedBy"): status = "in_progress"
    else: status = "pending"
    out = dict(it)
    out.update(link=it.get("url"), status=status, remoteStatus=it.get("status"), stage=it.get("stage"),
               history=it.get("log") or [], backend="remote")
    return out


def add(link, slug=None, priority=0, note="", kind="link"):
    body = {"url": link, "priority": int(priority)}
    if note: body["note"] = note
    _, res = request("POST", "/api/queue", body)
    it = res["item"]
    if slug:
        _, res = request("PATCH", "/api/queue/" + it["id"], {"slug": slug})
        it = res["item"]
    return to_local(it)


def list_items(status=None):
    _, res = request("GET", "/api/queue")
    items = [to_local(i) for i in res.get("items", [])]
    return [i for i in items if not status or i["status"] == status]


def claim(worker=None, item_id=None):
    agent = agent_id(worker)
    if item_id:
        raise RemoteQueueError("a fila remota não permite assumir um item específico (--id); use 'factory queue claim' sem --id")
    _, res = request("POST", "/api/queue/claim", {"agent": agent})
    return to_local(res.get("item"))


def finish(item_id, failed=False, note="", slug=None, worker=None):
    body = {"agent": agent_id(worker)}
    if failed: body["status"] = "falhou"
    else: body["stage"] = "entregue"; body["status"] = "pronto"
    if slug: body["slug"] = slug
    if note: body["log"] = note[:500]
    code, res = request("PATCH", "/api/queue/" + item_id, body)
    if code == 404: raise KeyError("item não encontrado: " + item_id)
    return to_local(res["item"])


def heartbeat(item_id, worker=None):
    code, res = request("POST", "/api/queue/%s/heartbeat" % item_id, {"agent": agent_id(worker)})
    if code == 404: raise KeyError("item não encontrado ou não está com este agente: " + item_id)
    return to_local(res["item"])


def agents():
    _, res = request("GET", "/api/agents")
    return res.get("agents", [])


def release(item_id, worker=None):
    raise RemoteQueueError("a fila remota não tem 'release'; uma reserva sem batida há mais de 30 min volta a ficar disponível")


def set_slug(item_id, slug):
    code, res = request("PATCH", "/api/queue/" + item_id, {"slug": slug})
    if code == 404: return None
    return to_local(res["item"])
