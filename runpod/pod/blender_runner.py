"""Executa DENTRO do Blender (pod ou teste local): blender -b -P blender_runner.py -- <opcoes>

Renderiza um trecho (shot + intervalo de frames) de um pacote criado por pack_project.py:
  * modo "script": roda o script de cenas do projeto SEM modificá-lo. Os caminhos absolutos do
    computador de origem (ROOT do projeto e pasta blender/ do pipeline) são trocados em memória
    pelos caminhos do pacote desempacotado;
  * modo "blend": abre o .blend empacotado e aplica o perfil de render do job.json.
Em ambos, um handler render_init (persistente) liga OptiX/CUDA em todas as GPUs e o denoiser
OptiX/OIDN no momento exato do render, porque o script do projeto força CPU e
read_factory_settings() apaga as preferências do Cycles.

Linhas de log com prefixo "RUNNER:" são lidas pelo pod_bootstrap.sh.
"""
import bpy, sys, os, json, time
from bpy.app.handlers import persistent


def log(*a):
    print('RUNNER:', *a, flush=True)


def parse(argv):
    o = dict(job=None, root=None, shot=None, a=None, b=None, samples=None, res=None, device='auto',
             denoiser='auto', threads=None, persist=False, mode=None, dry=False)
    i = 0
    while i < len(argv):
        k = argv[i]
        if k == '--job': o['job'] = argv[i + 1]; i += 2
        elif k == '--root': o['root'] = argv[i + 1]; i += 2
        elif k == '--shot': o['shot'] = argv[i + 1]; i += 2
        elif k == '--range': o['a'], o['b'] = int(argv[i + 1]), int(argv[i + 2]); i += 3
        elif k == '--samples': o['samples'] = int(argv[i + 1]); i += 2
        elif k == '--res': o['res'] = argv[i + 1]; i += 2
        elif k == '--device': o['device'] = argv[i + 1]; i += 2
        elif k == '--denoiser': o['denoiser'] = argv[i + 1]; i += 2
        elif k == '--threads': o['threads'] = int(argv[i + 1]); i += 2
        elif k == '--mode': o['mode'] = argv[i + 1]; i += 2
        elif k == '--persist': o['persist'] = True; i += 1
        elif k == '--probe': o['dry'] = True; i += 1
        else: raise SystemExit('RUNNER: opcao desconhecida ' + k)
    return o


OPT = parse(sys.argv[sys.argv.index('--') + 1:])
STATE = dict(device='CPU', denoiser='OPENIMAGEDENOISE', gpus=[])


def setup_devices(scene):
    """Liga todas as GPUs do melhor tipo (OptiX > CUDA) e escolhe o denoiser."""
    want = OPT['device']
    order = {'auto': ['OPTIX', 'CUDA'], 'optix': ['OPTIX', 'CUDA'], 'cuda': ['CUDA'], 'cpu': []}.get(want, ['OPTIX', 'CUDA'])
    c = scene.cycles
    chosen, gpus = None, []
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except Exception as e:  # addon indisponivel
        log('aviso: addon cycles indisponivel:', e); prefs = None
    if prefs is not None:
        for t in order:
            try:
                prefs.compute_device_type = t
                prefs.refresh_devices()
                gpus = [d for d in prefs.devices if d.type == t]
            except Exception as e:
                log('tipo', t, 'indisponivel:', str(e)[:120]); gpus = []
            if gpus:
                chosen = t
                break
        if chosen:
            for d in prefs.devices:
                d.use = (d.type == chosen)
        else:
            try: prefs.compute_device_type = 'NONE'
            except Exception: pass
    if chosen:
        c.device = 'GPU'
    else:
        c.device = 'CPU'
    c.use_denoising = True
    den = OPT['denoiser']
    if den == 'auto':
        den = 'optix' if chosen == 'OPTIX' else 'oidn'
    if den == 'optix' and chosen != 'OPTIX':
        log('aviso: denoiser OptiX pedido mas OptiX indisponivel; usando OIDN'); den = 'oidn'
    c.denoiser = 'OPTIX' if den == 'optix' else 'OPENIMAGEDENOISE'
    if hasattr(c, 'denoising_use_gpu'):
        try: c.denoising_use_gpu = bool(chosen)
        except Exception: pass
    STATE.update(device=chosen or 'CPU', denoiser=c.denoiser, gpus=[d.name for d in gpus])


@persistent
def on_render_init(*args):
    sc = bpy.context.scene
    setup_devices(sc)
    c = sc.cycles
    log('device=%s gpus=%s denoiser=%s samples=%s adaptive=%s res=%dx%d range=%d-%d' % (
        STATE['device'], STATE['gpus'], STATE['denoiser'], c.samples, c.use_adaptive_sampling,
        sc.render.resolution_x * sc.render.resolution_percentage // 100,
        sc.render.resolution_y * sc.render.resolution_percentage // 100, sc.frame_start, sc.frame_end))


@persistent
def on_render_complete(*args):
    log('render_complete')


def run_script_mode(job, root):
    s = job['script']
    new_root = os.path.join(root, 'project')
    new_pipe = os.path.join(root, 'pipeline', 'blender')
    path = os.path.join(new_root, s['path'].replace('\\', '/'))
    src = open(path, encoding='utf-8').read()
    for old, new in ((job['orig_root'], new_root), (job['orig_pipeline_blender'], new_pipe)):
        src = src.replace(old, new)
    argv = ['blender', '-b', '--', OPT['shot']]
    if OPT['a'] is not None: argv += ['--range', str(OPT['a']), str(OPT['b'])]
    if OPT['samples']: argv += ['--samples', str(OPT['samples'])]
    if OPT['res']: argv += ['--res', OPT['res']]
    if OPT['threads']: argv += ['--threads', str(OPT['threads'])]
    if not OPT['persist']: argv += ['--nopersist']
    argv += list(s.get('extra_args', []))
    sys.argv = argv
    log('script', path, 'argv', argv[3:])
    g = {'__name__': '__main__', '__file__': path}
    os.chdir(os.path.dirname(path))
    exec(compile(src, path, 'exec'), g)


def run_blend_mode(job, root):
    bl = job['blends'].get(OPT['shot'])
    if not bl:
        raise SystemExit('RUNNER: sem .blend para o shot ' + str(OPT['shot']))
    path = os.path.join(root, 'project', bl.replace('\\', '/'))
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    prof = job.get('blend_profile', {})
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    if OPT['samples']: c.samples = OPT['samples']
    for k, v in prof.items():
        try: setattr(c, k, v)
        except Exception as e: log('perfil ignorado', k, e)
    if OPT['res']:
        w, h = OPT['res'].split('x'); sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
    sc.render.resolution_percentage = 100
    sc.render.use_overwrite = False; sc.render.use_placeholder = False
    sc.render.use_persistent_data = bool(OPT['persist'])
    if OPT['threads']:
        sc.render.threads_mode = 'FIXED'; sc.render.threads = OPT['threads']
    if OPT['a'] is not None:
        sc.frame_start = OPT['a']; sc.frame_end = min(sc.frame_end, OPT['b'])
    outdir = os.path.join(root, 'project', 'frames', OPT['shot'])
    os.makedirs(outdir, exist_ok=True)
    sc.render.filepath = os.path.join(outdir, job.get('frame_prefix', 'f_'))
    log('blend', path, 'frames', sc.frame_start, sc.frame_end)
    bpy.ops.render.render(animation=True)


def main():
    bpy.app.handlers.render_init.append(on_render_init)
    bpy.app.handlers.render_complete.append(on_render_complete)
    if OPT['dry']:  # --probe: so lista dispositivos
        sc = bpy.context.scene; setup_devices(sc)
        log('probe device=%s gpus=%s denoiser=%s' % (STATE['device'], STATE['gpus'], STATE['denoiser']))
        return
    root = OPT['root']
    job = json.load(open(OPT['job'] or os.path.join(root, 'job.json'), encoding='utf-8'))
    mode = OPT['mode'] or job.get('mode', 'script')
    t0 = time.time()
    if mode == 'script': run_script_mode(job, root)
    else: run_blend_mode(job, root)
    log('done shot=%s range=%s-%s seconds=%.1f' % (OPT['shot'], OPT['a'], OPT['b'], time.time() - t0))


main()
