"""Biblioteca reutilizável de efeitos de câmera 3D para vídeos TikTok Shop (anim_camera_moves_v1).

Regra permanente desde 01/01/2027 (16:00 BRT, pedido do Arthur):
Nenhuma cena/plano pode ficar com câmera parada ou travada. Todo beat planejado em
contracts/acting-map.json deve executar um efeito de câmera intencional, suave e
sem tremor enjoativo (push-in, zoom punch, focus rack, pan/truck, órbita sutil,
drift orgânico, whip transition, dolly-out reveal ou tilt reveal).
"""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence, Tuple

VALID_CAMERA_EFFECTS = (
    "slow_push_in",
    "zoom_punch",
    "focus_rack",
    "pan_truck",
    "orbit_subtle",
    "handheld_drift",
    "whip_transition",
    "dolly_out_reveal",
    "tilt_reveal",
)

VALID_CAMERA_EASINGS = (
    "ease_in_out",
    "ease_out",
    "ease_in",
    "smoothstep",
    "cubic_out",
    "linear_gentle",
    "punch_out",
)


def _ease(u: float, easing: str) -> float:
    u = max(0.0, min(1.0, float(u)))
    if easing == "linear_gentle":
        return u
    if easing == "ease_in":
        return u * u
    if easing in ("ease_out", "cubic_out"):
        return 1.0 - (1.0 - u) ** 3
    if easing == "punch_out":
        # Abertura rápida com desaceleração macia (sem overshoot brusco)
        return 1.0 - (1.0 - u) ** 4
    if easing == "smoothstep":
        return u * u * (3.0 - 2.0 * u)
    # ease_in_out (senoidal suave)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def _lerp3(a: Sequence[float], b: Sequence[float], t: float) -> Tuple[float, float, float]:
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _ensure_track_target(cam, target_loc: Sequence[float], name: str = "CamTarget"):
    import bpy

    tgt = bpy.data.objects.get(name)
    if tgt is None:
        tgt = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(tgt)
    tgt.location = (float(target_loc[0]), float(target_loc[1]), float(target_loc[2]))

    has_track = False
    for c in cam.constraints:
        if c.type == "TRACK_TO":
            c.target = tgt
            c.track_axis = "TRACK_NEGATIVE_Z"
            c.up_axis = "UP_Y"
            has_track = True
            break
    if not has_track:
        con = cam.constraints.new(type="TRACK_TO")
        con.target = tgt
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
    return tgt


def _set_bezier_keys(obj_or_data):
    ad = getattr(obj_or_data, "animation_data", None)
    if not ad or not ad.action:
        return
    for fc in ad.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def apply_camera_move(
    cam,
    base_loc: Sequence[float],
    base_target: Sequence[float],
    effect: str = "slow_push_in",
    frame_start: int = 1,
    frame_end: int = 90,
    fps: int = 30,
    intensity: float = 1.0,
    easing: str = "ease_in_out",
    focus_target: Optional[Sequence[float]] = None,
    base_lens: Optional[float] = None,
    target_empty_name: str = "CamTarget",
):
    """Aplica um efeito de câmera suave, intencional e com easing no intervalo de frames.

    Retorna o objeto Empty de alvo (CamTarget) usado pelo TRACK_TO da câmera.
    """
    if effect not in VALID_CAMERA_EFFECTS:
        raise ValueError(f"Efeito de câmera inválido: {effect!r}. Use um de {VALID_CAMERA_EFFECTS}")
    if easing not in VALID_CAMERA_EASINGS:
        easing = "ease_in_out"

    f0 = int(frame_start)
    f1 = max(f0 + 2, int(frame_end))
    k = max(0.35, min(1.8, float(intensity)))
    bl = (float(base_loc[0]), float(base_loc[1]), float(base_loc[2]))
    bt = (float(base_target[0]), float(base_target[1]), float(base_target[2]))
    ft = (
        (float(focus_target[0]), float(focus_target[1]), float(focus_target[2]))
        if focus_target is not None
        else bt
    )
    lens0 = float(base_lens if base_lens is not None else cam.data.lens)

    tgt = _ensure_track_target(cam, bt, name=target_empty_name)

    # Vetor da câmera até o alvo
    dx, dy, dz = bt[0] - bl[0], bt[1] - bl[1], bt[2] - bl[2]
    dist = max(0.25, math.sqrt(dx * dx + dy * dy + dz * dz))
    fwd = (dx / dist, dy / dist, dz / dist)
    # Vetor lateral (direita da câmera no plano XY)
    right = (-fwd[1], fwd[0], 0.0)
    rlen = math.sqrt(right[0] ** 2 + right[1] ** 2) or 1.0
    right = (right[0] / rlen, right[1] / rlen, 0.0)

    n_samples = max(6, min(18, int((f1 - f0) / max(4, fps // 6)) + 1))

    for i in range(n_samples + 1):
        u = i / float(n_samples)
        fr = int(round(f0 + (f1 - f0) * u))
        e = _ease(u, easing)
        loc = list(bl)
        tloc = list(bt)
        lens = lens0

        if effect == "slow_push_in":
            step = dist * 0.10 * k * e
            loc = [bl[0] + fwd[0] * step, bl[1] + fwd[1] * step, bl[2] + fwd[2] * step * 0.35]
            tloc = list(_lerp3(bt, ft, e))
            lens = lens0 * (1.0 + 0.07 * k * e)

        elif effect == "zoom_punch":
            # Aproximação marcada nos primeiros 28% do plano + acomodação sutil
            p = _ease(min(1.0, u / 0.28), "punch_out")
            settle = 0.03 * k * _ease(max(0.0, (u - 0.28) / 0.72), "ease_in_out")
            step = dist * (0.11 * k * p + settle)
            loc = [bl[0] + fwd[0] * step, bl[1] + fwd[1] * step, bl[2] + fwd[2] * step * 0.3]
            tloc = list(_lerp3(bt, ft, min(1.0, p * 1.05)))
            lens = lens0 * (1.0 + 0.14 * k * p + 0.02 * k * u)

        elif effect == "focus_rack":
            # Desloca enquadramento e foco para o personagem/objeto alvo + push suave
            shift = _ease(min(1.0, u / 0.55), "ease_in_out")
            tloc = list(_lerp3(bt, ft, shift))
            lat = (ft[0] - bt[0]) * 0.38 * shift
            step = dist * 0.09 * k * e
            loc = [
                bl[0] + lat + fwd[0] * step,
                bl[1] + fwd[1] * step,
                bl[2] + (ft[2] - bt[2]) * 0.20 * shift,
            ]
            lens = lens0 * (1.0 + 0.10 * k * shift)

        elif effect == "pan_truck":
            # Travelling lateral suave + foco acompanhando
            s = (e - 0.5) * 2.0  # -1 .. +1
            amp = 0.24 * k
            loc = [bl[0] + right[0] * amp * s, bl[1] + right[1] * amp * s, bl[2] + 0.02 * math.sin(math.pi * u)]
            tloc = list(_lerp3(bt, ft, e))
            lens = lens0 * (1.0 + 0.04 * k * e)

        elif effect == "orbit_subtle":
            # Órbita elegante em torno do alvo (6 a 10 graus)
            ang = math.radians(8.5 * k) * (e - 0.35)
            rx, ry = bl[0] - bt[0], bl[1] - bt[1]
            ca, sa = math.cos(ang), math.sin(ang)
            loc = [bt[0] + rx * ca - ry * sa, bt[1] + rx * sa + ry * ca, bl[2] + 0.03 * k * math.sin(math.pi * u)]
            tloc = list(_lerp3(bt, ft, e))
            lens = lens0 * (1.0 + 0.05 * k * e)

        elif effect == "handheld_drift":
            # Respiração orgânica bem contida (nunca tremor rápido/enjoativo)
            w1 = math.sin(2.0 * math.pi * (u * 0.85))
            w2 = math.cos(2.0 * math.pi * (u * 0.55) + 0.7)
            loc = [
                bl[0] + right[0] * 0.075 * k * w1 + fwd[0] * dist * 0.05 * k * e,
                bl[1] + right[1] * 0.075 * k * w1 + fwd[1] * dist * 0.05 * k * e,
                bl[2] + 0.035 * k * w2,
            ]
            tloc = [ft[0] + 0.015 * k * w2, ft[1], ft[2] + 0.012 * k * w1]
            lens = lens0 * (1.0 + 0.04 * k * e)

        elif effect == "whip_transition":
            # Entrada ágil com deslocamento lateral que assenta no alvo + push leve no final
            p = _ease(min(1.0, u / 0.22), "punch_out")
            whip_off = (1.0 - p) * 0.55 * k
            step = dist * 0.06 * k * e
            loc = [bl[0] + right[0] * whip_off + fwd[0] * step, bl[1] + right[1] * whip_off + fwd[1] * step, bl[2]]
            tloc = list(_lerp3(bt, ft, p))
            lens = lens0 * (1.0 + 0.06 * k * e)

        elif effect == "dolly_out_reveal":
            # Começa mais fechado e abre revelando produto/ambiente
            back = dist * 0.13 * k * (1.0 - e)
            loc = [bl[0] + fwd[0] * back, bl[1] + fwd[1] * back, bl[2] + 0.03 * k * (1.0 - e)]
            tloc = list(_lerp3(bt, ft, e))
            lens = lens0 * (1.0 + 0.11 * k * (1.0 - e))

        elif effect == "tilt_reveal":
            # Movimento vertical suave subindo até o ponto focal
            dz_off = -0.22 * k * (1.0 - e)
            step = dist * 0.05 * k * e
            loc = [bl[0] + fwd[0] * step, bl[1] + fwd[1] * step, bl[2] + dz_off * 0.45]
            tloc = [ft[0], ft[1], ft[2] + dz_off]
            lens = lens0 * (1.0 + 0.05 * k * e)

        cam.location = tuple(loc)
        cam.keyframe_insert("location", frame=fr)
        tgt.location = tuple(tloc)
        tgt.keyframe_insert("location", frame=fr)
        cam.data.lens = float(lens)
        cam.data.keyframe_insert("lens", frame=fr)

    _set_bezier_keys(cam)
    _set_bezier_keys(tgt)
    _set_bezier_keys(cam.data)
    return tgt


def apply_beat_camera(
    cam,
    beat_camera: Dict,
    base_loc: Sequence[float],
    base_target: Sequence[float],
    frame_start: int,
    frame_end: int,
    target_lookup: Optional[Dict[str, Sequence[float]]] = None,
    base_lens: Optional[float] = None,
    fps: int = 30,
):
    """Lê o objeto beat['camera'] do acting-map.json e aplica na câmera Blender."""
    effect = str(beat_camera.get("effect") or "slow_push_in")
    easing = str(beat_camera.get("easing") or "ease_in_out")
    intensity = float(beat_camera.get("intensity", 1.0))
    target_key = str(beat_camera.get("target") or "").strip()
    focus_target = None
    if target_lookup and target_key in target_lookup:
        focus_target = target_lookup[target_key]
    return apply_camera_move(
        cam=cam,
        base_loc=base_loc,
        base_target=base_target,
        effect=effect,
        frame_start=frame_start,
        frame_end=frame_end,
        fps=fps,
        intensity=intensity,
        easing=easing,
        focus_target=focus_target,
        base_lens=base_lens,
    )
