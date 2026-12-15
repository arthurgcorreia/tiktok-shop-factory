"""Fila compartilhada de links/produtos com trava atômica (dois orquestradores: Grok Bot e Gemini Antigravity).

Arquivo: <queue_dir>/queue.json   Trava: <queue_dir>/.lock (criada com O_EXCL; removida no fim; trava velha expira).
Status: pending -> in_progress -> done | failed   (release devolve para pending).
Backend remoto: se FACTORY_QUEUE_TOKEN existir, todas as funções vão para tsf/queue_remote.py (API HTTP do app).
Com queue.git_sync = true, claim/done/add fazem 'git pull --rebase' antes e 'commit + push' depois (máquinas diferentes);
se o push for rejeitado (outro orquestrador mexeu antes), refaz tudo (até 5 vezes)."""
import contextlib, getpass, json, os, socket, subprocess, time, uuid

from tsf import config as C
from tsf.util import log, now_iso, read_json, write_json

STATUSES = ("pending", "in_progress", "done", "failed")


def worker_name():
    w = C.get("queue.worker_name") or os.environ.get("TSF_WORKER")
    if w: return str(w)
    try: u = getpass.getuser()
    except Exception: u = "user"
    return "%s@%s" % (u, socket.gethostname())


def qdir():
    d = C.queue_dir(); os.makedirs(d, exist_ok=True); return d


def qfile(): return os.path.join(qdir(), "queue.json")


@contextlib.contextmanager
def locked(timeout=60):
    lock = os.path.join(qdir(), ".lock")
    stale = float(C.get("queue.lock_stale_minutes") or 15) * 60
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps(dict(worker=worker_name(), pid=os.getpid(), at=now_iso())).encode()); os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > stale:
                    log("trava velha removida: " + lock, kind="warn"); os.remove(lock); continue
            except FileNotFoundError:
                continue
            if time.time() - t0 > timeout: raise TimeoutError("fila travada por outro processo: " + lock)
            time.sleep(0.2)
    try:
        yield
    finally:
        try: os.remove(lock)
        except FileNotFoundError: pass


def _load():
    q = read_json(qfile(), None)
    return q if q else {"version": 1, "items": []}


def _git(*args, check=True):
    return subprocess.run(["git", *args], cwd=C.REPO, capture_output=True, text=True, check=check)


def _transact(fn, message):
    """Executa fn(queue) sob a trava; com git_sync, faz pull/commit/push com novas tentativas."""
    sync = bool(C.get("queue.git_sync"))
    for attempt in range(5):
        if sync: _git("pull", "--rebase", "--autostash", check=False)
        with locked():
            q = _load(); res = fn(q); write_json(qfile(), q)
        if not sync: return res
        rel = os.path.relpath(qfile(), C.REPO)
        _git("add", "-f", rel, check=False)
        if _git("diff", "--cached", "--quiet", check=False).returncode == 0: return res
        _git("commit", "-m", "fila: " + message, check=False)
        if _git("push", check=False).returncode == 0: return res
        log("push da fila rejeitado (outro orquestrador mexeu); tentando de novo", kind="warn")
        _git("reset", "--hard", "HEAD~1", check=False)
    raise RuntimeError("não consegui sincronizar a fila pelo git depois de 5 tentativas")


def add(link, slug=None, priority=0, note="", kind="link"):
    R = _remote()
    if R: return R.add(link, slug, priority, note, kind)
    def fn(q):
        for it in q["items"]:
            if it["link"] == link and it["status"] in ("pending", "in_progress"):
                log("já está na fila: %s (%s)" % (it["id"], it["status"]), kind="warn"); return it
        it = dict(id=uuid.uuid4().hex[:8], link=link, kind=kind, slug=slug, priority=int(priority), note=note, status="pending",
                  createdAt=now_iso(), createdBy=worker_name(), claimedBy=None, claimedAt=None, updatedAt=now_iso(), history=[])
        q["items"].append(it); return it
    return _transact(fn, "add " + link)


def list_items(status=None):
    R = _remote()
    if R: return R.list_items(status)
    q = _load()
    items = q["items"] if not status else [i for i in q["items"] if i["status"] == status]
    return sorted(items, key=lambda i: (STATUSES.index(i["status"]), -i.get("priority", 0), i["createdAt"]))


def claim(worker=None, item_id=None):
    R = _remote()
    if R: return R.claim(worker, item_id)
    worker = worker or worker_name()
    def fn(q):
        cands = [i for i in q["items"] if i["status"] == "pending" and (item_id is None or i["id"] == item_id)]
        if not cands: return None
        cands.sort(key=lambda i: (-i.get("priority", 0), i["createdAt"]))
        it = cands[0]
        it.update(status="in_progress", claimedBy=worker, claimedAt=now_iso(), updatedAt=now_iso())
        it["history"].append(dict(at=now_iso(), by=worker, action="claim"))
        return dict(it)
    return _transact(fn, "claim por " + worker)


def finish(item_id, failed=False, note="", slug=None, worker=None):
    R = _remote()
    if R: return R.finish(item_id, failed, note, slug, worker)
    worker = worker or worker_name()
    def fn(q):
        for it in q["items"]:
            if it["id"] == item_id:
                if it["status"] != "in_progress":
                    log("aviso: item %s estava em '%s'" % (item_id, it["status"]), kind="warn")
                if it.get("claimedBy") and it["claimedBy"] != worker:
                    log("aviso: item foi pego por %s, finalizando como %s" % (it["claimedBy"], worker), kind="warn")
                it.update(status="failed" if failed else "done", updatedAt=now_iso())
                if slug: it["slug"] = slug
                if note: it["note"] = note
                it["history"].append(dict(at=now_iso(), by=worker, action="failed" if failed else "done", note=note))
                return dict(it)
        raise KeyError("item não encontrado: " + item_id)
    return _transact(fn, ("failed " if failed else "done ") + item_id)


def release(item_id, worker=None):
    R = _remote()
    if R: return R.release(item_id, worker)
    worker = worker or worker_name()
    def fn(q):
        for it in q["items"]:
            if it["id"] == item_id:
                it.update(status="pending", claimedBy=None, claimedAt=None, updatedAt=now_iso())
                it["history"].append(dict(at=now_iso(), by=worker, action="release")); return dict(it)
        raise KeyError("item não encontrado: " + item_id)
    return _transact(fn, "release " + item_id)


def set_slug(item_id, slug):
    R = _remote()
    if R: return R.set_slug(item_id, slug)
    def fn(q):
        for it in q["items"]:
            if it["id"] == item_id: it["slug"] = slug; it["updatedAt"] = now_iso(); return dict(it)
    return _transact(fn, "slug " + item_id)


# ---- despacho: fila remota (API do app) quando FACTORY_QUEUE_TOKEN existe; senão arquivo local ----
def _remote():
    from tsf import config as _C
    _C.load()  # carrega .env (não sobrescreve variáveis já definidas)
    from tsf import queue_remote as R
    return R if R.remote_enabled() else None


def backend_name():
    return "remote" if _remote() else "local"


def heartbeat(item_id, worker=None):
    """Batida na fila remota (mantém a reserva e marca o agente online). Na fila local não há reserva por tempo: não faz nada."""
    R = _remote()
    if R: return R.heartbeat(item_id, worker)
    return None


def agents():
    R = _remote()
    if R: return R.agents()
    return []
