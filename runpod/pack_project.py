#!/usr/bin/env python3
"""Empacota um projeto de video 3D (Blender) num unico .tar.gz pronto para o pod do Runpod.

Uso:  python3 pack_project.py work/<slug> [--out DIR] [--verify [SHOT:FRAME]] [--no-blends] [--strict]

O pacote tem:
  job.json                  manifesto (shots, frames, caminhos de origem a remapear, perfil de render)
  pod/                      pod_bootstrap.sh + blender_runner.py (+ este manifesto de scripts do pod)
  pipeline/blender/*.py     clay3d.py, clay_studio3d.py, diorama3d.py, clay_actor3d.py e overlay_lib.py
  project/                  timeline.json, blender/<script>.py (+ irmaos), assets referenciados, .blend empacotados
Os arquivos originais do projeto NUNCA sao alterados (so lidos). Os caminhos absolutos do script
(ROOT do projeto e pasta blender/ do pipeline) sao trocados em memoria pelo blender_runner.py.
"""
import argparse, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_BLENDER = os.path.join(os.path.dirname(HERE), 'lib', 'blender')
# Blender local: BLENDER_BIN > factory.config.yaml (via tsf) > PATH
def _default_blender():
    try:
        sys.path.insert(0, os.path.dirname(HERE)); from tsf.config import detect_blender
        return detect_blender() or 'blender'
    except Exception:
        return shutil.which('blender') or 'blender'
DEFAULT_BLENDER = _default_blender()
BLENDER_VERSION = '4.5.17'
BLENDER_URL = 'https://download.blender.org/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz'
BLENDER_SHA256 = 'b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d'
# Perfil usado so no modo "blend" (o modo "script" ja aplica o proprio perfil do script).
BLEND_PROFILE = dict(use_adaptive_sampling=True, adaptive_threshold=0.03, max_bounces=3, diffuse_bounces=1,
                     glossy_bounces=1, transmission_bounces=2, transparent_max_bounces=8,
                     denoising_input_passes='RGB_ALBEDO_NORMAL', denoising_prefilter='ACCURATE')
ABS_RE = re.compile(r"""['"](/(?:workspace|home|tmp|root|mnt|Users|opt|var|media|data)[^'"\n]*)['"]""")
ROOT_REL_RE = re.compile(r"""\bROOT\s*\+\s*['"](/[^'"\n]+)['"]""")
JOIN_REL_RE = re.compile(r"""os\.path\.join\(\s*ROOT\s*,\s*['"]([^'"\n]+)['"]""")
SKIP_DIRS = {'__pycache__', 'scenes', 'logs', 'events', '.git'}


def _posix(p):
    return str(p).replace('\\', '/')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def find_script(root, forced=None):
    bdir = os.path.join(root, 'blender')
    if forced:
        p = forced if os.path.isabs(forced) else os.path.join(root, forced)
        if not os.path.isfile(p): raise SystemExit('script nao encontrado: ' + p)
        return _posix(os.path.relpath(p, root))
    cands = sorted(f for f in os.listdir(bdir) if f.endswith('_3d.py')) if os.path.isdir(bdir) else []
    if len(cands) != 1:
        raise SystemExit('nao consegui escolher o script de cenas em %s (candidatos: %s). Use --script.' % (bdir, cands))
    return 'blender/' + cands[0]


def read_timeline(root):
    p = os.path.join(root, 'timeline.json')
    if not os.path.isfile(p): raise SystemExit('timeline.json ausente em ' + root)
    tl = json.load(open(p, encoding='utf-8'))
    shots = [dict(id=s['id'], frames=int(s['frames'])) for s in tl['shots']]
    return tl, shots


def scan_python(files, root, pipeline_blender):
    """Acha caminhos absolutos e referencias ROOT+'/x' nos .py incluidos."""
    refs, unresolved, notes = set(), [], []
    for f in files:
        try: txt = open(f, encoding='utf-8').read()
        except Exception: continue
        for m in ABS_RE.finditer(txt):
            p = m.group(1)
            if p.startswith(root) or p.startswith(pipeline_blender): 
                if p.startswith(root) and p != root:
                    rel = _posix(os.path.relpath(p, root)); refs.add(rel)
                continue
            unresolved.append(dict(file=f, path=p))
        for m in ROOT_REL_RE.finditer(txt): refs.add(m.group(1).lstrip('/'))
        for m in JOIN_REL_RE.finditer(txt): refs.add(m.group(1).lstrip('/'))
        if re.search(r"BLENDER_EEVEE|engine\s*=\s*C?\.?ENGINE", txt) and 'CYCLES' not in txt:
            notes.append('%s parece usar EEVEE (precisa de OpenGL; o pod so suporta Cycles)' % os.path.basename(f))
    return refs, unresolved, notes


def run_pack_blends(blender, pairs):
    if not pairs: return []
    cmd = (['nice', '-n', '10'] if shutil.which('nice') else []) + [blender, '-b', '--factory-startup', '-P', os.path.join(HERE, 'pod', 'pack_blends.py'), '--']
    for a, b in pairs: cmd += [a, b]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    reps = []
    for line in r.stdout.splitlines():
        if line.startswith('PACKREPORT:'): reps.append(json.loads(line.split(':', 1)[1]))
    return reps


def build(project, out_dir=None, script=None, blender=None, with_blends=True, strict=False, pipeline_blender=None, log=print):
    root = os.path.abspath(project).rstrip('/')
    pipe = os.path.abspath(pipeline_blender or PIPELINE_BLENDER)
    slug = os.path.basename(root)
    out_dir = out_dir or os.path.join(HERE, 'runs', slug)
    os.makedirs(out_dir, exist_ok=True)
    script_rel = find_script(root, script)
    tl, shots = read_timeline(root)
    blender = blender or os.environ.get('BLENDER_BIN') or DEFAULT_BLENDER

    # arquivos do projeto que entram
    include = {}   # relpath (dentro do projeto) -> abs
    def add(rel, absp):
        rel = _posix(rel).lstrip('/')
        if os.path.isfile(absp): include[rel] = absp
    add('timeline.json', os.path.join(root, 'timeline.json'))
    bdir = os.path.join(root, 'blender')
    for f in sorted(os.listdir(bdir)):
        if f.endswith('.py'): add('blender/' + f, os.path.join(bdir, f))
    py_files = [include[k] for k in include if k.endswith('.py')] + [os.path.join(pipe, f) for f in sorted(os.listdir(pipe)) if f.endswith('.py')]
    refs, unresolved, notes = scan_python(py_files, root, pipe)
    missing_refs, ref_files = [], []
    def add_tree(rel):
        rel = _posix(rel).lstrip('/')
        absd = os.path.join(root, rel)
        if os.path.isdir(absd):
            for dp, dn, fn in os.walk(absd):
                dn[:] = [d for d in dn if d not in SKIP_DIRS]
                for fnm in sorted(fn):
                    ap = os.path.join(dp, fnm); add(_posix(os.path.relpath(ap, root)), ap)
            return True
        if os.path.isfile(absd): add(rel, absd); return True
        return False
    if os.path.isdir(os.path.join(root, 'assets')): add_tree('assets')
    for rel in sorted(refs):
        rel = _posix(rel).lstrip('/')
        if rel in ('', '.', '..') or rel.startswith('../'):
            continue
        top = rel.split('/')[0]
        if top in ('frames', 'blender', 'qa', 'audio') and not rel.startswith('assets'):
            continue   # saidas/geradas pelo proprio script
        if rel in include: continue
        if not add_tree(rel): missing_refs.append(rel)
        else: ref_files.append(rel)

    # .blend (copias empacotadas)
    tmp = tempfile.mkdtemp(prefix='pack_', dir=out_dir)
    blends, blend_reports = {}, []
    sdir = os.path.join(bdir, 'scenes')
    if with_blends and os.path.isdir(sdir):
        bl = sorted(f for f in os.listdir(sdir) if f.endswith('.blend'))
        if bl and os.path.isfile(blender):
            pairs = [(os.path.join(sdir, f), os.path.join(tmp, 'blends', f)) for f in bl]
            blend_reports = run_pack_blends(blender, pairs)
            for r in blend_reports:
                if r.get('ok'):
                    shot = os.path.basename(r['src'])[:-6]
                    rel = 'blender/scenes/' + os.path.basename(r['src'])
                    include[rel] = r['dst']; blends[shot] = rel
        elif bl:
            log('AVISO: Blender local nao encontrado (%s); .blend nao empacotados' % blender)
    ext = [dict(file=r['src'], external=r['external'], missing=r['missing']) for r in blend_reports if r['external'] or r['missing']]
    shot_ids = {s['id'] for s in shots}
    blend_mismatch = sorted(set(blends) - shot_ids)

    job = dict(
        version=1, slug=slug, created=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        orig_root=root, orig_pipeline_blender=pipe,
        mode='script', script=dict(path=script_rel, extra_args=[]),
        shots=shots, fps=tl.get('fps', 30), frames_dir='frames', frame_prefix='f_', frame_digits=4,
        blends=blends, blend_profile=BLEND_PROFILE,
        blender=dict(version=BLENDER_VERSION, url=BLENDER_URL, sha256=BLENDER_SHA256),
        warnings=dict(unresolved_absolute_paths=unresolved, missing_asset_refs=missing_refs,
                      blend_external_paths=ext, notes=notes),
    )
    problems = []
    if unresolved: problems.append('caminhos absolutos fora do projeto/pipeline nos scripts: %s' % [u['path'] for u in unresolved][:5])
    if missing_refs: problems.append('assets referenciados nao encontrados: %s' % missing_refs[:5])
    if ext: problems.append('.blend com texturas externas/ausentes: %s' % [e['file'] for e in ext][:3])
    for p in problems: log('AVISO: ' + p)
    if strict and problems: raise SystemExit('--strict: ' + '; '.join(problems))

    manifest_files = {k: dict(size=os.path.getsize(v)) for k, v in sorted(include.items())}
    job['files'] = manifest_files
    tar_path = os.path.join(out_dir, slug + '-pack.tar.gz')
    with tarfile.open(tar_path + '.tmp', 'w:gz', compresslevel=6) as tf:
        def addb(name, data, mode=0o644):
            ti = tarfile.TarInfo(name); ti.size = len(data); ti.mtime = int(time.time()); ti.mode = mode
            tf.addfile(ti, io.BytesIO(data))
        addb('job.json', json.dumps(job, indent=1, ensure_ascii=False).encode())
        for f in sorted(os.listdir(os.path.join(HERE, 'pod'))):
            if f in ('pack_blends.py', '__pycache__'): continue
            ap = os.path.join(HERE, 'pod', f)
            if os.path.isfile(ap): tf.add(ap, arcname='pod/' + f, filter=lambda ti: (setattr(ti, 'mode', 0o755 if ti.name.endswith('.sh') else 0o644) or ti))
        for f in sorted(os.listdir(pipe)):
            if f.endswith('.py'): tf.add(os.path.join(pipe, f), arcname='pipeline/blender/' + f)
        for rel, ap in sorted(include.items()): tf.add(ap, arcname='project/' + rel)
    os.replace(tar_path + '.tmp', tar_path)
    shutil.rmtree(tmp, ignore_errors=True)
    info = dict(tarball=tar_path, bytes=os.path.getsize(tar_path), sha256=sha256(tar_path), slug=slug, shots=len(shots),
                frames=sum(s['frames'] for s in shots), files=len(include), blends=sorted(blends), problems=problems, job=job)
    with open(os.path.join(out_dir, slug + '-pack.report.json'), 'w') as f: json.dump({k: v for k, v in info.items() if k != 'job'}, f, indent=1)
    return info


def verify(tarball, blender=None, shot=None, frame=1, res='180x320', samples=2, mode='script', log=print, threads=1):
    """Desempacota num diretorio temporario e renderiza 1 frame com o Blender local (CPU, prioridade baixa)."""
    blender = blender or os.environ.get('BLENDER_BIN') or DEFAULT_BLENDER
    d = tempfile.mkdtemp(prefix='packverify_')
    try:
        with tarfile.open(tarball) as tf:
            tf.extractall(d, filter='data')
        job = json.load(open(os.path.join(d, 'job.json')))
        if shot is None:
            shot = min(job['shots'], key=lambda s: s['frames'])['id']
        cmd = (['nice', '-n', '19'] if shutil.which('nice') else []) + [
               blender, '-b', '--factory-startup', '-P', os.path.join(d, 'pod', 'blender_runner.py'), '--',
               '--root', d, '--shot', shot, '--range', str(frame), str(frame), '--samples', str(samples), '--res', res,
               '--device', 'cpu', '--threads', str(threads), '--mode', mode]
        log('verificando: render de %s frame %d (%s, %d amostras, modo %s) em %s' % (shot, frame, res, samples, mode, d))
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        out = os.path.join(d, 'project', job['frames_dir'], shot, '%s%0*d.png' % (job['frame_prefix'], job['frame_digits'], frame))
        ok = os.path.isfile(out) and os.path.getsize(out) > 1500 and r.returncode == 0 and 'Traceback' not in r.stdout + r.stderr
        runner_lines = [l for l in r.stdout.splitlines() if l.startswith('RUNNER:')]
        res_info = dict(ok=ok, shot=shot, frame=frame, seconds=round(time.time() - t0, 1), output=out if ok else None,
                        size=os.path.getsize(out) if os.path.isfile(out) else 0, runner=runner_lines[-4:], returncode=r.returncode,
                        tail=(r.stdout + r.stderr)[-1500:] if not ok else '')
        if ok:  # copia o frame de prova para fora do temp
            keep = os.path.join(os.path.dirname(tarball), 'verify_%s_%04d.png' % (shot, frame)); shutil.copy(out, keep); res_info['kept'] = keep
        return res_info
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project')
    ap.add_argument('--out', help='pasta de saida (padrao: runpod/runs/<slug>/)')
    ap.add_argument('--script', help='script de cenas relativo ao projeto (padrao: blender/*_3d.py)')
    ap.add_argument('--blender', help='Blender local (padrao: %s)' % DEFAULT_BLENDER)
    ap.add_argument('--no-blends', action='store_true', help='nao inclui os .blend de blender/scenes/')
    ap.add_argument('--strict', action='store_true', help='falha se houver caminho absoluto/asset nao resolvido')
    ap.add_argument('--verify', nargs='?', const='auto', metavar='SHOT:FRAME', help='depois de empacotar, desempacota num temp e renderiza 1 frame de teste com o Blender local')
    ap.add_argument('--verify-mode', default='script', choices=['script', 'blend'])
    a = ap.parse_args(argv)
    info = build(a.project, a.out, a.script, a.blender, not a.no_blends, a.strict)
    print('pacote: %s (%.1f MB) sha256=%s' % (info['tarball'], info['bytes'] / 1e6, info['sha256'][:16]))
    print('shots=%d frames=%d arquivos=%d blends=%s' % (info['shots'], info['frames'], info['files'], ','.join(info['blends']) or '-'))
    if a.verify:
        shot, frame = (None, 1)
        if a.verify != 'auto':
            s, _, f = a.verify.partition(':'); shot, frame = s or None, int(f or 1)
        v = verify(info['tarball'], a.blender, shot, frame, mode=a.verify_mode)
        print('verificacao:', json.dumps({k: v[k] for k in ('ok', 'shot', 'frame', 'seconds', 'size', 'runner')}, ensure_ascii=False))
        if not v['ok']:
            print(v['tail']); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
