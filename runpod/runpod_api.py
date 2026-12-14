"""Cliente minimo (so biblioteca padrao) da REST API v2 do Runpod. Contrato conferido com docs/openapi-v2.json
(baixado de https://api.runpod.io/v2/openapi.json). Base: https://api.runpod.io/v2 , auth: Authorization: Bearer <RUNPOD_API_KEY>.

Endpoints usados:
  GET    /v2/billing/balance                 saldo (balanceAmount, billingMode)
  GET    /v2/catalog/gpus                    precos por GPU (price.community / price.secure) [+ include=AVAILABILITY&product=POD&cloud=COMMUNITY]
  POST   /v2/pods                            cria o pod (201 = criado; 202 = enfileirado; 400 sem capacidade; 402 sem saldo; 403; 409 limite; 422 body invalido)
  GET    /v2/pods/{id}                       status (PROVISIONING|STARTING|RUNNING|EXITED|ERROR|TERMINATED), cost (US$/h), ssh.direct
  GET    /v2/pods                            lista (usada na limpeza por nome)
  PATCH  /v2/pods/{id}                       ex.: {"stopAt": ...}
  POST   /v2/pods/{id}/action                {"action": "stop"|"terminate"|...}
  DELETE /v2/pods/{id}                       termina e apaga (204)
"""
import json, time, urllib.error, urllib.parse, urllib.request

BASE_URL = 'https://api.runpod.io/v2'


class ApiError(Exception):
    def __init__(self, status, detail, body=None, code=None):
        super().__init__('HTTP %s: %s' % (status, detail))
        self.status, self.detail, self.body, self.code = status, detail, body, code


class RunpodClient:
    def __init__(self, api_key, base_url=BASE_URL, logger=None, max_retries=4, sleep=time.sleep, timeout=60):
        self.api_key, self.base_url, self.log, self.max_retries, self.sleep, self.timeout = api_key, base_url.rstrip('/'), logger or (lambda *a: None), max_retries, sleep, timeout

    # -- baixo nivel ---------------------------------------------------------------------------------
    def request(self, method, path, body=None, params=None, headers=None):
        url = self.base_url + path
        if params: url += '?' + urllib.parse.urlencode(params)
        data = json.dumps(body).encode() if body is not None else None
        h = {'Authorization': 'Bearer ' + self.api_key, 'Accept': 'application/json', 'User-Agent': 'tiktok-shop-pipeline-runpod/1.0'}
        if data is not None: h['Content-Type'] = 'application/json'
        h.update(headers or {})
        attempt = 0
        while True:
            attempt += 1
            req = urllib.request.Request(url, data=data, method=method, headers=h)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    raw = r.read().decode('utf-8', 'replace')
                    return r.status, (json.loads(raw) if raw.strip() else None), dict(r.headers)
            except urllib.error.HTTPError as e:
                raw = e.read().decode('utf-8', 'replace'); retry_after = e.headers.get('Retry-After')
                try: j = json.loads(raw)
                except Exception: j = None
                if (e.code == 429 or e.code >= 500) and attempt <= self.max_retries:
                    wait = float(retry_after) if retry_after and retry_after.replace('.', '').isdigit() else min(2 ** attempt, 30)
                    self.log('HTTP %d em %s %s; tentando de novo em %.0fs (%d/%d)' % (e.code, method, path, wait, attempt, self.max_retries))
                    self.sleep(wait); continue
                detail = (j or {}).get('detail') or (j or {}).get('title') or raw[:300]
                raise ApiError(e.code, detail, j, (j or {}).get('code'))
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt <= self.max_retries:
                    self.log('erro de rede em %s %s: %s; tentando de novo (%d/%d)' % (method, path, e, attempt, self.max_retries))
                    self.sleep(min(2 ** attempt, 30)); continue
                raise ApiError(0, 'erro de rede: %s' % e)

    # -- operacoes -----------------------------------------------------------------------------------
    def balance(self):
        return self.request('GET', '/billing/balance')[1]

    def list_gpus(self, cloud='COMMUNITY', availability=True):
        params = {}
        if availability: params = {'include': 'AVAILABILITY', 'product': 'POD', 'cloud': cloud}
        return (self.request('GET', '/catalog/gpus', params=params)[1] or {}).get('gpus', [])

    def create_pod(self, body, idempotency_key=None):
        """Retorna (status, json). 201 = pod criado; 202 = enfileirado (nao usamos queue, mas tratamos)."""
        h = {'Idempotency-Key': idempotency_key} if idempotency_key else None
        s, j, _ = self.request('POST', '/pods', body=body, headers=h)
        return s, j

    def get_pod(self, pod_id):
        return self.request('GET', '/pods/' + urllib.parse.quote(pod_id))[1]

    def list_pods(self):
        pods, cursor = [], None
        while True:
            j = self.request('GET', '/pods', params={'cursor': cursor, 'limit': 100} if cursor else {'limit': 100})[1] or {}
            pods += j.get('pods', [])
            pg = j.get('pagination') or {}
            if pg.get('hasNextPage') and pg.get('nextCursor'): cursor = pg['nextCursor']
            else: return pods

    def patch_pod(self, pod_id, body):
        return self.request('PATCH', '/pods/' + urllib.parse.quote(pod_id), body=body)[1]

    def terminate_pod(self, pod_id):
        """DELETE /pods/{id}. 404 (ja nao existe) conta como sucesso."""
        try:
            self.request('DELETE', '/pods/' + urllib.parse.quote(pod_id))
            return True
        except ApiError as e:
            if e.status == 404: return True
            raise
