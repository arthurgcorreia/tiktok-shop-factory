"""Regra 2.0.9: biblioteca de estilos 3D Blender e etapa obrigatória de seleção com rubrica fixa."""
from __future__ import annotations

import json
import os
from typing import Any

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUTOFF_FILE = os.path.join("config", "deliveries_before_style_choice_20270102.json")
STYLES_INDEX_REL = os.path.join("library", "styles", "index.json")

REQUIRED_CRITERIA_WEIGHTS: dict[str, int] = {
    "product_fit": 25,
    "hook_strength": 20,
    "product_clarity": 15,
    "production_cost_risk": 15,
    "recent_variety": 15,
    "feedback_history": 10,
}


def load_styles_index(repo: str = REPO_ROOT) -> dict[str, Any]:
    path = os.path.join(repo, STYLES_INDEX_REL)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def is_before_209(repo: str, slug: str) -> bool:
    path = os.path.join(repo, CUTOFF_FILE)
    if not os.path.isfile(path):
        return False
    try:
        data = json.load(open(path, encoding="utf-8"))
        return slug in set(data.get("slugs") or [])
    except Exception:
        return False


def compute_weighted_score(scores: dict[str, Any], weights: dict[str, int] | None = None) -> float:
    w = weights or REQUIRED_CRITERIA_WEIGHTS
    total = 0.0
    for cid, weight in w.items():
        val = float(scores[cid])
        total += (val / 5.0) * float(weight)
    return round(total, 2)


def validate_style_library(repo: str = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    index_path = os.path.join(repo, STYLES_INDEX_REL)
    if not os.path.isfile(index_path):
        return [f"falta {STYLES_INDEX_REL}"]
    try:
        idx = load_styles_index(repo)
    except Exception as exc:
        return [f"{STYLES_INDEX_REL} inválido: {exc}"]

    rubric = idx.get("rubric") or {}
    criteria = rubric.get("criteria") or []
    weight_sum = sum(int(c.get("weight", 0)) for c in criteria if isinstance(c, dict))
    if weight_sum != 100:
        errors.append(f"rubrica em {STYLES_INDEX_REL} deve somar 100 (atual: {weight_sum})")
    ids = {c.get("id") for c in criteria if isinstance(c, dict)}
    if ids != set(REQUIRED_CRITERIA_WEIGHTS.keys()):
        errors.append(f"critérios da rubrica divergem do padrão: {sorted(ids)}")

    styles = idx.get("styles") or []
    if len(styles) < 3:
        errors.append("library/styles/index.json precisa de ao menos 3 estilos")
    seen: set[str] = set()
    for st in styles:
        sid = str(st.get("id") or "").strip()
        if not sid:
            errors.append("estilo sem id em library/styles/index.json")
            continue
        if sid in seen:
            errors.append(f"estilo duplicado: {sid}")
        seen.add(sid)
        if st.get("engine") != "blender-3d":
            errors.append(f"estilo {sid}: engine deve ser 'blender-3d' (100% 3D Blender)")
        rel_file = str(st.get("file") or "").strip()
        if not rel_file or not os.path.isfile(os.path.join(repo, rel_file)):
            errors.append(f"estilo {sid}: arquivo ausente ({rel_file})")
    return errors


def validate_style_choice(data: Any, repo: str = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["style-choice.json deve ser um objeto JSON"]

    if data.get("schemaVersion") != "1.0":
        errors.append("style-choice.json: schemaVersion deve ser '1.0'")
    if len(str(data.get("slug") or "").strip()) < 3:
        errors.append("style-choice.json: falta slug")
    if len(str(data.get("productCategory") or "").strip()) < 2:
        errors.append("style-choice.json: falta productCategory")
    if len(str(data.get("justification") or "").strip()) < 30:
        errors.append("style-choice.json: justification precisa de ao menos 30 caracteres")
    if not isinstance(data.get("recentDeliveriesChecked"), list):
        errors.append("style-choice.json: recentDeliveriesChecked deve ser uma lista")

    idx = load_styles_index(repo)
    styles_by_id = {st["id"]: st for st in (idx.get("styles") or []) if isinstance(st, dict) and st.get("id")}
    rubric = idx.get("rubric") or {}
    weights = {c["id"]: int(c["weight"]) for c in (rubric.get("criteria") or []) if isinstance(c, dict)}
    min_candidates = int(rubric.get("minCandidates") or 3)

    selected = str(data.get("selectedStyle") or "").strip()
    if selected not in styles_by_id:
        errors.append(f"style-choice.json: selectedStyle '{selected}' não existe em library/styles/index.json")

    candidates = data.get("candidates")
    if not isinstance(candidates, list) or len(candidates) < min_candidates:
        errors.append(f"style-choice.json: candidates precisa avaliar ao menos {min_candidates} estilos")
        candidates = []

    seen_candidates: set[str] = set()
    computed_scores: dict[str, float] = {}
    for i, cand in enumerate(candidates):
        if not isinstance(cand, dict):
            errors.append(f"style-choice.json: candidates[{i}] inválido")
            continue
        sid = str(cand.get("styleId") or "").strip()
        if sid not in styles_by_id:
            errors.append(f"style-choice.json: candidates[{i}].styleId '{sid}' não existe na biblioteca")
            continue
        if sid in seen_candidates:
            errors.append(f"style-choice.json: candidates[{i}].styleId '{sid}' repetido")
            continue
        seen_candidates.add(sid)
        if len(str(cand.get("notes") or "").strip()) < 10:
            errors.append(f"style-choice.json: candidates[{i}] ({sid}) precisa de notes >= 10 caracteres")
        scores = cand.get("scores")
        if not isinstance(scores, dict):
            errors.append(f"style-choice.json: candidates[{i}] ({sid}) sem objeto scores")
            continue
        missing_c = [cid for cid in weights if cid not in scores]
        extra_c = [cid for cid in scores if cid not in weights]
        if missing_c:
            errors.append(f"style-choice.json: candidates[{i}] ({sid}) faltam critérios: {', '.join(missing_c)}")
            continue
        if extra_c:
            errors.append(f"style-choice.json: candidates[{i}] ({sid}) critérios desconhecidos: {', '.join(extra_c)}")
        bad_range = False
        for cid, val in scores.items():
            if not isinstance(val, (int, float)) or isinstance(val, bool) or not (1 <= float(val) <= 5):
                errors.append(f"style-choice.json: {sid}.scores.{cid} deve estar entre 1 e 5")
                bad_range = True
        if bad_range:
            continue
        expected = compute_weighted_score(scores, weights)
        computed_scores[sid] = expected
        reported = cand.get("weightedScore")
        if not isinstance(reported, (int, float)) or isinstance(reported, bool):
            errors.append(f"style-choice.json: {sid}.weightedScore numérico obrigatório")
        elif abs(float(reported) - expected) > 0.5:
            errors.append(
                f"style-choice.json: {sid}.weightedScore ({reported}) diverge do cálculo da rubrica ({expected})"
            )

    if selected and selected not in seen_candidates:
        errors.append(f"style-choice.json: selectedStyle '{selected}' não está em candidates[]")

    if selected in computed_scores and computed_scores:
        best_score = max(computed_scores.values())
        if computed_scores[selected] + 0.01 < best_score:
            override = str(data.get("overrideReason") or "").strip()
            if len(override) < 20:
                errors.append(
                    f"style-choice.json: selectedStyle '{selected}' ({computed_scores[selected]}) "
                    f"tem nota menor que o melhor candidato ({best_score}) sem overrideReason (>= 20 chars)"
                )

    if selected in styles_by_id and styles_by_id[selected].get("status") == "needs_components":
        plan = data.get("missingComponentsPlan")
        if not isinstance(plan, list) or not any(str(x).strip() for x in plan):
            needed = ", ".join(styles_by_id[selected].get("missingComponents") or [])
            errors.append(
                f"style-choice.json: estilo '{selected}' requer componentes ({needed}) — preencha missingComponentsPlan"
            )

    pacing = data.get("pacingPlan")
    if not isinstance(pacing, dict):
        errors.append("style-choice.json: falta pacingPlan")
    else:
        smin = pacing.get("targetShotSecondsMin")
        smax = pacing.get("targetShotSecondsMax")
        sc = pacing.get("sceneChangeBeforeSeconds")
        if not isinstance(smin, (int, float)) or not isinstance(smax, (int, float)):
            errors.append("style-choice.json: pacingPlan.targetShotSecondsMin/Max numéricos obrigatórios")
        else:
            if smin <= 0 or smax < smin:
                errors.append("style-choice.json: pacingPlan min/max inválidos")
            if smax > 3.0:
                errors.append(f"style-choice.json: pacingPlan.targetShotSecondsMax ({smax}s) > 3.0s (cortes longos demais)")
        if not isinstance(sc, (int, float)) or sc <= 0 or sc > 15:
            errors.append("style-choice.json: pacingPlan.sceneChangeBeforeSeconds deve ser <= 15s")

    lighting = data.get("lightingPlan")
    if not isinstance(lighting, dict):
        errors.append("style-choice.json: falta lightingPlan")
    else:
        if not isinstance(lighting.get("threePointLighting"), bool):
            errors.append("style-choice.json: lightingPlan.threePointLighting booleano obrigatório")
        if len(str(lighting.get("notes") or "").strip()) < 10:
            errors.append("style-choice.json: lightingPlan.notes precisa de >= 10 caracteres")

    return errors


def check_delivery_style_choice(folder: str, repo: str = REPO_ROOT) -> list[str]:
    slug = os.path.basename(os.path.abspath(folder))
    path = os.path.join(folder, "contracts", "style-choice.json")
    if not os.path.isfile(path):
        return [f"{slug}: falta contracts/style-choice.json (etapa obrigatória de seleção de estilo — AGENTS.md 2.0.9)"]
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as exc:
        return [f"{slug}: contracts/style-choice.json inválido ({exc})"]
    return [f"{slug}: {e}" for e in validate_style_choice(data, repo=repo)]
