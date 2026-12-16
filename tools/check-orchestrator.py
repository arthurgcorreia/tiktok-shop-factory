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


def main():
    errors = check()
    for err in errors:
        print("FALHA " + err)
    if errors:
        print("%d falha(s) no orquestrador" % len(errors))
        return 1
    print("ok: schedules.json bate com os workflows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
