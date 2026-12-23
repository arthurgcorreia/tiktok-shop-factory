"""Testes do pipeline Runpod (sem gastar nada, sem GPU): python3 -m unittest discover -s tests -v
Usa um servidor falso da API (tests/mock_runpod.py) e o Blender local em CPU (prioridade baixa) num mini projeto.
Com jsonschema instalado (ex.: /tmp/tvenv/bin/python) o corpo do POST /pods e validado contra o OpenAPI oficial."""
import json, os, shutil, signal, subprocess, sys, tempfile, threading, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); RP = os.path.dirname(HERE)
sys.path.insert(0, RP); sys.path.insert(0, HERE)
import mock_runpod, miniproject, pack_project
import render_on_runpod as R
from runpod_api import RunpodClient, ApiError

BLENDER = os.environ.get('BLENDER_BIN', pack_project.DEFAULT_BLENDER)
needs_blender = unittest.skipUnless(os.path.isfile(BLENDER), 'Blender local ausente')
needs_posix = unittest.skipIf(os.name != 'posix', 'testes do pipeline RunPod requerem sistema POSIX (bash, killpg, ssh)')


def base_args(st, tmp, extra=(), transport='local'):
    return ['--transport', transport, '--remote-job-dir', os.path.join(tmp, 'job'), '--api-base', st.url, '--runs-dir', os.path.join(tmp, 'runs'),
            '--res', '96x160', '--samples', '2', '--poll', '0.5', '--poll-ready', '0.2', '--device', 'cpu', '--procs', '2', '--threads', '1',
            '--nice', '19', '--chunk', '2', '--no-verify'] + list(extra)   # sem --gpus: usa o padrao economico (desde 23/12/2026)


@needs_posix
class ApiLayer(unittest.TestCase):
    def setUp(self):
        self.st = mock_runpod.start(); self.c = RunpodClient('test-key', base_url=self.st.url, sleep=lambda s: None)
    def tearDown(self): mock_runpod.stop(self.st)

    def test_balance_and_catalog(self):
        self.assertEqual(self.c.balance()['balanceAmount'], 10.0)
        g = {x['id']: x for x in self.c.list_gpus()}
        self.assertEqual(g['NVIDIA GeForce RTX 4090']['price']['community'], 0.34)
        m, path, _ = self.st.requests[-1]; self.assertEqual(path, '/catalog/gpus')

    def test_bad_key(self):
        with self.assertRaises(ApiError) as cm: RunpodClient('errada', base_url=self.st.url).balance()
        self.assertEqual(cm.exception.status, 401)

    def test_create_body_matches_openapi_and_idempotency(self):
        body = R.create_body('t-1', 'NVIDIA GeForce RTX 4090', 'COMMUNITY', R.DEFAULT_IMAGE, 40, 'ssh-ed25519 AAAA x', 3600, '/root/job', 8, 24)
        self.st.env_extra = {'SKIP_SSHD': '1', 'JOB_DIR': tempfile.mkdtemp(), 'WAIT_GO_SECONDS': '1'}
        s, pod = self.c.create_pod(body, idempotency_key='abc')
        self.assertEqual(s, 201); self.assertEqual(pod['status'], 'PROVISIONING')
        s2, pod2 = self.c.create_pod(body, idempotency_key='abc')
        self.assertEqual(pod['id'], pod2['id']); self.assertEqual(len(self.st.pods), 1)
        self.assertTrue(self.c.terminate_pod(pod['id']))
        self.assertEqual(self.c.get_pod(pod['id'])['status'], 'TERMINATED')

    def test_invalid_body_422(self):
        body = R.create_body('t-2', 'NVIDIA GeForce RTX 4090', 'COMMUNITY', R.DEFAULT_IMAGE, 40, 'k', 3600, '/root/job', 8, 24)
        body['restarts']['max'] = 3   # nao permitido com NEVER
        with self.assertRaises(ApiError) as cm: self.c.create_pod(body)
        self.assertEqual(cm.exception.status, 422)

    def test_retry_on_500_with_same_idempotency_key(self):
        self.st.env_extra = {'SKIP_SSHD': '1', 'JOB_DIR': tempfile.mkdtemp(), 'WAIT_GO_SECONDS': '1'}
        self.st.fail_create_500_once = True
        body = R.create_body('t-3', 'NVIDIA GeForce RTX 4090', 'COMMUNITY', R.DEFAULT_IMAGE, 40, 'k', 3600, '/root/job', 8, 24)
        s, pod = self.c.create_pod(body, idempotency_key='k500')
        self.assertEqual(s, 201); self.assertEqual(len(self.st.pods), 1, 'retry nao pode criar um segundo pod')
        self.c.terminate_pod(pod['id'])

    def test_terminate_404_is_ok(self):
        self.assertTrue(self.c.terminate_pod('nao-existe'))


@needs_posix
class Planning(unittest.TestCase):
    def test_shots_parse_and_plan(self):
        self.assertEqual(R.parse_shots('s03,s05:10-20,s07:4'), {'s03': None, 's05': (10, 20), 's07': (4, 4)})
        tmp = tempfile.mkdtemp()
        try:
            root = miniproject.make(tmp)
            job = dict(shots=[dict(id='s01', frames=4), dict(id='s02', frames=3)], frame_prefix='f_', frame_digits=4)
            out = os.path.join(tmp, 'frames'); os.makedirs(out + '/s01')
            # frame 1 existe na resolucao certa, frame 2 em outra resolucao
            from tests_png import write_png
            write_png(out + '/s01/f_0001.png', 96, 160); write_png(out + '/s01/f_0002.png', 48, 80)
            P = R.build_plan(job, out, None, (96, 160), 'lowres', 30)
            self.assertEqual(len(P['todo']), 6)   # 7 frames - 1 ja ok
            self.assertEqual(P['replace'], {('s01', 2)})
            P2 = R.build_plan(job, out, None, (96, 160), 'skip', 30)
            self.assertEqual(len(P2['todo']), 5)  # so os que faltam
            P3 = R.build_plan(job, out, {'s02': (2, 3)}, (96, 160), 'lowres', 30)
            self.assertEqual(P3['chunks'], [['s02', 2, 3]])
        finally: shutil.rmtree(tmp, ignore_errors=True)

    def test_container_script_is_valid_bash(self):
        r = subprocess.run(['bash', '-n', '-c', R.container_script()], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_dry_run_makes_no_network_calls(self):
        tmp = tempfile.mkdtemp()
        try:
            root = miniproject.make(tmp)
            rc = R.main([root, '--dry-run', '--runs-dir', os.path.join(tmp, 'runs'), '--res', '96x160', '--out-dir', os.path.join(tmp, 'frames')])
            self.assertEqual(rc, 0)
            log = open([os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(tmp, 'runs')) for f in fs if f == 'run.log'][0]).read()
            for needle in ("curl -sS -X POST 'https://api.runpod.io/v2/pods'", "curl -sS -X DELETE", "terminateOnExit", '"cloud": "COMMUNITY"', 'RTX 3070', 'pod terminado: sim'):
                self.assertIn(needle, log)
            self.assertNotIn('"id": "NVIDIA GeForce RTX 4090"', log, 'a 4090 (cara) nao pode ser escolhida pelo padrao')
        finally: shutil.rmtree(tmp, ignore_errors=True)


@needs_posix
@needs_blender
class PackAndRender(unittest.TestCase):
    def test_pack_and_verify_renders_frame(self):
        tmp = tempfile.mkdtemp()
        try:
            root = miniproject.make(tmp)
            info = pack_project.build(root, os.path.join(tmp, 'out'), strict=True, log=lambda *a: None)
            self.assertEqual((info['shots'], info['frames']), (2, 7))
            import tarfile
            names = tarfile.open(info['tarball']).getnames()
            for n in ('job.json', 'pod/blender_runner.py', 'pod/pod_bootstrap.sh', 'pod/render_manager.py', 'pipeline/blender/clay3d.py', 'project/assets/cutout/tiny.png', 'project/blender/mini_3d.py', 'project/timeline.json'):
                self.assertIn(n, names)
            before = os.stat(root + '/blender/mini_3d.py').st_mtime
            v = pack_project.verify(info['tarball'], BLENDER, 's02', 2, res='64x96', samples=2, log=lambda *a: None)
            self.assertTrue(v['ok'], v['tail']); self.assertGreater(v['size'], 1500)
            self.assertEqual(before, os.stat(root + '/blender/mini_3d.py').st_mtime)
            self.assertFalse(os.path.exists(root + '/frames'), 'o projeto original nao pode receber frames do teste')
            self.assertFalse(os.path.exists(root + '/blender/events'), 'o projeto original nao pode ser alterado')
        finally: shutil.rmtree(tmp, ignore_errors=True)

    def test_strict_flags_absolute_paths(self):
        tmp = tempfile.mkdtemp()
        try:
            root = miniproject.make(tmp)
            s = open(root + '/blender/mini_3d.py').read() + "\nEXTRA = '/home/alguem/textura.png'\n"
            open(root + '/blender/mini_3d.py', 'w').write(s)
            with self.assertRaises(SystemExit): pack_project.build(root, os.path.join(tmp, 'out'), strict=True, log=lambda *a: None)
            info = pack_project.build(root, os.path.join(tmp, 'out'), strict=False, log=lambda *a: None)
            self.assertTrue(info['problems'])
        finally: shutil.rmtree(tmp, ignore_errors=True)


@needs_posix
@needs_blender
class EndToEnd(unittest.TestCase):
    """Orquestrador real + servidor falso + 'pod' local (o comando do container roda de verdade, com Blender em CPU)."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.root = miniproject.make(self.tmp)
        self.st = mock_runpod.start()
        self.job = os.path.join(self.tmp, 'job')
        self.st.env_extra = {'SKIP_SSHD': '1', 'BLENDER_BIN': BLENDER, 'WAIT_GO_SECONDS': '120'}
        self.out = os.path.join(self.tmp, 'frames')
        os.environ['RUNPOD_API_KEY'] = 'test-key'
    def tearDown(self):
        mock_runpod.stop(self.st); shutil.rmtree(self.tmp, ignore_errors=True)

    def args(self, *extra): return [self.root, '--out-dir', self.out] + base_args(self.st, self.tmp, extra)

    def test_full_flow_with_gpu_fallback_and_cleanup(self):
        self.st.fail_gpus = {'NVIDIA GeForce RTX 3070'}      # 1a opcao economica sem capacidade -> cai para a proxima mais barata (A5000)
        rc = R.main(self.args())
        self.assertEqual(rc, 0)
        frames = sorted(os.path.relpath(os.path.join(dp, f), self.out) for dp, _, fs in os.walk(self.out) for f in fs if f.endswith('.png'))
        self.assertEqual(len(frames), 7, frames)
        from render_on_runpod import png_dims
        self.assertTrue(all(png_dims(os.path.join(self.out, f)) == (96, 160) for f in frames))
        creates = [b for m, p, b in self.st.requests if m == 'POST' and p == '/pods']
        self.assertEqual([c['gpu']['id'] for c in creates], ['NVIDIA GeForce RTX 3070', 'NVIDIA RTX A5000'])
        self.assertTrue(all(c['cloud'] == 'COMMUNITY' for c in creates))
        self.assertFalse(any(c['gpu']['id'] == 'NVIDIA GeForce RTX 4090' for c in creates), 'a 4090 (cara) nao entra no fallback automatico')
        pods = list(self.st.pods.values()); self.assertEqual(len(pods), 1)
        time.sleep(0.5)
        self.assertEqual(self.st.pods[pods[0]['id']]['status'], 'TERMINATED')
        run = [d for d in os.listdir(os.path.join(self.tmp, 'runs'))][0]
        summ = json.load(open(os.path.join(self.tmp, 'runs', run, 'summary.json')))
        self.assertEqual(summ['gpu'], 'NVIDIA RTX A5000'); self.assertEqual(summ['frames_installed'], 7); self.assertIn('cost_estimated_usd', summ)
        # retomada: segunda rodada nao tem nada a fazer e nao cria pod
        n = len(creates)
        self.assertEqual(R.main(self.args()), 0)
        self.assertEqual(len([1 for m, p, b in self.st.requests if m == 'POST' and p == '/pods']), n)

    def test_local_verification_blocks_broken_pack(self):
        s = open(self.root + '/blender/mini_3d.py').read().replace("tiny.png", "nao_existe.png")   # asset ausente -> render local falha
        open(self.root + '/blender/mini_3d.py', 'w').write(s)
        args = [a for a in self.args() if a != '--no-verify']
        rc = R.main(args)
        self.assertNotEqual(rc, 0)
        self.assertEqual([1 for m, p, b in self.st.requests if m == 'POST' and p == '/pods'], [], 'nao pode criar pod se o pacote nao renderiza')

    def test_cost_guard_terminates_pod(self):
        rc = R.main(self.args('--max-hours', '0.0004'))      # ~1,4 s
        self.assertEqual(rc, R.EXIT_COST)
        p = list(self.st.pods.values())[0]
        self.assertEqual(p['status'], 'TERMINATED')

    def test_ctrl_c_terminates_pod(self):
        cmd = [sys.executable, os.path.join(RP, 'render_on_runpod.py')] + self.args()
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, RUNPOD_API_KEY='test-key'))
        t0 = time.time()
        while time.time() - t0 < 60 and not os.path.exists(os.path.join(self.job, 'go')): time.sleep(0.2)
        self.assertTrue(os.path.exists(os.path.join(self.job, 'go')), 'job nao iniciou')
        pr.send_signal(signal.SIGINT)
        out = pr.communicate(timeout=120)[0]
        self.assertEqual(pr.returncode, R.EXIT_INT, out[-1500:])
        p = list(self.st.pods.values())[0]
        self.assertEqual(p['status'], 'TERMINATED'); self.assertIn('TERMINADO', out)

    def test_pod_self_terminates_if_orchestrator_dies(self):
        """Rede de seguranca: orquestrador morto (SIGKILL) -> o pod termina o render, espera o ack e sai sozinho (terminateOnExit)."""
        cmd = [sys.executable, os.path.join(RP, 'render_on_runpod.py')] + self.args('--ack-grace', '4')
        pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, RUNPOD_API_KEY='test-key'))
        t0 = time.time()
        while time.time() - t0 < 60 and not os.path.exists(os.path.join(self.job, 'go')): time.sleep(0.2)
        pr.kill(); pr.wait()
        p = list(self.st.pods.values())[0]
        t0 = time.time()
        while time.time() - t0 < 180 and p['proc'].poll() is None: time.sleep(1)
        self.assertIsNotNone(p['proc'].poll(), 'o container nao saiu sozinho')
        with self.st.lock: mock_runpod.refresh(self.st, p)
        self.assertEqual(p['status'], 'TERMINATED'); self.assertTrue(p['how'].startswith('self-exit'))


try:
    import fake_sshd
except Exception:
    fake_sshd = None


@needs_posix
@needs_blender
@unittest.skipUnless(fake_sshd, 'asyncssh ausente (pip install asyncssh num venv)')
class RealSshTransport(unittest.TestCase):
    """Usa os binarios ssh/scp de verdade contra um sshd falso: confere flags, upload (scp), exec e download (tar sobre ssh)."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.box = fake_sshd.start(os.path.join(self.tmp, 'hostkey'))
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', os.path.join(self.tmp, 'k')], check=True)
        from transport import SshTransport
        self.T = SshTransport('127.0.0.1', self.box['port'], os.path.join(self.tmp, 'k'))
    def tearDown(self): fake_sshd.stop(self.box); shutil.rmtree(self.tmp, ignore_errors=True)

    def test_run_put_pull(self):
        rc, out, err = self.T.run('echo pronto', 30); self.assertEqual((rc, out.strip()), (0, 'pronto'), err)
        rc, out, err = self.T.run('cat > %s/x.txt' % self.tmp, 30, b'ola'); self.assertEqual(rc, 0, err); self.assertEqual(open(self.tmp + '/x.txt').read(), 'ola')
        src = os.path.join(self.tmp, 'a.bin'); open(src, 'wb').write(os.urandom(200000))
        os.makedirs(self.tmp + '/up'); self.T.put(src, self.tmp + '/up/b.bin')
        self.assertEqual(open(src, 'rb').read(), open(self.tmp + '/up/b.bin', 'rb').read())
        os.makedirs(self.tmp + '/rem/s01'); 
        for n in ('f_0001.png', 'f_0002.png'): open(self.tmp + '/rem/s01/' + n, 'wb').write(n.encode())
        self.T.pull(self.tmp + '/rem', ['s01/f_0001.png', 's01/f_0002.png'], self.tmp + '/inc')
        self.assertEqual(open(self.tmp + '/inc/s01/f_0002.png', 'rb').read(), b'f_0002.png')
        rc, out, err = self.T.run('exit 7', 30); self.assertEqual(rc, 7)

    def test_end_to_end_over_ssh(self):
        os.environ['RUNPOD_API_KEY'] = 'test-key'
        st = mock_runpod.start(); st.ssh_port = self.box['port']
        job = os.path.join(self.tmp, 'job'); root = miniproject.make(self.tmp)
        st.env_extra = {'SKIP_SSHD': '1', 'BLENDER_BIN': BLENDER, 'WAIT_GO_SECONDS': '120'}
        out = os.path.join(self.tmp, 'frames')
        try:
            rc = R.main([root, '--out-dir', out] + base_args(st, self.tmp, transport='ssh'))
        finally:
            pods = list(st.pods.values()); mock_runpod.stop(st)
        self.assertEqual(rc, 0)
        self.assertEqual(sum(len(f) for _, _, f in os.walk(out)), 7)
        self.assertEqual(pods[0]['status'], 'TERMINATED')


@needs_posix
class GpuSelection(unittest.TestCase):
    """Padrao desde 23/12/2026 (Arthur, 05:25 BRT): GPUs economicas, Community Cloud primeiro pelo menor preco, sem GPUs caras no fallback automatico."""
    ECON = ['NVIDIA GeForce RTX 3070', 'NVIDIA RTX A5000', 'NVIDIA RTX A4000', 'NVIDIA GeForce RTX 3080', 'NVIDIA GeForce RTX 3080 Ti',
            'NVIDIA RTX A4500', 'NVIDIA GeForce RTX 4070 Ti', 'NVIDIA RTX 4000 Ada Generation']

    def setUp(self):
        self.st = mock_runpod.start()
        self.st.rate = {'NVIDIA GeForce RTX 3070': 0.13, 'NVIDIA RTX A5000': 0.16, 'NVIDIA RTX A4000': 0.17, 'NVIDIA GeForce RTX 3080': 0.17,
                        'NVIDIA GeForce RTX 3090': 0.22, 'NVIDIA GeForce RTX 4090': 0.34, 'NVIDIA RTX A6000': 0.33, 'NVIDIA A40': 0.35,
                        'NVIDIA L40': 0.69}
        self.st.avail = {g: 'HIGH' for g in self.st.rate}
        self.c = RunpodClient('test-key', base_url=self.st.url, sleep=lambda s: None)
    def tearDown(self): mock_runpod.stop(self.st)

    def candidates(self, *extra):
        a = R.parser().parse_args(['/tmp/projeto-x'] + list(extra))
        o = R.Orchestrator(a, R.Log(), self.c, None, sleep=lambda s: None)
        return [(x['gpu'], x['cloud']) for x in o.preflight()]

    def test_defaults_are_economic(self):
        self.assertEqual(R.DEFAULT_GPUS, self.ECON)
        self.assertEqual(R.FALLBACK_GPUS, ['NVIDIA GeForce RTX 3090', 'NVIDIA GeForce RTX 3090 Ti'])
        for g in R.DEFAULT_GPUS + R.FALLBACK_GPUS:
            for w in ('4090', '4080', '5080', '5090', 'A6000', 'A40 ', 'L40'):
                self.assertNotIn(w, g + ' ')

    def test_community_first_then_cheapest_and_no_expensive_fallback(self):
        c = self.candidates()
        self.assertEqual(c[0], ('NVIDIA GeForce RTX 3070', 'COMMUNITY'))
        clouds = [cl for _, cl in c]
        self.assertEqual(clouds, sorted(clouds, key=lambda cl: cl != 'COMMUNITY'), 'Community Cloud vem antes da Secure Cloud')
        community = [g for g, cl in c if cl == 'COMMUNITY']
        self.assertEqual(community, ['NVIDIA GeForce RTX 3070', 'NVIDIA RTX A5000', 'NVIDIA RTX A4000', 'NVIDIA GeForce RTX 3080', 'NVIDIA GeForce RTX 3090'])
        for g, _ in c:
            self.assertFalse(any(w in g for w in ('4090', 'A6000', 'A40 ', 'L40')), g + ' ')

    def test_orders_by_real_price_inside_community(self):
        self.st.rate['NVIDIA GeForce RTX 3070'] = 0.19   # se a 3070 ficar mais cara, a mais barata da comunidade passa na frente
        c = self.candidates()
        self.assertEqual(c[0], ('NVIDIA RTX A5000', 'COMMUNITY'))


if __name__ == '__main__':
    unittest.main()
