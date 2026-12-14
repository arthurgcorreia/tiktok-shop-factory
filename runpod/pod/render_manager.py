#!/usr/bin/env python3
"""Roda no POD (ou num teste local): renderiza os chunks de params.json, retomavel, com arquivo de progresso.

Entradas (em JOB_DIR, padrao /root/job):  params.json, pack/ (pacote desempacotado)
Saidas: progress.json (atualizado a cada ~5 s), logs/*.log, DONE (quando termina), pack/project/frames/<shot>/f_NNNN.png
Modo auxiliar:  render_manager.py --list-done   -> imprime os frames prontos e estaveis (caminho relativo a pack/project/frames)
"""
import json, os, queue, signal, subprocess, sys, threading, time

JOB_DIR = os.environ.get('JOB_DIR', '/root/job')
PACK = os.path.join(JOB_DIR, 'pack')
PROGRESS = os.path.join(JOB_DIR, 'progress.json')
SETTLE_SECONDS = 4


def now(): return time.time()


def frame_path(job, shot, n):
    return os.path.join(PACK, 'project', job['frames_dir'], shot, '%s%0*d.png' % (job['frame_prefix'], job['frame_digits'], n))


def png_ok(p):
    try:
        sz = os.path.getsize(p)
        if sz < 100: return False
        with open(p, 'rb') as f:
            if f.read(8) != b'\x89PNG\r\n\x1a\n': return False
            f.seek(-12, 2); tail = f.read(12)
        return tail[4:8] == b'IEND'
    except OSError:
        return False


def settled(p):
    try: return png_ok(p) and (now() - os.path.getmtime(p)) >= SETTLE_SECONDS
    except OSError: return False


def atomic_write(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f: json.dump(obj, f)
    os.replace(tmp, path)


def planned_frames(job, params):
    out = []
    for shot, a, b in params['chunks']:
        out += [(shot, n) for n in range(a, b + 1)]
    return out


def list_done():
    job = json.load(open(os.path.join(PACK, 'job.json')))
    params = json.load(open(os.path.join(JOB_DIR, 'params.json')))
    for shot, n in planned_frames(job, params):
        p = frame_path(job, shot, n)
        if settled(p): print(os.path.relpath(p, os.path.join(PACK, 'project', job['frames_dir'])))


class Manager:
    def __init__(self):
        self.job = json.load(open(os.path.join(PACK, 'job.json')))
        self.params = json.load(open(os.path.join(JOB_DIR, 'params.json')))
        self.t0 = now()
        self.frames = planned_frames(self.job, self.params)
        self.total = len(self.frames)
        self.q = queue.Queue()
        self.procs = []
        self.lock = threading.Lock()
        self.errors = []
        self.device_info = ''
        self.state = 'rendering'
        self.stop = threading.Event()
        self.history = []
        os.makedirs(os.path.join(JOB_DIR, 'logs'), exist_ok=True)

    def missing(self, shot, a, b):
        return [n for n in range(a, b + 1) if not png_ok(frame_path(self.job, shot, n))]

    @staticmethod
    def ranges(nums):
        out = []
        for n in nums:
            if out and n == out[-1][1] + 1: out[-1][1] = n
            else: out.append([n, n])
        return out

    def snapshot(self):
        done = 0; per = {}
        for shot, n in self.frames:
            ok = png_ok(frame_path(self.job, shot, n))
            d = per.setdefault(shot, [0, 0]); d[1] += 1
            if ok: d[0] += 1; done += 1
        return done, per

    def write_progress(self, final=False):
        done, per = self.snapshot()
        t = now()
        self.history.append((t, done)); self.history = [h for h in self.history if t - h[0] <= 120]
        rate = 0.0
        if len(self.history) > 1 and self.history[-1][0] > self.history[0][0]:
            rate = (self.history[-1][1] - self.history[0][1]) / (self.history[-1][0] - self.history[0][0])
        eta = (self.total - done) / rate if rate > 0 else None
        atomic_write(PROGRESS, dict(state=self.state, total=self.total, done=done, per_shot=per, started=self.t0, updated=t,
                                    elapsed=round(t - self.t0, 1), frames_per_s=round(rate, 4), eta_s=round(eta) if eta else None,
                                    device=self.device_info, errors=self.errors[-5:], final=final))

    def progress_loop(self):
        while not self.stop.is_set():
            try: self.write_progress()
            except Exception as e: self.errors.append('progress: %s' % e)
            self.stop.wait(5)

    def run_range(self, shot, a, b, attempt):
        p = self.params
        cmd = (['nice', '-n', str(p['nice'])] if p.get('nice') else []) + [p['blender'], '-b', '--factory-startup', '-noaudio', '-P', os.path.join(PACK, 'pod', 'blender_runner.py'), '--',
               '--root', PACK, '--shot', shot, '--range', str(a), str(b), '--samples', str(p['samples']), '--res', p['res'],
               '--device', p.get('device', 'auto'), '--denoiser', p.get('denoiser', 'auto'), '--threads', str(p.get('threads', 4)),
               '--mode', p.get('mode', 'script')]
        if p.get('persist'): cmd.append('--persist')
        logp = os.path.join(JOB_DIR, 'logs', '%s_%d-%d.try%d.log' % (shot, a, b, attempt))
        with open(logp, 'w') as lf:
            pr = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, cwd=PACK)
            with self.lock: self.procs.append(pr)
            while pr.poll() is None:
                if self.stop.is_set(): pr.kill(); break
                time.sleep(1)
            with self.lock:
                if pr in self.procs: self.procs.remove(pr)
        try:
            for line in open(logp, errors='replace'):
                if line.startswith('RUNNER: device='): self.device_info = line[8:].strip()[:300]
        except OSError: pass
        return pr.returncode, logp

    def worker(self):
        while not self.stop.is_set():
            try: shot, a, b = self.q.get_nowait()
            except queue.Empty: return
            for attempt in (1, 2, 3):
                miss = self.missing(shot, a, b)
                if not miss: break
                for ra, rb in self.ranges(miss):
                    rc, logp = self.run_range(shot, ra, rb, attempt)
                    if rc != 0:
                        tail = ''
                        try: tail = open(logp, errors='replace').read()[-300:].replace('\n', ' | ')
                        except OSError: pass
                        self.errors.append('%s %d-%d tentativa %d rc=%s %s' % (shot, ra, rb, attempt, rc, tail))
                if not self.missing(shot, a, b): break

    def run(self):
        for c in self.params['chunks']: self.q.put(tuple(c))
        threading.Thread(target=self.progress_loop, daemon=True).start()
        deadline = self.t0 + float(self.params.get('deadline_seconds', 6 * 3600))
        ths = [threading.Thread(target=self.worker) for _ in range(int(self.params.get('procs', 2)))]
        for t in ths: t.start()
        while any(t.is_alive() for t in ths):
            if now() > deadline:
                self.errors.append('prazo maximo do pod atingido'); self.state = 'failed'; self.stop.set()
                with self.lock:
                    for pr in self.procs: pr.kill()
                break
            time.sleep(2)
        for t in ths: t.join(timeout=30)
        done, per = self.snapshot()
        if self.state != 'failed':
            self.state = 'done' if done == self.total else 'failed'
            if self.state == 'failed': self.errors.append('faltam %d frames' % (self.total - done))
        self.stop.set()
        self.write_progress(final=True)
        open(os.path.join(JOB_DIR, 'DONE'), 'w').write(self.state)
        return self.state


def main():
    if '--list-done' in sys.argv:
        return list_done()
    m = Manager()
    signal.signal(signal.SIGTERM, lambda *a: (m.stop.set(), sys.exit(143)))
    state = m.run()
    print('RENDER_MANAGER: estado final', state, flush=True)
    # espera o orquestrador baixar os frames (ack) e depois sai -> o container termina e o pod e apagado (terminateOnExit)
    grace = float(m.params.get('ack_grace_seconds', 900)); t0 = now()
    while now() - t0 < grace and not os.path.exists(os.path.join(JOB_DIR, 'ack')):
        time.sleep(2)
    print('RENDER_MANAGER: saindo (ack=%s)' % os.path.exists(os.path.join(JOB_DIR, 'ack')), flush=True)
    sys.exit(0 if state == 'done' else 1)


if __name__ == '__main__':
    main()
