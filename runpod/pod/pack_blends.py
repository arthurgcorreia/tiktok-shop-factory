"""Roda DENTRO do Blender local (so leitura dos originais): blender -b -P pack_blends.py -- in1.blend out1.blend [in2 out2 ...]
Abre cada .blend, empacota texturas externas (file.pack_all), confere caminhos absolutos que sobraram e salva a COPIA em out.
Nunca grava sobre o original. Imprime linhas PACKREPORT: <json>."""
import bpy, sys, os, json
args = sys.argv[sys.argv.index('--') + 1:]
for i in range(0, len(args), 2):
    src, dst = args[i], args[i + 1]
    rep = dict(src=src, dst=dst, ok=False, external=[], packed=0, missing=[])
    try:
        bpy.ops.wm.open_mainfile(filepath=src)
        for im in bpy.data.images:
            if im.source == 'FILE' and im.filepath and not im.packed_file:
                p = bpy.path.abspath(im.filepath)
                if not os.path.exists(p): rep['missing'].append(p)
        try: bpy.ops.file.pack_all()
        except Exception as e: rep['pack_error'] = str(e)[:200]
        rep['packed'] = sum(1 for im in bpy.data.images if im.packed_file)
        for im in bpy.data.images:
            if im.source == 'FILE' and im.filepath and not im.packed_file and im.name not in ('Render Result', 'Viewer Node'):
                rep['external'].append(im.filepath)
        for lib in bpy.data.libraries: rep['external'].append(lib.filepath)
        for snd in bpy.data.sounds:
            if snd.filepath and not snd.packed_file: rep['external'].append(snd.filepath)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True, compress=True)
        rep['ok'] = True
    except Exception as e:
        rep['error'] = str(e)[:300]
    print('PACKREPORT:', json.dumps(rep), flush=True)
