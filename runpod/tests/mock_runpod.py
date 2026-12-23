"""Servidor falso da REST API v2 do Runpod para testes (NAO fala com o Runpod real).
- Valida o corpo do POST /v2/pods contra docs/openapi-v2.json (jsonschema, se instalado; senao verificacao minima).
- 'Executa' o pod: roda o comando do container (cmd) localmente num subprocesso, com o env do corpo; o status vira TERMINATED
  quando o processo sai (restarts NEVER + terminateOnExit) ou quando recebe DELETE.
"""
import json, os, signal, subprocess, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(os.path.dirname(HERE), 'docs', 'openapi-v2.json'), encoding='utf-8') as _f:
    SPEC = json.load(_f)
try:
    import jsonschema
    VALIDATOR = jsonschema.Draft202012Validator({'components': SPEC['components'], '$ref': '#/components/schemas/CreatePodRequest'})
except Exception:
    VALIDATOR = None


def minimal_validate(body):
    errs = []
    props = {}
    def flat(sc):
        if '$ref' in sc: sc = SPEC['components']['schemas'][sc['$ref'].split('/')[-1]]
        for a in sc.get('allOf', []): flat(a)
        props.update(sc.get('properties', {}))
    flat(SPEC['components']['schemas']['CreatePodRequest'])
    for k in body:
        if k not in props: errs.append('campo desconhecido: ' + k)
    if not body.get('name'): errs.append('name obrigatorio')
    if ('gpu' in body) == ('cpu' in body): errs.append('exatamente um de gpu/cpu')
    if body.get('cloud') not in (None, 'SECURE', 'COMMUNITY'): errs.append('cloud invalido')
    if 'stopAt' in body and not str(body['stopAt']).endswith('Z') and '+' not in body['stopAt']: errs.append('stopAt sem fuso')
    r = body.get('restarts')
    if r and r.get('policy') == 'NEVER' and 'max' in r: errs.append('max nao permitido com NEVER')
    return errs


class State:
    def __init__(self, key='test-key', balance=10.0):
        self.key, self.balance = key, balance
        self.pods = {}; self.requests = []; self.idem = {}; self.lock = threading.Lock()
        self.fail_gpus = set()          # GPUs que respondem 400 (sem capacidade)
        self.fail_create_500_once = False
        self.env_extra = {}             # env extra para o 'container' (ex.: BLENDER_BIN, SKIP_SSHD)
        self.rate = {'NVIDIA GeForce RTX 4090': 0.34, 'NVIDIA GeForce RTX 3090': 0.22,
                    'NVIDIA GeForce RTX 3070': 0.13, 'NVIDIA RTX A5000': 0.16, 'NVIDIA RTX A4000': 0.17}
        self.avail = {'NVIDIA GeForce RTX 4090': 'HIGH', 'NVIDIA GeForce RTX 3090': 'MEDIUM',
                     'NVIDIA GeForce RTX 3070': 'HIGH', 'NVIDIA RTX A5000': 'HIGH', 'NVIDIA RTX A4000': 'MEDIUM'}
        self.ready_after_gets = 1
        self.ssh_port = 2222

    def log(self, method, path, body): self.requests.append((method, path, body))


def pod_json(st, p):
    d = {'id': p['id'], 'name': p['body']['name'], 'status': p['status'], 'cost': p['rate'], 'image': p['body']['image'],
         'env': p['body'].get('env', {}), 'ports': p['body'].get('ports', []), 'cloud': p['body'].get('cloud', 'SECURE'),
         'gpu': {'id': p['body']['gpu']['id'], 'count': 1, 'vcpuCount': 16, 'memory': 62}, 'actions': [], 'ssh': {'proxy': None, 'direct': None},
         'restarts': p['body'].get('restarts'), 'stopAt': p['body'].get('stopAt')}
    if p['status'] == 'RUNNING': d['ssh']['direct'] = {'host': '127.0.0.1', 'port': st.ssh_port, 'username': 'root', 'command': 'ssh root@127.0.0.1 -p %d' % st.ssh_port}
    return d


def refresh(st, p):
    proc = p.get('proc')
    if proc is not None and proc.poll() is not None and p['status'] != 'TERMINATED':
        p['status'] = 'TERMINATED'; p['ended'] = time.time(); p['how'] = 'self-exit rc=%s' % proc.returncode
    elif p['status'] == 'PROVISIONING':
        p['gets'] = p.get('gets', 0) + 1
        if p['gets'] > st.ready_after_gets: p['status'] = 'RUNNING'


def make_handler(st):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, obj=None, headers=None):
            raw = json.dumps(obj).encode() if obj is not None else b''
            self.send_response(code); self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(raw)))
            for k, v in (headers or {}).items(): self.send_header(k, v)
            self.end_headers(); self.wfile.write(raw)
        def _problem(self, code, detail, **kw): self._send(code, dict(title=detail[:40], status=code, detail=detail, **kw))
        def _body(self):
            n = int(self.headers.get('Content-Length') or 0)
            return json.loads(self.rfile.read(n)) if n else None
        def _route(self, method):
            path = self.path.split('?')[0]
            if path.startswith('/v2'): path = path[3:]
            if self.headers.get('Authorization') != 'Bearer ' + st.key: return self._problem(401, 'chave invalida')
            body = self._body() if method in ('POST', 'PATCH', 'PUT') else None
            with st.lock:
                st.log(method, path, body)
                if method == 'GET' and path == '/billing/balance': return self._send(200, {'balanceAmount': st.balance, 'billingMode': 'PREPAID'})
                if method == 'GET' and path == '/catalog/gpus':
                    return self._send(200, {'gpus': [{'id': g, 'name': g, 'memory': 24, 'price': {'community': r, 'secure': r * 1.7}, 'availability': st.avail.get(g, 'LOW')} for g, r in st.rate.items()]})
                if method == 'POST' and path == '/pods':
                    errs = [e.message for e in VALIDATOR.iter_errors(body)] if VALIDATOR else minimal_validate(body)
                    if errs: return self._problem(422, 'corpo invalido', errors=errs[:5])
                    key = self.headers.get('Idempotency-Key')
                    if key and key in st.idem: return self._send(201, pod_json(st, st.pods[st.idem[key]]))
                    gpu = body['gpu']['id']
                    if gpu in st.fail_gpus: return self._problem(400, 'sem capacidade para esta GPU')
                    if st.balance < st.rate.get(gpu, 1): return self._problem(402, 'saldo insuficiente')
                    pid = 'pod' + uuid.uuid4().hex[:10]
                    env = dict(os.environ); env.update(body.get('env', {})); env.update(st.env_extra)
                    cmd = body['entrypoint'] + body['cmd']
                    p = dict(id=pid, body=body, status='PROVISIONING', rate=st.rate.get(gpu, 0.5), created=time.time())
                    p['proc'] = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                    st.pods[pid] = p
                    if key: st.idem[key] = pid
                    if st.fail_create_500_once:
                        st.fail_create_500_once = False; return self._problem(500, 'erro transitorio')
                    return self._send(201, pod_json(st, p))
                if method == 'GET' and path == '/pods':
                    for p in st.pods.values(): refresh(st, p)
                    return self._send(200, {'pods': [pod_json(st, p) for p in st.pods.values() if p['status'] != 'TERMINATED'], 'pagination': {'hasNextPage': False}})
                if path.startswith('/pods/'):
                    pid = path.split('/')[2]; p = st.pods.get(pid)
                    if not p or (p['status'] == 'TERMINATED' and method == 'DELETE' and p.get('gone')): return self._problem(404, 'pod nao encontrado')
                    if method == 'GET':
                        refresh(st, p); return self._send(200, pod_json(st, p))
                    if method == 'DELETE':
                        if p['proc'].poll() is None:
                            try: os.killpg(p['proc'].pid, signal.SIGKILL)
                            except ProcessLookupError: pass
                        if p['status'] != 'TERMINATED': p['status'] = 'TERMINATED'; p['ended'] = time.time(); p['how'] = 'DELETE'
                        return self._send(204)
                return self._problem(404, 'rota desconhecida ' + path)
        def do_GET(self): self._route('GET')
        def do_POST(self): self._route('POST')
        def do_DELETE(self): self._route('DELETE')
        def do_PATCH(self): self._route('PATCH')
    return H


def start(state=None):
    st = state or State()
    srv = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(st))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    st.url = 'http://127.0.0.1:%d/v2' % srv.server_address[1]
    st.server = srv
    return st


def stop(st):
    for p in st.pods.values():
        if p['proc'].poll() is None:
            try: os.killpg(p['proc'].pid, signal.SIGKILL)
            except ProcessLookupError: pass
    st.server.shutdown()
