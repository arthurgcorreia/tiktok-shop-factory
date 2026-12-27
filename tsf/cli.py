"""CLI único: factory <comando>. Rode 'factory -h' ou veja README.md."""
import argparse, json, os, sys, traceback

from tsf import config as C, util as U
from tsf.util import STAGES, WAITING, Project, StageError, StageWaiting, log

# Modo 2D OPCIONAL (secundário). O padrão é o 3D (STAGES). Só entra com --format 2d.
STAGES_2D = ["analyze", "blueprint", "research", "script", "voice", "scenes2d", "render2d", "sfx", "mix", "qa", "deliver"]
ALL_STAGES = STAGES + ["scenes2d", "render2d"]


def _stage_fn(name):
    from tsf import produce, post, twod
    return {"scenes2d": twod.scenes2d, "render2d": twod.render2d, "blueprint": produce.blueprint, "research": produce.research, "script": produce.script, "voice": produce.voice, "blender": produce.blender,
            "render": produce.render, "compose": post.compose, "sfx": post.sfx, "mix": post.mix, "qa": post.qa, "deliver": post.deliver}[name]


def run_stage(P, name, dry=False, **kw):
    log("── %s [%s]%s" % (name, P.slug, " (dry-run)" if dry else ""))
    try:
        res = _stage_fn(name)(P, dry=dry, **kw)
    except StageWaiting as e:
        P.set_stage(name, "waiting_agent", message=str(e)); log(str(e), kind="wait"); raise
    except Exception as e:
        P.set_stage(name, "failed", message=str(e)[:2000]); raise
    P.set_stage(name, "dry_run" if dry else "done")
    return res


def cmd_run(a):
    dry = a.dry_run
    target = a.target
    is_link = bool(target) and (target.startswith("http") or "tiktok.com" in target)
    slug = a.slug
    qitem = None
    if a.next:
        from tsf import queue as Q
        qitem = Q.claim()
        if not qitem: log("fila vazia (nada 'pending')"); return 0
        log("peguei da fila: %s %s" % (qitem["id"], qitem["link"]), kind="ok")
        target, is_link, slug = qitem["link"], True, qitem.get("slug") or slug
    if not is_link and not a.from_analysis and target:
        slug = target
    original = bool(getattr(a, "original", False))
    if original:
        if a.next:
            raise StageError("--original não combina com --next (a fila traz link de referência)")
        if is_link:
            raise StageError("vídeo original não usa link; passe só --slug")
        if not slug:
            raise StageError("vídeo original pede --slug")
    P = Project(slug) if slug else None
    try:
        if P is None or not P.exists or P.stage_status("analyze") not in ("done", "dry_run") or a.force:
            if original:
                from tsf.analyze import analyze_original
                slug, _ = analyze_original(slug=slug, dry=dry)
            else:
                from tsf.analyze import analyze
                slug, _ = analyze(link=target if is_link else None, from_dir=a.from_analysis, dry=dry, slug=slug)
            P = Project(slug); P.set_stage("analyze", "dry_run" if dry else "done")
            if qitem:
                from tsf import queue as Q; Q.set_slug(qitem["id"], slug)
        fmt = a.format or P.state().get("format") or "3d"
        if not a.format:
            bp = U.read_json(P.contract("reference-blueprint.json"), {}) or {}
            observed = str(bp.get("formatObserved") or "").strip().lower()
            if observed == "2d" and bp.get("status") == "ready":
                fmt = "2d"
        if fmt == "2d":
            st = P.state(); st["format"] = "2d"; U.write_json(P.state_path, st)
            log("modo 2D: só quando pedido ou quando a referência é 2D; o padrão de produção é o 3D", kind="warn")
        else:
            st = P.state(); st["format"] = "3d"; U.write_json(P.state_path, st)
        stages = STAGES_2D if fmt == "2d" else STAGES
        if a.from_stage and a.from_stage not in stages: raise StageError("--from %s não existe no formato %s" % (a.from_stage, fmt))
        if a.until and a.until not in stages: raise StageError("--until %s não existe no formato %s" % (a.until, fmt))
        start = stages.index(a.from_stage) if a.from_stage else 1
        for name in stages[start:]:
            if a.until and stages.index(name) > stages.index(a.until): break
            st = P.stage_status(name)
            if st == "done" and not a.force and not a.from_stage: log("── %s já feito (use --from %s para refazer)" % (name, name)); continue
            try:
                run_stage(P, name, dry=dry)
            except StageWaiting:
                if dry: log("dry-run segue mesmo assim (estágio de agente)", kind="warn"); continue
                log("PAUSADO em '%s'. Depois de preencher, rode de novo: factory run %s" % (name, P.slug), kind="wait")
                return WAITING
            except StageError as e:
                if dry: log("dry-run: %s" % e, kind="warn"); continue
                raise
        if qitem and not dry:
            from tsf import queue as Q; Q.finish(qitem["id"], slug=P.slug, note="entregue")
        log("FIM: %s" % (os.path.relpath(P.p("app"), C.REPO) if not dry else "dry-run completo de %s" % P.slug), kind="ok")
        return 0
    except Exception as e:
        if qitem and not dry:
            from tsf import queue as Q; Q.finish(qitem["id"], failed=True, note=str(e)[:300], slug=slug)
        raise


def cmd_analyze(a):
    if getattr(a, "original", False):
        from tsf.analyze import analyze_original
        slug, s = analyze_original(slug=a.slug, dry=a.dry_run)
    else:
        from tsf.analyze import analyze
        slug, s = analyze(link=a.link, from_dir=a.from_analysis, dry=a.dry_run, slug=a.slug)
    Project(slug).set_stage("analyze", "dry_run" if a.dry_run else "done")
    print(json.dumps(dict(slug=slug, **{k: s[k] for k in ("durationS", "cutCount", "avgShotS", "wordCount", "productFirstMentionPct")}), ensure_ascii=False))
    return 0


def cmd_stage(a):
    P = Project(a.slug)
    if not P.exists: raise StageError("projeto não existe: %s (rode 'factory analyze <link>' ou 'factory run <link>')" % P.root)
    if a.cmd == "voice" and getattr(a, "guide", False):
        from tsf import produce
        produce.voice(P, guide=True)
        return 0
    kw = {}
    if a.cmd == "render":
        kw = dict(test=a.test, backend=a.backend, only=a.shots)
    if a.cmd == "deliver" and a.to: kw = dict(to=a.to)
    try:
        run_stage(P, a.cmd, dry=a.dry_run, **kw)
    except StageWaiting:
        return WAITING
    return 0


def cmd_voices(a):
    from tsf import voices as V
    if a.json:
        print(json.dumps(dict(narrator=V.NARRATOR, cast=list(V.SECONDARY_CAST.values()), rejectedIds=sorted(V.REJECTED_VOICE_IDS), rejectedNames=V.REJECTED_VOICE_LABELS), ensure_ascii=False, indent=2))
    else:
        print(V.format_catalog_table())
    return 0


def cmd_status(a):
    slugs = [a.slug] if a.slug else U.list_projects()
    for s in slugs:
        P = Project(s); st = P.state().get("stages", {})
        print("\n%s  (%s)" % (s, os.path.relpath(P.root, C.REPO)))
        nxt = None
        for name in (STAGES_2D if P.state().get("format") == "2d" else STAGES):
            x = st.get(name, {}); status = x.get("status", "pending")
            if nxt is None and status not in ("done",): nxt = name
            print("  %-8s %-14s %s" % (name, status, (x.get("message") or "")[:150]))
        print("  próximo: %s" % (("factory %s %s" % (nxt, s)) if nxt else "nada (entregue)"))
    if not slugs: print("nenhum projeto em " + C.work_dir())
    return 0


def cmd_queue(a):
    from tsf import queue as Q
    if a.qcmd == "add":
        it = Q.add(a.link, slug=a.slug, priority=a.priority, note=a.note or ""); print(json.dumps(it, ensure_ascii=False, indent=1))
    elif a.qcmd == "list":
        for it in Q.list_items(a.status):
            print("%s  %-11s p%-2d %-28s %s %s" % (it["id"], it["status"], it.get("priority", 0), (it.get("slug") or "-")[:28], it["link"],
                                                  ("[" + it["claimedBy"] + "]") if it.get("claimedBy") and it["status"] == "in_progress" else ""))
    elif a.qcmd == "claim":
        it = Q.claim(worker=a.worker, item_id=a.id)
        print(json.dumps(it, ensure_ascii=False, indent=1) if it else "null")
        return 0 if it else 4
    elif a.qcmd in ("done", "fail"):
        print(json.dumps(Q.finish(a.id, failed=a.qcmd == "fail", note=a.note or "", slug=a.slug, worker=a.worker), ensure_ascii=False, indent=1))
    elif a.qcmd == "release":
        print(json.dumps(Q.release(a.id, worker=a.worker), ensure_ascii=False, indent=1))
    elif a.qcmd == "heartbeat":
        it = Q.heartbeat(a.id, worker=a.worker)
        if it is None: print("fila local: heartbeat não é necessário (sem reserva por tempo)"); return 0
        print(json.dumps(it, ensure_ascii=False, indent=1))
    elif a.qcmd == "agents":
        for ag in Q.agents():
            cur = ag.get("currentItem") or {}
            print("%-12s %-7s última batida: %s  item: %s" % (ag["id"], "online" if ag.get("online") else "offline", ag.get("lastHeartbeat") or "-", cur.get("id") or "-"))
        if Q.backend_name() == "local": print("fila local: sem agentes remotos")
    elif a.qcmd == "backend":
        print(Q.backend_name())
    return 0


def cmd_config(a):
    cfg = C.load()
    extra = dict(_detectado=dict(blender=C.detect_blender(), ffmpeg=C.detect_tool("ffmpeg"), ffprobe=C.detect_tool("ffprobe"),
                                 node=C.detect_tool("node"), python_audio=C.python_audio(), work_dir=C.work_dir(), queue_dir=C.queue_dir()))
    print(json.dumps(dict(cfg, **extra), ensure_ascii=False, indent=1)); return 0


def build_parser():
    ap = argparse.ArgumentParser(prog="factory", description="TikTok Shop Factory: link do TikTok -> vídeo que replica a referência (3D padrão; 2D só se pedido ou se a referência for 2D).")
    ap.add_argument("--config", help="caminho do factory.config.yaml (padrão: raiz do repo)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="fluxo completo (retomável): analyze -> ... -> deliver")
    r.add_argument("target", nargs="?", help="link do TikTok ou slug de um projeto existente")
    r.add_argument("--slug"); r.add_argument("--from-analysis", help="usar análise existente (pasta com metadata.json/transcript.json)")
    r.add_argument("--from", dest="from_stage", choices=ALL_STAGES[1:], help="recomeçar a partir deste estágio")
    r.add_argument("--until", choices=ALL_STAGES, help="parar depois deste estágio")
    r.add_argument("--format", choices=["3d", "2d"], help="3d = padrão (Blender). 2d = só quando pedido (HyperFrames, replicando a referência)")
    r.add_argument("--next", action="store_true", help="pegar o próximo item da fila (claim) e rodar")
    r.add_argument("--force", action="store_true"); r.add_argument("--dry-run", action="store_true", help="não baixa, não gasta API, não renderiza")
    r.add_argument("--original", action="store_true", help="vídeo original sem referência (pede --slug; padrão 3D)")
    r.set_defaults(fn=cmd_run)
    p3 = sub.add_parser("3d", help="atalho universal /3d: vídeo 3D (padrão de produção)")
    p3.add_argument("target", nargs="?", help="link do TikTok ou slug")
    p3.add_argument("--slug"); p3.add_argument("--from-analysis"); p3.add_argument("--from", dest="from_stage", choices=ALL_STAGES[1:])
    p3.add_argument("--until", choices=ALL_STAGES); p3.add_argument("--next", action="store_true")
    p3.add_argument("--force", action="store_true"); p3.add_argument("--dry-run", action="store_true")
    p3.add_argument("--original", action="store_true", help="vídeo original sem referência (pede --slug)")
    p3.set_defaults(fn=cmd_run, format="3d")
    p2 = sub.add_parser("2d", help="atalho universal /2d: vídeo 2D só quando pedido, replicando a referência")
    p2.add_argument("target", nargs="?", help="link do TikTok ou slug")
    p2.add_argument("--slug"); p2.add_argument("--from-analysis"); p2.add_argument("--from", dest="from_stage", choices=ALL_STAGES[1:])
    p2.add_argument("--until", choices=ALL_STAGES); p2.add_argument("--next", action="store_true")
    p2.add_argument("--force", action="store_true"); p2.add_argument("--dry-run", action="store_true")
    p2.add_argument("--original", action="store_true", help="vídeo original 2D sem referência (só quando o 2D foi pedido)")
    p2.set_defaults(fn=cmd_run, format="2d")
    an = sub.add_parser("analyze", help="baixar e analisar a referência")
    an.add_argument("link", nargs="?"); an.add_argument("--slug"); an.add_argument("--from-analysis"); an.add_argument("--dry-run", action="store_true")
    an.add_argument("--original", action="store_true", help="abre projeto original sem baixar referência (pede --slug)")
    an.set_defaults(fn=cmd_analyze)
    for name, h in (("blueprint", "contrato reference-blueprint.json: análise cena a cena da referência (agente)"),
                    ("research", "contrato research.json (agente)"), ("script", "contrato script.json (agente)"), ("voice", "ElevenLabs eleven_v4 (elenco da referência)"),
                    ("blender", "timeline/overlay + esqueleto das cenas (agente modela)"), ("render", "RunPod GPU econômica, RTX 3070 e outras baratas (padrão desde 18/12/2026); Blender local-cpu = fallback"),
                    ("scenes2d", "[2D opcional] contrato scenes2d.json -> projeto HyperFrames com peças validadas"), ("render2d", "[2D opcional] render HyperFrames 1080x1920 30 fps local"),
                    ("compose", "frames + overlay -> vídeo sem áudio"), ("sfx", "SFX v3 + mix -14 LUFS"), ("mix", "mux + web + capa"),
                    ("qa", "deliverable + audio-qa + validador"), ("deliver", "pacote do app")):
        s = sub.add_parser(name, help=h); s.add_argument("slug"); s.add_argument("--dry-run", action="store_true")
        if name == "render":
            s.add_argument("--test", help="SHOT:FRAME, ex.: s01:20 (renderiza 1 frame em qa/test/)")
            s.add_argument("--backend", choices=["auto", "local-cpu", "local-gpu", "runpod"], help="padrão runpod (GPU econômica, RTX 3070 e outras baratas) desde 18/12/2026, com fallback local-cpu; auto = runpod se houver RUNPOD_API_KEY; local-cpu = Blender local (Antigravity)")
            s.add_argument("--shots", help="só estes shots: s03,s05")
        if name == "voice":
            s.add_argument("--guide", action="store_true", help="imprime o guia separado por personagem/voz para gerar no ElevenLabs Web sem chamar a API")
        if name == "deliver": s.add_argument("--to", help="pasta de assets do app (sobrescreve paths.app_export_dir)")
        s.set_defaults(fn=cmd_stage)
    vs = sub.add_parser("voices", help="catálogo curado de vozes pt-BR (narrador Will + elenco secundário + rejeitadas)")
    vs.add_argument("--json", action="store_true", help="saída em JSON")
    vs.set_defaults(fn=cmd_voices)
    st = sub.add_parser("status", help="estado dos projetos"); st.add_argument("slug", nargs="?"); st.set_defaults(fn=cmd_status)
    q = sub.add_parser("queue", help="fila compartilhada"); qs = q.add_subparsers(dest="qcmd", required=True)
    x = qs.add_parser("add"); x.add_argument("link"); x.add_argument("--slug"); x.add_argument("--priority", type=int, default=0); x.add_argument("--note")
    x = qs.add_parser("list"); x.add_argument("--status", choices=["pending", "in_progress", "done", "failed"])
    x = qs.add_parser("claim"); x.add_argument("--worker"); x.add_argument("--id")
    for n in ("done", "fail"):
        x = qs.add_parser(n); x.add_argument("id"); x.add_argument("--note"); x.add_argument("--slug"); x.add_argument("--worker")
    x = qs.add_parser("release"); x.add_argument("id"); x.add_argument("--worker")
    x = qs.add_parser("heartbeat", help="fila remota: renova a reserva do item e marca o agente online"); x.add_argument("id"); x.add_argument("--worker")
    qs.add_parser("agents", help="fila remota: agentes online/offline")
    qs.add_parser("backend", help="mostra 'remote' ou 'local'")
    q.set_defaults(fn=cmd_queue)
    d = sub.add_parser("doctor", help="checar dependências"); d.add_argument("--json", action="store_true"); d.add_argument("--fast", action="store_true", help="não abre o Blender para ler a versão")
    d.set_defaults(fn=lambda a: __import__("tsf.doctor", fromlist=["main"]).main(a.json, a.fast))
    c = sub.add_parser("config", help="mostrar configuração resolvida"); c.set_defaults(fn=cmd_config)
    ins = sub.add_parser("insights", help="retenção por vídeo (API Business ou curva do Studio)")
    iss = ins.add_subparsers(dest="icmd", required=True)
    auth = iss.add_parser("auth", help="imprime a URL de autorização ou troca o code por tokens (não grava segredo no git)")
    auth.add_argument("--code", help="auth_code de volta do redirect (vale 10 min)")
    auth.add_argument("--redirect-uri", help="sobrescreve TIKTOK_REDIRECT_URI")
    auth.add_argument("--out", help="grava o refresh token FORA do repositório")
    daily = iss.add_parser("daily", help="job diário: casa posts, grava snapshot, sai 0 se faltam credenciais")
    daily.add_argument("--as-of"); daily.add_argument("--app-json"); daily.add_argument("--no-app", action="store_true"); daily.add_argument("--refresh", action="store_true")
    back = iss.add_parser("backfill", help="todas as entregas, inclusive as já postadas; sem API, relê analytics/")
    back.add_argument("--as-of"); back.add_argument("--app-json"); back.add_argument("--no-app", action="store_true"); back.add_argument("--refresh", action="store_true")
    imp = iss.add_parser("import", help="importa curva JSON/CSV do Studio e gera insights")
    imp.add_argument("file"); imp.add_argument("--as-of"); imp.add_argument("--app-json"); imp.add_argument("--no-app", action="store_true")
    imp.add_argument("--slug", help="slug único quando o CSV não tem a coluna")
    imp.add_argument("--as", dest="slot", choices=["auto", "48h", "7d"], default="auto")
    iss.add_parser("status", help="mostra analytics/STATUS.md")
    ins.set_defaults(fn=lambda a: __import__("tools.tiktok_insights.job", fromlist=["run_cli"]).run_cli(a))
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.config: os.environ["TSF_CONFIG"] = a.config
    C.load(reload=True)
    try:
        return a.fn(a) or 0
    except StageError as e:
        log(str(e), kind="err"); return 1
    except KeyboardInterrupt:
        log("interrompido", kind="err"); return 130
    except Exception:
        traceback.print_exc(); return 1
