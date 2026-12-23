#!/usr/bin/env python3
"""Renderiza um video 3D (Blender/Cycles) numa GPU alugada do Runpod e devolve os frames para a pasta normal do projeto.

  export RUNPOD_API_KEY=...            # so na hora de rodar de verdade
  python3 render_on_runpod.py work/<slug>            # render completo 1080x1920
  python3 render_on_runpod.py work/<slug> --dry-run  # mostra o plano e as chamadas de API, sem gastar nada

Fluxo: empacota -> checa saldo/precos -> cria pod numa GPU economica (RTX 3070 e outras OptiX baratas; comunitaria primeiro) -> espera ficar pronto -> envia o
pacote por SSH -> o pod baixa o Blender 4.5.17, liga OptiX e renderiza (retomavel) -> baixa os frames conforme ficam prontos ->
SEMPRE termina o pod (erro, Ctrl-C, estouro de custo) -> registra o custo.
Redes de seguranca contra pod esquecido: (1) este script termina o pod no finally/sinais; (2) o pod sai sozinho depois do render
(restarts NEVER + terminateOnExit); (3) stopAt + prazo no proprio pod; (4) teto de horas e de dolares.
"""
import argparse, hashlib, json, os, random, shlex, shutil, signal, struct, subprocess, sys, tempfile, time, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pack_project
from runpod_api import RunpodClient, ApiError, BASE_URL
from transport import SshTransport, LocalTransport, TransportError

# 23/12/2026 (pedido do Arthur, 05:25 BRT): padrao permanente = GPUs ECONOMICAS que ja sao bem mais rapidas que o local-cpu
# (RTX 3070 ~US$ 0,13/h, RTX A5000 ~US$ 0,16/h, RTX A4000 ~US$ 0,17/h community / US$ 0,25/h secure, 3080 / 3080 Ti / A4500 / 4070 Ti / 4000 Ada).
# A ordem das candidatas: Community Cloud primeiro (mais barata por hora), do menor preco real para o maior (empate: ordem desta fila);
# so depois a Secure Cloud, tambem do menor preco para o maior.
DEFAULT_GPUS = ['NVIDIA GeForce RTX 3070', 'NVIDIA RTX A5000', 'NVIDIA RTX A4000', 'NVIDIA GeForce RTX 3080', 'NVIDIA GeForce RTX 3080 Ti', 'NVIDIA RTX A4500', 'NVIDIA GeForce RTX 4070 Ti', 'NVIDIA RTX 4000 Ada Generation']
# Fallback economico/intermediario quando nenhuma GPU da fila economica tem vaga: so 3090 / 3090 Ti.
# GPUs caras (RTX 4090, 4080, 5080, 5090, A6000, A40, L40/L40S, 5000/6000 Ada...) NAO entram no fallback automatico, para nunca estourar o saldo.
# Para usar uma delas e preciso pedir explicitamente com --gpus.
FALLBACK_GPUS = ['NVIDIA GeForce RTX 3090', 'NVIDIA GeForce RTX 3090 Ti']
# (EXCLUDE_GPU_WORDS saiu em 23/12/2026: o catalogo nao adiciona mais GPUs fora da fila economica)
DEFAULT_IMAGE = 'runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04'
EXIT_OK, EXIT_ERR, EXIT_ARGS, EXIT_COST, EXIT_INCOMPLETE, EXIT_INT = 0, 1, 2, 3, 4, 130


class NoCapacity(Exception):
    pass


class Abort(Exception):
    def __init__(self, msg, code=EXIT_ERR): super().__init__(msg); self.code = code


class Log:
    def __init__(self, path=None): self.f = open(path, 'a') if path else None
    def __call__(self, *a):
        line = '[%s] %s' % (time.strftime('%H:%M:%S'), ' '.join(str(x) for x in a))
        print(line, flush=True)
        if self.f: self.f.write(line + '\n'); self.f.flush()


# ---------------------------------------------------------------------------------------- utilidades de frames
def png_dims(path):
    try:
        with open(path, 'rb') as f:
            h = f.read(24)
        if h[:8] != b'\x89PNG\r\n\x1a\n': return None
        return struct.unpack('>II', h[16:24])
    except OSError:
        return None


def png_complete(path):
    try:
        with open(path, 'rb') as f:
            f.seek(-12, 2); return f.read(12)[4:8] == b'IEND'
    except OSError:
        return False


def parse_res(s):
    try:
        w, h = s.lower().split('x'); return int(w), int(h)
    except Exception:
        raise Abort('--res invalido (use LARGURAxALTURA, ex.: 1080x1920): ' + s, EXIT_ARGS)


def parse_shots(spec):
    """'s03,s05:10-20,s07:4' -> {'s03': None, 's05': (10,20), 's07': (4,4)}"""
    out = {}
    for part in (spec or '').split(','):
        part = part.strip()
        if not part: continue
        sid, _, rng = part.partition(':')
        if not rng: out[sid] = None
        else:
            a, _, b = rng.partition('-'); out[sid] = (int(a), int(b or a))
    return out


def fname(job, n): return '%s%0*d.png' % (job['frame_prefix'], job['frame_digits'], n)


def build_plan(job, out_dir, shots_filter, res, existing, chunk=30):
    """Decide quais frames renderizar. existing: skip | lowres (padrao: refaz os que tem outra resolucao) | overwrite."""
    rows, todo, replace = [], [], set()
    for s in job['shots']:
        if shots_filter and s['id'] not in shots_filter: continue
        a, b = (shots_filter or {}).get(s['id']) or (1, s['frames'])
        b = min(b, s['frames'])
        t = []
        stat = dict(missing=0, same=0, other=0)
        for n in range(a, b + 1):
            p = os.path.join(out_dir, s['id'], fname(job, n))
            if not os.path.isfile(p) or os.path.getsize(p) == 0:
                stat['missing'] += 1; t.append(n); continue
            d = png_dims(p)
            if d == res and png_complete(p):
                stat['same'] += 1
                if existing == 'overwrite': t.append(n); replace.add((s['id'], n))
            else:
                stat['other'] += 1
                if existing in ('lowres', 'overwrite'): t.append(n); replace.add((s['id'], n))
        rows.append(dict(id=s['id'], frames=b - a + 1, todo=len(t), **stat))
        todo += [(s['id'], n) for n in t]
    chunks = []
    for sid in dict.fromkeys(x[0] for x in todo):
        nums = [n for sh, n in todo if sh == sid]; start = prev = nums[0]
        for n in nums[1:] + [None]:
            if n is not None and n == prev + 1 and n - start < chunk: prev = n; continue
            chunks.append([sid, start, prev]); start = prev = n
    return dict(rows=rows, todo=todo, replace=replace, chunks=chunks)


# ---------------------------------------------------------------------------------------- comando do container
def container_script():
    """Comando do container (bash -c). Mantem SSH, espera o job (arquivo 'go') e roda o bootstrap. Quando termina, o container
    sai -> com restarts NEVER + terminateOnExit o Runpod termina o pod sozinho."""
    return r'''export JOB_DIR="${JOB_DIR:-/root/job}"; mkdir -p "$JOB_DIR/logs"
exec > >(tee -a "$JOB_DIR/container.log") 2>&1
echo "container iniciado $(date)"
( sleep "${JOB_MAX_SECONDS:-14400}"; echo "WATCHDOG: prazo estourado, encerrando container"; kill -9 $$ ) &
if [ "${SKIP_SSHD:-0}" != 1 ]; then
  if [ -x /start.sh ]; then nohup /start.sh > /root/start.log 2>&1 & fi
  sleep 6
  if ! pgrep -x sshd > /dev/null; then
    mkdir -p /run/sshd /root/.ssh; chmod 700 /root/.ssh
    [ -n "${PUBLIC_KEY:-}" ] && echo "$PUBLIC_KEY" >> /root/.ssh/authorized_keys; chmod 600 /root/.ssh/authorized_keys
    command -v sshd > /dev/null || { apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq openssh-server; }
    /usr/sbin/sshd
  fi
fi
T=0; while [ ! -f "$JOB_DIR/go" ]; do sleep 2; T=$((T+2)); if [ "$T" -gt "${WAIT_GO_SECONDS:-1800}" ]; then echo "nenhum job recebido, saindo"; exit 3; fi; done
bash "$JOB_DIR/pack/pod/pod_bootstrap.sh"; RC=$?
echo "bootstrap terminou rc=$RC"; exit $RC'''


def iso_utc(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))


def create_body(name, gpu, cloud, image, disk, pubkey, cap_seconds, job_dir, min_vcpu, min_ram, extra_env=None):
    env = {'PUBLIC_KEY': pubkey, 'SSH_PUBLIC_KEY': pubkey, 'NVIDIA_DRIVER_CAPABILITIES': 'all', 'JOB_DIR': job_dir,
           'JOB_MAX_SECONDS': str(int(cap_seconds) + 600), 'WAIT_GO_SECONDS': '1800', 'DEBIAN_FRONTEND': 'noninteractive'}
    env.update(extra_env or {})
    g = {'id': gpu, 'count': 1}
    if min_vcpu: g['minVcpuCountPerGpu'] = min_vcpu
    if min_ram: g['minRamPerGpu'] = min_ram
    return {'name': name, 'cloud': cloud, 'gpu': g, 'image': image, 'disk': disk, 'ports': ['22/tcp'], 'startSsh': True, 'env': env,
            'entrypoint': ['bash', '-c'], 'cmd': [container_script()],
            'stopAt': iso_utc(time.time() + cap_seconds + 900),
            'restarts': {'policy': 'NEVER', 'terminateOnExit': True}}


# ---------------------------------------------------------------------------------------- orquestrador
class Orchestrator:
    def __init__(self, a, log, client, make_transport, sleep=time.sleep):
        self.a, self.log, self.client, self.make_transport, self.sleep = a, log, client, make_transport, sleep
        self.pod_id = None; self.pod_name = None; self.rate = None; self.t_create = None; self.t_end = None
        self.transport = None; self.fetched = set(); self.cleaned = False; self.installed = 0; self.bad = 0
        self.summary = dict(candidates=[], events=[])
        self.job_dir = a.remote_job_dir
        self.res = parse_res(a.res)

    # -- helpers
    def ev(self, kind, **kw): self.summary['events'].append(dict(t=time.strftime('%H:%M:%S'), kind=kind, **kw))

    def cost_now(self):
        if self.rate is None or self.t_create is None: return 0.0
        return self.rate * ((self.t_end or time.time()) - self.t_create) / 3600.0

    def frames_remote(self): return '%s/pack/project/%s' % (self.job_dir, self.job['frames_dir'])

    # -- etapas
    def plan(self):
        a = self.a
        proj = os.path.abspath(a.project); slug = os.path.basename(proj.rstrip('/'))
        self.slug = slug
        self.out_dir = os.path.abspath(a.out_dir) if a.out_dir else os.path.join(proj, 'frames')
        if a.pack:
            self.tarball = os.path.abspath(a.pack)
            import tarfile
            with tarfile.open(self.tarball) as tf: self.job = json.load(tf.extractfile('job.json'))
        else:
            self.log('empacotando o projeto (so leitura)...')
            info = pack_project.build(proj, os.path.join(self.run_dir), a.script, a.blender, not a.no_blends, False, log=self.log)
            self.tarball, self.job = info['tarball'], info['job']
        self.pack_sha = pack_project.sha256(self.tarball); self.pack_mb = os.path.getsize(self.tarball) / 1e6
        P = build_plan(self.job, self.out_dir, parse_shots(a.shots), self.res, a.existing, a.chunk)
        self.P = P
        n = len(P['todo'])
        self.log('projeto: %s | pacote: %.1f MB | pasta de frames: %s' % (slug, self.pack_mb, self.out_dir))
        for r in P['rows']:
            self.log('  %-4s frames=%-4d a renderizar=%-4d (faltam=%d, ja na resolucao=%d, outra resolucao=%d)' % (r['id'], r['frames'], r['todo'], r['missing'], r['same'], r['other']))
        self.log('TOTAL a renderizar: %d frames em %d blocos | %dx%d, %d amostras, modo %s' % (n, len(P['chunks']), self.res[0], self.res[1], a.samples, a.mode if a.mode != 'auto' else self.job.get('mode', 'script')))
        cand = [r for r in P['rows'] if r['todo']]
        if cand:
            r0 = min(cand, key=lambda r: r['frames']); f0 = next(n for sh, n in P['todo'] if sh == r0['id'])
            if a.dry_run: self.log('  (dry-run) antes de gastar, o modo real renderiza localmente 1 frame de teste do pacote: %s frame %d (CPU, 180x320, 2 amostras)' % (r0['id'], f0))
            elif not a.no_verify:
                self.log('verificando o pacote: renderizando localmente %s frame %d (CPU, 180x320, 2 amostras)...' % (r0['id'], f0))
                v = pack_project.verify(self.tarball, a.blender, r0['id'], f0, mode=('script' if a.mode == 'auto' else a.mode), log=lambda *x: None)
                if not v['ok']: raise Abort('o pacote nao renderiza localmente (nada foi gasto): ' + v['tail'][-600:], EXIT_ERR)
                self.log('  ok (%.0fs, %d bytes)' % (v['seconds'], v['size']))
        if P['replace']: self.log('  %d frames locais de outra resolucao serao substituidos (os antigos vao para %s_substituidos/)' % (len(P['replace']), self.out_dir))
        return n

    def params(self, cap_seconds):
        a = self.a
        return dict(chunks=self.P['chunks'], samples=a.samples, res=a.res, procs=a.procs, threads=a.threads, device=a.device,
                    denoiser=a.denoiser, mode=('script' if a.mode == 'auto' else a.mode), persist=a.persist, nice=a.nice,
                    deadline_seconds=int(cap_seconds), ack_grace_seconds=a.ack_grace)

    def preflight(self):
        a = self.a
        self.balance0 = None
        try:
            b = self.client.balance(); self.balance0 = b.get('balanceAmount')
            self.log('saldo da conta: US$ %.2f (%s)' % (self.balance0, b.get('billingMode')))
        except ApiError as e:
            if e.status == 401: raise Abort('RUNPOD_API_KEY recusada (401). Confira a chave.', EXIT_ARGS)
            self.log('aviso: nao consegui ler o saldo (%s); seguindo' % e)
        prices, avail = {}, {}
        listed = [g.strip() for g in a.gpus.split(',') if g.strip()]
        clouds = {'community': ['COMMUNITY'], 'secure': ['SECURE'], 'any': ['COMMUNITY', 'SECURE']}[a.cloud]
        cat = {}
        for c in clouds:
            try:
                for g in self.client.list_gpus(c, True):
                    cat[(g['id'], c)] = dict(price=(g.get('price') or {}).get(c.lower()), avail=g.get('availability'), mem=g.get('memory') or 0)
            except ApiError as e:
                self.log('aviso: catalogo de GPUs (%s) indisponivel (%s); seguindo sem precos' % (c, e))
        self.prices = {}
        for (gid, c), v in cat.items(): self.prices.setdefault(gid, {})[c.lower()] = v['price']
        self.avail = {gid: v['avail'] for (gid, c), v in cat.items() if c == 'COMMUNITY'}
        pool = list(dict.fromkeys(listed + ([] if a.no_fallback_gpus else DEFAULT_GPUS + FALLBACK_GPUS)))
        # O catalogo NAO adiciona outras GPUs: o fallback automatico fica restrito a DEFAULT_GPUS + FALLBACK_GPUS (economicas/intermediarias).
        rank = {g: i for i, g in enumerate(dict.fromkeys(listed + DEFAULT_GPUS + FALLBACK_GPUS))}
        cands = []
        for c in clouds:
            for g in pool:
                v = cat.get((g, c))
                if v is None and cat: continue
                cands.append(dict(gpu=g, cloud=c, price=(v or {}).get('price'), availability=(v or {}).get('avail'), mem=(v or {}).get('mem')))
        cloud_rank = {c: i for i, c in enumerate(clouds)}
        # Community Cloud primeiro; dentro de cada nuvem, menor preco real primeiro (empate: ordem da fila economica)
        cands.sort(key=lambda x: (cloud_rank[x['cloud']], x['price'] if x['price'] is not None else 9, rank.get(x['gpu'], 99)))
        ok = [x for x in cands if x['price'] is None or x['price'] <= a.max_rate]
        if any(x['availability'] != 'NONE' for x in ok):
            skipped = [x for x in ok if x['availability'] == 'NONE']
            if skipped: self.log('  sem estoque segundo o catalogo (puladas nesta rodada): ' + ', '.join('%s %s' % (x['gpu'].replace('NVIDIA ', ''), x['cloud'][:4]) for x in skipped))
            ok = [x for x in ok if x['availability'] != 'NONE']
        self.log('GPUs candidatas (%d; comunitaria primeiro, depois secure; em cada nuvem do menor preco para o maior; teto US$ %.2f/h):' % (len(ok), a.max_rate))
        for x in ok[:14]:
            self.log('  %-38s %-9s %s  disponibilidade=%s' % (x['gpu'], x['cloud'], ('US$ %.2f/h' % x['price']) if x['price'] is not None else 'preco n/d', x['availability'] or 'n/d'))
        if len(ok) > 14: self.log('  ... +%d' % (len(ok) - 14))
        self.summary['candidates'] = cands
        if not ok: raise Abort('nenhuma GPU candidata dentro do preco maximo', EXIT_ERR)
        ps = [x['price'] for x in ok if x['price'] is not None]
        cheapest = min(ps) if ps else None
        if self.balance0 is not None and cheapest is not None and self.balance0 < cheapest:
            raise Abort('saldo US$ %.2f menor que 1 hora da GPU mais barata (US$ %.2f). Adicione credito em console.runpod.io/user/billing e rode de novo.' % (self.balance0, cheapest), EXIT_ERR)
        return ok

    def create_pod(self, cands):
        """Tenta as candidatas; se nenhuma tiver instancia, espera e tenta de novo (ate --gpu-wait-min minutos), relendo o catalogo."""
        a = self.a; t0 = time.time(); rnd = 0
        while True:
            rnd += 1
            try:
                return self._create_pod_once(cands)
            except NoCapacity as e:
                left = a.gpu_wait_min * 60 - (time.time() - t0)
                if left <= 0 or a.dry_run:
                    raise Abort('nao consegui um pod em nenhuma GPU candidata apos %d rodada(s) em %.0f min (%s)' % (rnd, (time.time() - t0) / 60, e), EXIT_ERR)
                wait = min(60, left)
                self.log('nenhuma GPU disponivel agora (rodada %d). Nova tentativa em %.0fs (desisto apos %g min)...' % (rnd, wait, a.gpu_wait_min))
                self.sleep(wait)
                try: cands = self.preflight()
                except Abort: pass

    def _create_pod_once(self, cands):
        a = self.a
        last = None
        for c in cands:
            price = c['price'] if c['price'] is not None else a.max_rate
            cap_h = min(a.max_hours, a.max_usd / price) if price > 0 else a.max_hours
            self.cap_seconds = cap_h * 3600
            name = 'render-%s-%s-%s' % (self.slug[:30], time.strftime('%m%d-%H%M%S'), '%04x' % random.randrange(65536))
            body = create_body(name, c['gpu'], c['cloud'], a.image, a.disk, self.pubkey, self.cap_seconds, self.job_dir, a.min_vcpu, a.min_ram)
            self.pod_name = name
            self.log('criando pod: %s (%s, %s) teto %.2f h / US$ %.2f' % (c['gpu'], c['cloud'], 'US$ %.2f/h' % price, cap_h, a.max_usd))
            try:
                status, pod = self.client.create_pod(body, idempotency_key=str(uuid.uuid4()))
            except ApiError as e:
                self.log('  falhou: HTTP %s %s' % (e.status, e.detail)); last = e; self.ev('create_fail', gpu=c['gpu'], status=e.status, detail=e.detail)
                if e.status == 402: raise Abort('sem saldo suficiente para criar o pod (402). Adicione credito.', EXIT_ERR)
                if e.status == 422: raise Abort('a API recusou o corpo da requisicao (422): %s %s' % (e.detail, (e.body or {}).get('errors')), EXIT_ERR)
                if e.status == 401: raise Abort('RUNPOD_API_KEY recusada (401)', EXIT_ARGS)
                if e.status == 409: raise Abort('limite da conta atingido (409): %s' % e.detail, EXIT_ERR)
                if e.status in (400, 403, 0): continue
                raise
            if status != 201 or not pod or 'id' not in pod:
                raise Abort('resposta inesperada ao criar o pod (HTTP %s): %s' % (status, str(pod)[:200]))
            self.pod_id = pod['id']; self.t_create = time.time(); self.rate = pod.get('cost') or c['price'] or a.max_rate
            self.summary.update(pod_id=self.pod_id, gpu=c['gpu'], cloud=c['cloud'], rate=self.rate, pod_name=name)
            self.log('  pod %s criado | taxa US$ %.3f/h' % (self.pod_id, self.rate)); self.ev('created', pod=self.pod_id, gpu=c['gpu'], rate=self.rate)
            try:
                self.wait_ready()
                return c
            except Abort as e:
                self.log('  pod nao ficou utilizavel: %s' % e); self.ev('ready_fail', pod=self.pod_id, reason=str(e))
                self.terminate_current()
                last = e
        raise NoCapacity(str(last))

    def wait_ready(self):
        a = self.a; t0 = time.time(); t_running = None
        while True:
            if time.time() - t0 > a.ready_timeout: raise Abort('pod nao ficou pronto em %ds' % a.ready_timeout)
            if t_running and time.time() - t_running > a.ssh_timeout: raise Abort('pod RUNNING mas sem SSH direto/IP publico apos %ds (host sem porta 22 publica?)' % a.ssh_timeout)
            pod = self.client.get_pod(self.pod_id)
            st = pod.get('status')
            if st in ('EXITED', 'ERROR', 'TERMINATED'): raise Abort('pod entrou em %s' % st)
            direct = ((pod.get('ssh') or {}).get('direct'))
            if st == 'RUNNING' and t_running is None: t_running = time.time()
            if st == 'RUNNING' and direct:
                self.rate = pod.get('cost') or self.rate
                T = self.make_transport(direct)
                rc, out, err = T.run('echo pronto', timeout=30)
                if rc == 0 and 'pronto' in out:
                    self.transport = T; self.log('  pod RUNNING e SSH ok (%s) apos %ds' % (T.describe(), time.time() - t0)); return
                self.log('  pod RUNNING, aguardando SSH...')
            else:
                self.log('  status do pod: %s' % st)
            self.sleep(a.poll_ready)

    def upload_and_start(self):
        a, T, J = self.a, self.transport, self.job_dir
        self.log('enviando pacote (%.1f MB)...' % self.pack_mb)
        for attempt in (1, 2, 3):
            try:
                rc, o, e = T.run('mkdir -p %s' % shlex.quote(J), 30)
                T.put(self.tarball, J + '/pack.tar.gz')
                rc, o, e = T.run('sha256sum %s/pack.tar.gz' % J, 120)
                if rc == 0 and o.split()[0] == self.pack_sha: break
                self.log('  sha256 do envio nao confere (tentativa %d)' % attempt)
            except TransportError as ex:
                self.log('  envio falhou (tentativa %d): %s' % (attempt, ex))
            if attempt == 3: raise Abort('nao consegui enviar o pacote para o pod')
            self.sleep(5)
        rc, o, e = T.run('mkdir -p {j}/pack && tar xzf {j}/pack.tar.gz -C {j}/pack && rm -f {j}/pack.tar.gz'.format(j=J), 300)
        if rc != 0: raise Abort('falha ao extrair o pacote no pod: ' + e[-200:])
        rc, o, e = T.run('cat > %s/params.json' % J, 30, json.dumps(self.params(self.cap_seconds)).encode())
        if rc != 0: raise Abort('falha ao gravar params.json no pod: ' + e[-200:])
        rc, o, e = T.run('touch %s/go' % J, 30)
        if rc != 0: raise Abort('falha ao iniciar o job: ' + e[-200:])
        self.t_started = time.time(); self.log('job iniciado no pod'); self.ev('job_started')

    def sync_frames(self, final=False):
        """Baixa os frames prontos e estaveis; valida e instala na pasta de frames do projeto."""
        T, J = self.transport, self.job_dir
        rc, out, err = T.run('JOB_DIR=%s python3 %s/pack/pod/render_manager.py --list-done' % (shlex.quote(J), J), 120)
        if rc != 0: self.log('  (aviso) nao consegui listar frames prontos: %s' % err[-120:]); return 0
        names = [l.strip() for l in out.splitlines() if l.strip().endswith('.png')]
        new = [n for n in names if n not in self.fetched]
        got = 0
        for i in range(0, len(new), 120):
            batch = new[i:i + 120]
            inc = os.path.join(self.run_dir, 'incoming')
            try: T.pull(self.frames_remote(), batch, inc)
            except TransportError as ex: self.log('  (aviso) download parcial falhou: %s' % ex); break
            if self.a.dry_run: self.fetched.update(batch); self.installed += len(batch); got += len(batch); continue
            for n in batch:
                src = os.path.join(inc, n)
                if not (os.path.isfile(src) and png_complete(src)) or png_dims(src) != self.res:
                    self.bad += 1; self.log('  frame invalido ignorado (sera baixado de novo): %s %s' % (n, png_dims(src) if os.path.isfile(src) else 'ausente')); continue
                self.install(n, src); self.fetched.add(n); got += 1
        return got

    def install(self, rel, src):
        sid = rel.split('/')[0]
        dst = os.path.join(self.out_dir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            bk = os.path.join(self.out_dir + '_substituidos', rel)
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            if os.path.exists(bk): os.remove(bk)
            os.replace(dst, bk)
        os.replace(src, dst); self.installed += 1

    def read_progress(self):
        rc, out, err = self.transport.run('cat %s/progress.json' % self.job_dir, 30)
        if rc != 0: return None
        try: return json.loads(out)
        except ValueError: return None

    def poll_until_done(self):
        a = self.a; last_pod_check = 0; fails = 0; total = len(self.P['todo'])
        self._last_upd = object(); self._last_upd_local = time.time()
        while True:
            cost = self.cost_now(); el = time.time() - self.t_create
            if el >= self.cap_seconds or cost >= a.max_usd:
                raise Abort('teto de custo/tempo atingido (%.2f h, US$ %.2f): encerrando' % (el / 3600, cost), EXIT_COST)
            pr = self.read_progress()
            if pr is None:
                fails += 1
                if fails >= 6 or time.time() - last_pod_check > 60:
                    last_pod_check = time.time()
                    st = (self.client.get_pod(self.pod_id) or {}).get('status')
                    if st in ('EXITED', 'ERROR', 'TERMINATED'): raise Abort('o pod parou sozinho (%s) antes de terminar' % st)
                if fails >= 12: raise Abort('sem resposta do pod por muito tempo')
            else:
                fails = 0
                if pr.get('updated') != getattr(self, '_last_upd', None): self._last_upd = pr.get('updated'); self._last_upd_local = time.time()
                elif not pr.get('final') and time.time() - self._last_upd_local > 240: raise Abort('o render_manager do pod parou de atualizar o progresso ha 4 min')
                new = self.sync_frames()
                eta = ('ETA %dm%02ds' % divmod(pr['eta_s'], 60)) if pr.get('eta_s') else 'ETA n/d'
                self.log('%s %d/%d frames (%d%%) | %.2f fps | %s | baixados %d | custo US$ %.3f' % (
                    pr.get('state'), pr.get('done', 0), pr.get('total', total), 100 * pr.get('done', 0) // max(1, pr.get('total', total)),
                    pr.get('frames_per_s', 0), eta, self.installed, cost))
                if pr.get('device') and not getattr(self, '_dev_logged', False): self.log('  ' + pr['device']); self._dev_logged = True
                if pr.get('errors'): self.summary['pod_errors'] = pr['errors']
                if pr.get('final') or pr.get('state') in ('done', 'failed'):
                    self.pod_progress = pr; return pr
            self.sleep(a.poll)

    def finish(self, pr):
        self.log('render encerrado no pod (%s). Baixando o que falta...' % pr.get('state'))
        for _ in range(6):
            self.sync_frames(final=True)
            expect = {'%s/%s' % (s, fname(self.job, n)) for s, n in self.P['todo']}
            if expect <= self.fetched: break
            self.sleep(3)
        missing = sorted({'%s/%s' % (s, fname(self.job, n)) for s, n in self.P['todo']} - self.fetched)
        try: self.transport.run('touch %s/ack' % self.job_dir, 20)
        except Exception: pass
        return missing

    # -- limpeza (sempre)
    def terminate_current(self):
        if not self.pod_id: return True
        ok = False
        old = (signal.signal(signal.SIGINT, signal.SIG_IGN), signal.signal(signal.SIGTERM, signal.SIG_IGN))
        try:
            for i in range(6):
                try:
                    self.client.terminate_pod(self.pod_id)
                    pod = None
                    try: pod = self.client.get_pod(self.pod_id)
                    except ApiError as e:
                        if e.status == 404: ok = True; break
                    if pod is None or pod.get('status') == 'TERMINATED': ok = True; break
                    self.log('  pod ainda aparece como %s; tentando de novo' % pod.get('status'))
                except ApiError as e:
                    self.log('  erro ao terminar o pod (%s); tentativa %d/6' % (e, i + 1))
                self.sleep(min(2 ** i, 20))
            if ok: self.t_end = self.t_end or time.time(); self.log('pod %s TERMINADO' % self.pod_id); self.ev('terminated', pod=self.pod_id)
            else: self.log('!!! NAO consegui terminar o pod %s. Apague agora em https://console.runpod.io/pods (ele cobra por hora).' % self.pod_id)
        finally:
            signal.signal(signal.SIGINT, old[0]); signal.signal(signal.SIGTERM, old[1])
        if ok: self.pod_id_done = self.pod_id; self.pod_id = None
        return ok

    def sweep_by_name(self):
        """Rede de seguranca: se o create deu timeout mas o pod existe, acha pelo nome e termina."""
        if not self.pod_name: return
        try:
            for p in self.client.list_pods():
                if p.get('name') == self.pod_name and p.get('status') != 'TERMINATED':
                    self.log('achei pod orfao %s (%s); terminando' % (p['id'], p.get('status'))); self.pod_id = p['id']; self.terminate_current()
        except ApiError as e:
            self.log('aviso: varredura por nome falhou: %s' % e)

    def salvage_and_cleanup(self):
        if self.pod_id and self.transport and not self.cleaned and not getattr(self, 'frames_done', False):
            try:
                self.log('salvando frames ja prontos antes de encerrar...')
                self.sync_frames()
            except BaseException as e:
                self.log('  (salvamento interrompido: %s)' % e)
        if self.pod_id: self.terminate_current()
        self.sweep_by_name()
        self.cleaned = True

    # -- execucao
    def run(self):
        a = self.a; code = EXIT_OK
        os.makedirs(self.run_dir, exist_ok=True)
        try: todo = self.plan()
        except Abort as e:
            self.log('ERRO: %s' % e); return e.code
        if todo == 0:
            self.log('nada a renderizar: todos os frames ja existem em %dx%d.' % self.res); return EXIT_OK
        self.pubkey = None
        try:
            cands = self.preflight()
            self.make_key()
            self.create_pod(cands)
            self.upload_and_start()
            pr = self.poll_until_done()
            missing = self.finish(pr); self.frames_done = True
            if pr.get('state') != 'done' or missing:
                self.log('INCOMPLETO: %d frames nao chegaram. Erros do pod: %s' % (len(missing), pr.get('errors')))
                code = EXIT_INCOMPLETE
        except Abort as e:
            self.log('ERRO: %s' % e); code = e.code
        except KeyboardInterrupt:
            self.log('interrompido (Ctrl-C): salvando frames e encerrando o pod...'); code = EXIT_INT
        except SystemExit:
            code = EXIT_INT
        except BaseException as e:
            self.log('ERRO inesperado: %r' % e); code = EXIT_ERR
            import traceback; self.log(traceback.format_exc())
        finally:
            self.salvage_and_cleanup()
            self.report(code)
        return code

    def make_key(self):
        if getattr(self.a, 'no_ssh_key', False): self.pubkey = 'ssh-ed25519 AAAA-dry-run-key'; self.key_path = '<chave-efemera>'; return
        self.key_path = os.path.join(self.run_dir, 'ssh_key')
        if not os.path.exists(self.key_path):
            subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'render-runpod-efemera', '-f', self.key_path], check=True)
        self.pubkey = open(self.key_path + '.pub').read().strip()

    def report(self, code):
        el = ((self.t_end or time.time()) - self.t_create) if self.t_create else 0
        cost = self.cost_now()
        bal = None
        if self.balance0 is not None and not self.a.dry_run:
            try: bal = self.client.balance().get('balanceAmount')
            except Exception: pass
        self.summary.update(exit_code=code, elapsed_seconds=round(el), cost_estimated_usd=round(cost, 4), frames_installed=self.installed,
                            balance_before=self.balance0, balance_after=bal, finished=time.strftime('%Y-%m-%d %H:%M:%S'))
        self.log('==== RESUMO ====')
        self.log('frames baixados: %d | tempo de pod: %dm%02ds | taxa US$ %.3f/h | CUSTO ESTIMADO (taxa x tempo): US$ %.3f' % (
            self.installed, el // 60, el % 60, self.rate or 0, cost))
        if bal is not None: self.log('saldo antes US$ %.2f -> depois US$ %.2f (o saldo real pode demorar ate 5 min para refletir)' % (self.balance0, bal))
        pod_left = bool(self.pod_id)
        self.log('pod terminado: %s' % ('NAO !!!' if pod_left else 'sim'))
        with open(os.path.join(self.run_dir, 'summary.json'), 'w') as f: json.dump(self.summary, f, indent=1, default=str)
        try:
            if getattr(self, 'key_path', None) and os.path.exists(self.key_path):
                os.remove(self.key_path); os.remove(self.key_path + '.pub')
        except OSError: pass


# ---------------------------------------------------------------------------------------- dry-run
class DryClient(RunpodClient):
    """Mesmas chamadas, mas so imprime o curl equivalente e devolve respostas SIMULADAS."""
    def __init__(self, log):
        super().__init__('***', logger=log); self.say = log; self.n = 0; self.deleted = False

    def request(self, method, path, body=None, params=None, headers=None):
        import urllib.parse
        url = self.base_url + path + (('?' + urllib.parse.urlencode(params)) if params else '')
        parts = ["curl -sS -X %s '%s'" % (method, url), "-H 'Authorization: Bearer $RUNPOD_API_KEY'"]
        for k, v in (headers or {}).items(): parts.append("-H '%s: %s'" % (k, v))
        if body is not None:
            parts.append("-H 'Content-Type: application/json'")
        self.say('[dry-run] ' + ' '.join(parts))
        if body is not None:
            b = json.loads(json.dumps(body))
            if isinstance(b.get('cmd'), list): b['cmd'] = ['<script do container: %d linhas, ver container_script()>' % len(b['cmd'][0].splitlines())]
            self.say('[dry-run]   -d ' + json.dumps(b, ensure_ascii=False, indent=2).replace('\n', '\n[dry-run]      '))
        self.n += 1
        if method == 'GET' and path == '/billing/balance': return 200, {'balanceAmount': 10.0, 'billingMode': 'PREPAID'}, {}
        if method == 'GET' and path == '/catalog/gpus':
            return 200, {'gpus': [{'id': 'NVIDIA GeForce RTX 3070', 'name': 'RTX 3070', 'memory': 8, 'price': {'community': 0.13, 'secure': 0.20}, 'availability': 'HIGH'},
                                  {'id': 'NVIDIA RTX A5000', 'name': 'RTX A5000', 'memory': 24, 'price': {'community': 0.16, 'secure': 0.27}, 'availability': 'HIGH'},
                                  {'id': 'NVIDIA RTX A4000', 'name': 'RTX A4000', 'memory': 16, 'price': {'community': 0.17, 'secure': 0.25}, 'availability': 'MEDIUM'},
                                  {'id': 'NVIDIA GeForce RTX 4090', 'name': 'RTX 4090', 'memory': 24, 'price': {'community': 0.34, 'secure': 0.59}, 'availability': 'HIGH'}]}, {}
        if method == 'POST' and path == '/pods':
            return 201, {'id': 'dryrun0pod001', 'name': body['name'], 'status': 'PROVISIONING', 'cost': 0.34}, {}
        if method == 'GET' and path.startswith('/pods/'):
            if self.deleted: return 200, {'id': 'dryrun0pod001', 'status': 'TERMINATED'}, {}
            return 200, {'id': 'dryrun0pod001', 'status': 'RUNNING', 'cost': 0.34, 'ssh': {'direct': {'host': '203.0.113.10', 'port': 22022, 'username': 'root'}}}, {}
        if method == 'GET' and path == '/pods': return 200, {'pods': []}, {}
        if method == 'DELETE': self.deleted = True; return 204, None, {}
        return 200, {}, {}


class DryTransport:
    def __init__(self, log, pack_sha, names): self.say, self.sha, self.names, self.total, self.k = log, pack_sha, names, len(names), 0
    def describe(self): return 'ssh root@203.0.113.10 -p 22022 (simulado)'
    def run(self, cmd, timeout=60, stdin_bytes=None):
        self.say('[dry-run] ssh -i <chave-efemera> -p 22022 root@203.0.113.10 %s' % shlex.quote(cmd if len(cmd) < 160 else cmd[:157] + '...'))
        if stdin_bytes: self.say('[dry-run]   (stdin) ' + stdin_bytes.decode()[:300] + (' ...' if len(stdin_bytes) > 300 else ''))
        if cmd.startswith('echo'): return 0, 'pronto\n', ''
        if 'sha256sum' in cmd: return 0, self.sha + '  pack.tar.gz\n', ''
        if 'progress.json' in cmd and cmd.startswith('cat '):
            self.k += 1; done = min(self.total, self.k * self.total // 3)
            return 0, json.dumps(dict(state='done' if done >= self.total else 'rendering', total=self.total, done=done, frames_per_s=1.0, eta_s=60, final=done >= self.total, device='RUNNER: device=OPTIX (simulado)')), ''
        if '--list-done' in cmd: return 0, '\n'.join(self.names[:self.k * self.total // 3]) + '\n', ''
        return 0, '', ''
    def put(self, local, remote, timeout=0): self.say('[dry-run] ssh -i <chave-efemera> -p 22022 root@203.0.113.10 "cat > %s" < %s' % (remote, local))
    def pull(self, remote_dir, names, local_dir, timeout=0):
        self.pulled = getattr(self, 'pulled', 0) + len(names)
        if not getattr(self, 'said_pull', False):
            self.said_pull = True; self.say('[dry-run] (a cada ciclo) ssh ... "tar -C %s -cf - -T -" | tar -xf - -C %s   <- lotes de ate 120 frames, so os prontos e estaveis' % (remote_dir, local_dir))


# ---------------------------------------------------------------------------------------- CLI
def parser():
    p = argparse.ArgumentParser(description='Renderiza um video 3D no Runpod (GPU) e devolve os frames.', formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument('project', help='pasta do video, ex.: work/extratora-wap-3d-v1')
    p.add_argument('--shots', default='', help='so estes shots: s03,s05:10-20 (padrao: todos)')
    p.add_argument('--res', default='1080x1920'); p.add_argument('--samples', type=int, default=64)
    p.add_argument('--gpus', default=','.join(DEFAULT_GPUS), help='ordem de preferencia (ids da API)')
    p.add_argument('--cloud', default='any', choices=['community', 'secure', 'any'], help='any (padrao) = comunitaria primeiro, depois Secure Cloud')
    p.add_argument('--no-fallback-gpus', action='store_true', help='usa somente as GPUs de --gpus')
    p.add_argument('--gpu-wait-min', type=float, default=15, help='minutos tentando conseguir um pod quando nao ha GPU disponivel (padrao 15)')
    p.add_argument('--max-hours', type=float, default=3.0, help='teto de tempo do pod'); p.add_argument('--max-usd', type=float, default=2.0, help='teto de gasto do pod')
    p.add_argument('--max-rate', type=float, default=0.90, help='ignora GPU mais cara que isso (US$/h)')
    p.add_argument('--existing', default='lowres', choices=['skip', 'lowres', 'overwrite'], help='frames que ja existem: skip=so os que faltam; lowres=tambem refaz os de outra resolucao; overwrite=tudo')
    p.add_argument('--out-dir', help='pasta dos frames (padrao: <projeto>/frames)')
    p.add_argument('--mode', default='auto', choices=['auto', 'script', 'blend'])
    p.add_argument('--procs', type=int, default=2, help='processos Blender simultaneos na GPU'); p.add_argument('--threads', type=int, default=4)
    p.add_argument('--device', default='auto', choices=['auto', 'optix', 'cuda', 'cpu']); p.add_argument('--denoiser', default='auto', choices=['auto', 'optix', 'oidn'])
    p.add_argument('--persist', action='store_true', help='persistent data do Cycles (mais rapido, mais memoria)')
    p.add_argument('--nice', type=int, default=0, help=argparse.SUPPRESS)
    p.add_argument('--chunk', type=int, default=30, help='frames por bloco'); p.add_argument('--image', default=DEFAULT_IMAGE); p.add_argument('--disk', type=int, default=40)
    p.add_argument('--min-vcpu', type=int, default=8); p.add_argument('--min-ram', type=int, default=24)
    p.add_argument('--poll', type=float, default=20); p.add_argument('--poll-ready', type=float, default=6); p.add_argument('--ready-timeout', type=int, default=900); p.add_argument('--ssh-timeout', type=int, default=240, help='segundos de espera pelo SSH depois de RUNNING')
    p.add_argument('--ack-grace', type=int, default=900, help='segundos que o pod espera o download antes de sair sozinho')
    p.add_argument('--script'); p.add_argument('--blender'); p.add_argument('--no-blends', action='store_true'); p.add_argument('--no-verify', action='store_true', help='nao renderiza 1 frame de teste local antes de criar o pod'); p.add_argument('--pack', help='usa um pacote ja criado')
    p.add_argument('--runs-dir', default=os.path.join(HERE, 'runs'))
    p.add_argument('--dry-run', action='store_true', help='nao chama a API: mostra o plano e as chamadas (curl) e simula o fluxo')
    p.add_argument('--api-base', default=os.environ.get('RUNPOD_API_BASE', BASE_URL)); p.add_argument('--remote-job-dir', default='/root/job')
    p.add_argument('--transport', default='ssh', choices=['ssh', 'local'], help=argparse.SUPPRESS)
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    ts = time.strftime('%Y%m%d-%H%M%S')
    slug = os.path.basename(os.path.abspath(a.project).rstrip('/'))
    run_dir = os.path.join(a.runs_dir, '%s-%s%s' % (slug, ts, '-dry' if a.dry_run else ''))
    os.makedirs(run_dir, exist_ok=True)
    log = Log(os.path.join(run_dir, 'run.log'))
    if a.samples < 1 or a.max_hours <= 0 or a.max_usd <= 0: print('valores invalidos'); return EXIT_ARGS
    key = os.environ.get('RUNPOD_API_KEY', '').strip()
    if a.dry_run:
        client = DryClient(log); a.no_ssh_key = True
        log('*** DRY-RUN: nada sera enviado ao Runpod; as respostas abaixo sao SIMULADAS ***')
    else:
        if not key:
            print('Falta a variavel RUNPOD_API_KEY (veja o README: criar conta, depositar, criar a chave). Use --dry-run para so ver o plano.'); return EXIT_ARGS
        client = RunpodClient(key, base_url=a.api_base, logger=log)
    o = Orchestrator(a, log, client, None, sleep=(lambda s: None) if a.dry_run else time.sleep)
    o.run_dir = run_dir
    if a.dry_run:
        o.make_transport = lambda direct: DryTransport(log, o.pack_sha, ['%s/%s' % (sid, fname(o.job, n)) for sid, n in o.P['todo']])
    elif a.transport == 'local':
        o.make_transport = lambda direct: LocalTransport(env={'JOB_DIR': a.remote_job_dir})
    else:
        o.make_transport = lambda direct: SshTransport(direct['host'], direct['port'], o.key_path, direct.get('username') or 'root')

    def on_signal(signum, frame): raise KeyboardInterrupt()
    signal.signal(signal.SIGINT, on_signal); signal.signal(signal.SIGTERM, on_signal)
    return o.run()


if __name__ == '__main__':
    sys.exit(main())
