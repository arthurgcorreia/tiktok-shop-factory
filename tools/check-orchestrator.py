#!/usr/bin/env python3
"""Confere orchestrator/schedules.json contra os crons de .github/workflows.

Uso: python tools/check-orchestrator.py
Sai 1 se um cron do JSON não está no workflow, se um cron de workflow não está no JSON,
ou se um arquivo citado não existe.
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRON_RE = re.compile(r"(?m)^\s*-?\s*cron:\s*[\"']([^\"']+)[\"']")


def workflow_crons(text):
    return CRON_RE.findall(text)


def check(repo=None):
    repo = repo or REPO
    errors = []
    sched_path = os.path.join(repo, "orchestrator", "schedules.json")
    if not os.path.isfile(sched_path):
        return ["orchestrator/schedules.json ausente"]
    try:
        with open(sched_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return ["orchestrator/schedules.json inválido: %s" % exc]
    jobs = data.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        errors.append("schedules.json precisa de jobs (lista não vazia)")
        jobs = []
    declared = {}
    seen_ids = set()
    for job in jobs:
        jid = job.get("id") or "?"
        if jid in seen_ids:
            errors.append("id repetido em schedules.json: %s" % jid)
        seen_ids.add(jid)
        wf = job.get("workflow") or ""
        cron = job.get("cron") or ""
        if not wf or not cron:
            errors.append("%s sem workflow ou cron" % jid)
            continue
        path = os.path.join(repo, wf.replace("/", os.sep))
        if not os.path.isfile(path):
            errors.append("%s aponta para workflow inexistente: %s" % (jid, wf))
            continue
        with open(path, encoding="utf-8") as handle:
            body = handle.read()
        found = workflow_crons(body)
        if cron not in found:
            errors.append("%s: cron %r não está em %s (achei %s)" % (jid, cron, wf, found or "nenhum"))
        else:
            declared.setdefault(wf, set()).add(cron)
        if job.get("workflowDispatch") and "workflow_dispatch" not in body:
            errors.append("%s marca workflowDispatch mas %s não tem workflow_dispatch" % (jid, wf))
        for rel in list(job.get("reads") or []) + list(job.get("writes") or []):
            target = os.path.join(repo, rel.replace("/", os.sep))
            if not os.path.exists(target):
                errors.append("%s cita caminho inexistente: %s" % (jid, rel))
    wf_dir = os.path.join(repo, ".github", "workflows")
    if os.path.isdir(wf_dir):
        for name in sorted(os.listdir(wf_dir)):
            if not name.endswith((".yml", ".yaml")):
                continue
            rel = ".github/workflows/" + name
            with open(os.path.join(wf_dir, name), encoding="utf-8") as handle:
                body = handle.read()
            for cron in workflow_crons(body):
                if cron not in declared.get(rel, set()):
                    errors.append("%s tem cron %r ausente em orchestrator/schedules.json" % (rel, cron))
    return errors


def check_render_policy(repo=None):
    """Ordem do render 3D (18/12/2026): RunPod padrão (GPUs econômicas, RTX 3070 primeiro, desde 23/12/2026); local-cpu só fallback; 3D é o formato padrão; 2D só por flag."""
    repo = repo or REPO
    errors = []
    try:
        data = json.load(open(os.path.join(repo, "orchestrator", "schedules.json"), encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return errors  # check() já acusa
    pol = data.get("renderPolicy")
    if not isinstance(pol, dict):
        return ["schedules.json sem renderPolicy (ordem do render 3D)"]
    cfg_path = os.path.join(repo, "factory.config.yaml")
    cfg = open(cfg_path, encoding="utf-8").read() if os.path.isfile(cfg_path) else ""
    m = re.search(r"(?m)^\s{2}backend:\s*([\w-]+)", cfg)
    backend = m.group(1) if m else None
    if pol.get("default3d") != "runpod" or backend != "runpod":
        errors.append("render 3D padrão tem que ser runpod (renderPolicy=%s, factory.config.yaml=%s)" % (pol.get("default3d"), backend))
    g = re.search(r'(?m)^\s+gpus:\s*"([^"]*)"', cfg)
    gpus = [x.strip() for x in (g.group(1) if g else "").split(",") if x.strip()]
    # 23/12/2026 (Arthur, 05:25 BRT): fila econômica permanente, RTX 3070 primeiro; sem GPUs caras no fallback automático
    if not gpus or gpus[0] != "NVIDIA GeForce RTX 3070" or (pol.get("runpodGpus") or [None])[0] != "NVIDIA GeForce RTX 3070":
        errors.append("RunPod (padrão) tem que começar pela GPU econômica NVIDIA GeForce RTX 3070 (config: %s; renderPolicy: %s)" % (gpus, pol.get("runpodGpus")))
    if gpus != list(pol.get("runpodGpus") or []):
        errors.append("factory.config.yaml render.runpod.gpus difere de renderPolicy.runpodGpus (config: %s; renderPolicy: %s)" % (gpus, pol.get("runpodGpus")))
    expensive = ("4090", "4080", "5080", "5090", "A6000", "A40", "L40")
    auto = gpus + list(pol.get("runpodFallbackGpus") or [])
    try:
        sys.path.insert(0, repo)
        import importlib.util as _iu
        spec = _iu.spec_from_file_location("render_on_runpod_check", os.path.join(repo, "runpod", "render_on_runpod.py"))
        mod = _iu.module_from_spec(spec); spec.loader.exec_module(mod)
        if list(mod.DEFAULT_GPUS) != gpus:
            errors.append("runpod/render_on_runpod.py DEFAULT_GPUS difere da fila econômica da config (%s vs %s)" % (mod.DEFAULT_GPUS, gpus))
        auto += list(mod.FALLBACK_GPUS)
    except Exception as exc:  # noqa: BLE001
        errors.append("não consegui ler DEFAULT_GPUS/FALLBACK_GPUS do render_on_runpod.py: %s" % exc)
    bad = [g for g in auto if any(re.search(r"(?<![0-9A-Za-z])" + re.escape(w) + r"(?![0-9A-Za-z])", g) for w in expensive)]
    if bad:
        errors.append("GPU cara no padrão/fallback automático do RunPod: %s" % bad)
    fx = pol.get("fixed") or {}
    if fx.get("resolution") != "720x1280" or fx.get("samples") != 6 or fx.get("denoiser") != "oidn" or fx.get("existing") != "skip":
        errors.append("renderPolicy.fixed tem que ser 720x1280, 6 amostras, oidn, --existing skip")
    if (pol.get("format") or {}).get("default") != "3d":
        errors.append("formato padrão tem que ser 3d (2D só por flag)")
    agents = open(os.path.join(repo, "AGENTS.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(repo, "AGENTS.md")) else ""
    if "nunca no RunPod" not in agents.replace("**", "") or "1ª opção (padrão): RunPod GPU" not in agents:
        errors.append("AGENTS.md precisa da ordem do render (1ª opção RunPod GPU) e da regra do Antigravity (nunca no RunPod)")
    if "/3d" not in agents or "/2d" not in agents:
        errors.append("AGENTS.md precisa dos comandos universais /3d e /2d")
    try:
        import sys as _s
        _s.path.insert(0, repo)
        from tsf.cli import build_parser
        if build_parser().parse_args(["run", "x"]).format not in (None, "3d"):
            errors.append("factory run precisa ser 3D por padrão")
    except Exception as exc:  # noqa: BLE001
        errors.append("não consegui conferir o padrão do factory run: %s" % exc)
    return errors


def check_hook_policy(repo=None):
    """Gancho (18/12/2026, pedido do Arthur): seguir o padrão do que já deu certo, sem frase fixa.

    A regra de ferida emocional (16/12/2026) foi revogada; ela não pode voltar como obrigação,
    e o validador do roteiro não pode voltar a exigir painPoint, 2ª pessoa ou proibir "Como funciona".
    """
    repo = repo or REPO
    errors = []
    path = os.path.join(repo, "AGENTS.md")
    agents = open(path, encoding="utf-8").read().replace("**", "") if os.path.isfile(path) else ""
    if "padrão do que já deu certo" not in agents or "corda-pular-3d-v1" not in agents:
        errors.append("AGENTS.md precisa da orientação do gancho: seguir o padrão do que já deu certo (corda-pular-3d-v1)")
    if "duplo sentido" not in agents or "analytics/GANCHOS.md" not in agents:
        errors.append("AGENTS.md precisa do gancho com duplo sentido indireto e do registro analytics/GANCHOS.md (19/12/2026)")
    if "Eu sei que você" not in agents:
        errors.append("AGENTS.md precisa manter a proibição da abertura fixa 'Eu sei que você...'")
    if "Gancho de ferida emocional (obrigatório" in agents:
        errors.append("AGENTS.md voltou a tornar obrigatório o gancho de ferida emocional (revogado em 18/12/2026)")
    ganchos = os.path.join(repo, "analytics", "ganchos.json")
    if not os.path.isfile(ganchos):
        errors.append("falta analytics/ganchos.json (registro versionado de ganchos)")
    cpath = os.path.join(repo, "tsf", "contracts.py")
    contracts = open(cpath, encoding="utf-8").read() if os.path.isfile(cpath) else ""
    for gone in ("WOUND_HOOK_RULE_FROM =", "painPoint obrigatório", "_SECOND_PERSON =", "_AD_HOOK ="):
        if gone in contracts:
            errors.append("tsf/contracts.py voltou a fixar a abertura do gancho (%s)" % gone)
    return errors


def main():
    errors = check() + check_render_policy() + check_hook_policy()
    for err in errors:
        print("FALHA " + err)
    if errors:
        print("%d falha(s) no orquestrador" % len(errors))
        return 1
    print("ok: schedules.json bate com os workflows, a ordem do render (RunPod GPU econômica, RTX 3070 primeiro > local-cpu fallback; 3D padrão) e o gancho sem frase fixa (padrão do que já deu certo) conferem")
    return 0


if __name__ == "__main__":
    sys.exit(main())
