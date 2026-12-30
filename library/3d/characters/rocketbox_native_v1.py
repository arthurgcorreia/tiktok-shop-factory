"""char_rocketbox_native_v1 — Native MIT-licensed Microsoft Rocketbox characters with
25 embedded studio motion-capture actions and 68 facial blendshapes (15 Oculus visemes + 52 ARKit).

Why this replaces the retired CloudRig hand-pose path (30/12/2026):
  - Every Rocketbox character shares the exact Bip01 skeleton of its gender's studio mocap library
    (rocketbox-anims-female.glb / rocketbox-anims-male.glb).
  - Merging the glTF animation tracks onto the avatar's nodes before Blender import gives 100%
    native Blender Armature Actions with ZERO custom retargeting math: clavicles, shoulders,
    spine, chest, neck, head, arms, wrists, and fingers move as authored by real human actors.
  - 68 facial shape keys (AA_VI_00_Sil..AA_VI_14_U + AK_01..AK_52) allow direct Rhubarb viseme
    lip-sync and ARKit facial acting.
  - 100% MIT License (commercial use permitted, no login required).
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

COMPONENT_ID = "char_rocketbox_native_v1"
CACHE_DIR = Path(os.environ.get("ROCKETBOX_CACHE_DIR", "/var/tmp/tts106-assets/rocketbox"))
GLTF_CLI_DIR = Path(os.environ.get("GLTF_CLI_DIR", "/var/tmp/tools/gltf-cli"))
RELEASE_BASE = "https://github.com/ch-bas/rocketbox-threejs/releases/download/v0.3.0"

VARIANTS: Dict[str, Dict[str, str]] = {
    "bia_casual": {"avatar": "Female_Adult_08", "gender": "female", "description": "Mulher jovem casual (camiseta cinza, jeans, cabelo escuro)"},
    "bia_pink": {"avatar": "Female_Adult_01", "gender": "female", "description": "Mulher jovem casual (blusa rosa, jeans)"},
    "bia_party": {"avatar": "Female_Party_02", "gender": "female", "description": "Mulher jovem estilosa (vestido casual escuro)"},
    "bia_purple": {"avatar": "Female_Adult_03", "gender": "female", "description": "Mulher jovem casual (blusa roxa, calça escura)"},
    "leo_polo": {"avatar": "Male_Adult_01", "gender": "male", "description": "Homem jovem casual (polo listrada, bermuda bege)"},
    "leo_casual_dark": {"avatar": "Male_Adult_09", "gender": "male", "description": "Homem jovem casual (camiseta escura, jeans)"},
    "leo_casual_blue": {"avatar": "Male_Adult_16", "gender": "male", "description": "Homem jovem casual (camiseta azul, jeans)"},
    "leo_shirt": {"avatar": "Male_Adult_08", "gender": "male", "description": "Homem jovem casual (camisa azul clara, calça escura)"},
}


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)


def _ensure_gltf_cli() -> Path:
    GLTF_CLI_DIR.mkdir(parents=True, exist_ok=True)
    merge_script = GLTF_CLI_DIR / "merge_rocketbox.mjs"
    src_script = Path(__file__).resolve().parent / "merge_rocketbox.mjs"
    if src_script.exists():
        shutil.copy2(src_script, merge_script)
    if not (GLTF_CLI_DIR / "node_modules" / "@gltf-transform" / "core").exists():
        subprocess.run(["npm", "init", "-y"], cwd=GLTF_CLI_DIR, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(
            ["npm", "install", "--no-audit", "--no-fund", "@gltf-transform/core", "@gltf-transform/extensions", "meshoptimizer"],
            cwd=GLTF_CLI_DIR,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return merge_script


def ensure_merged_glb(variant: str = "bia_casual", avatar_override: Optional[str] = None, gender_override: Optional[str] = None) -> Path:
    """Download & merge a Rocketbox avatar with its 25 native studio mocap clips into one GLB."""
    spec = VARIANTS.get(variant, {})
    avatar = avatar_override or spec.get("avatar") or variant
    gender = gender_override or spec.get("gender") or ("female" if "Female" in avatar else "male")

    merged_dir = CACHE_DIR / "merged"
    merged_dir.mkdir(parents=True, exist_ok=True)
    merged_glb = merged_dir / f"{variant}_{avatar}.glb"
    if merged_glb.exists() and merged_glb.stat().st_size > 100_000:
        return merged_glb

    # Ensure animations zip
    anims_dir = CACHE_DIR / "anims"
    anim_glb = anims_dir / f"rocketbox-anims-{gender}.glb"
    if not anim_glb.exists():
        anims_zip = CACHE_DIR / "anims.zip"
        _download(f"{RELEASE_BASE}/rocketbox-threejs-animations.zip", anims_zip)
        anims_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(anims_zip) as zf:
            zf.extractall(anims_dir)

    # Ensure avatar high.glb
    high_dir = CACHE_DIR / "high"
    avatar_glb = high_dir / f"{avatar}.high.glb"
    if not avatar_glb.exists():
        high_zip = CACHE_DIR / "high.zip"
        _download(f"{RELEASE_BASE}/rocketbox-threejs-high.zip", high_zip)
        high_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(high_zip) as zf:
            zf.extract(f"{avatar}.high.glb", high_dir)

    merge_script = _ensure_gltf_cli()
    subprocess.run(
        ["node", str(merge_script), str(avatar_glb), str(anim_glb), str(merged_glb)],
        cwd=GLTF_CLI_DIR,
        check=True,
    )
    return merged_glb


def _polish_materials(meshes: List[Any]) -> None:
    """Give Rocketbox materials warm, natural Cycles skin & fabric shading."""
    for obj in meshes:
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            mname = mat.name.lower()
            if "head" in mname or "skin" in mname or "face" in mname:
                if "Subsurface Weight" in bsdf.inputs:
                    bsdf.inputs["Subsurface Weight"].default_value = 0.08
                if "Subsurface Scale" in bsdf.inputs:
                    bsdf.inputs["Subsurface Scale"].default_value = 0.008
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = 0.48
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.35
            elif "eye" in mname:
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = 0.08
            else:
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = max(0.55, bsdf.inputs["Roughness"].default_value)


def build(
    name: str = "Char",
    variant: str = "bia_casual",
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z_deg: float = 0.0,
    scale: float = 1.0,
    collection: Any = None,
    avatar_override: Optional[str] = None,
    gender_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Import a Rocketbox native character + all 25 native studio mocap Actions into Blender."""
    import bpy

    glb_path = ensure_merged_glb(variant=variant, avatar_override=avatar_override, gender_override=gender_override)
    before_objs = set(bpy.data.objects.keys())
    before_acts = set(bpy.data.actions.keys())

    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    new_objs = [bpy.data.objects[k] for k in sorted(set(bpy.data.objects.keys()) - before_objs)]
    new_acts_raw = [bpy.data.actions[k] for k in sorted(set(bpy.data.actions.keys()) - before_acts)]

    arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if arm is None:
        raise RuntimeError(f"Rocketbox GLB {glb_path} did not contain an Armature")

    # Remove tiny debug Icosphere if present
    meshes = []
    for o in list(new_objs):
        if o.type == "MESH":
            if o.name.startswith("Icosphere") and len(o.data.vertices) < 100:
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            meshes.append(o)

    # Rename armature cleanly so acting-map matching & QA recognize character name
    arm.name = f"RB-{name}"
    arm.location = location
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    arm.scale = (scale, scale, scale)

    # Move into requested collection if provided
    if collection is not None:
        for o in [arm] + meshes:
            if o.name not in collection.objects:
                collection.objects.link(o)
            for col in list(o.users_collection):
                if col != collection:
                    col.objects.unlink(o)

    # Namespace imported actions by character name so two characters never collide
    actions: Dict[str, Any] = {}
    for act in new_acts_raw:
        base_name = act.name.split(".")[0]
        act.name = f"{name}__{base_name}"
        actions[base_name] = act

    # Clear active action so NLA tracks have full clean control
    arm.animation_data_create()
    arm.animation_data.action = None
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)

    # Find face/blendshape mesh
    face_mesh = next((m for m in meshes if m.data.shape_keys and len(m.data.shape_keys.key_blocks) > 20), None)
    if face_mesh is not None:
        face_mesh.name = f"RB-{name}-Mesh"
        # Clear any default shape key animation from glTF import so Rhubarb controls mouth cleanly
        if face_mesh.data.shape_keys.animation_data:
            face_mesh.data.shape_keys.animation_data_clear()
        for kb in face_mesh.data.shape_keys.key_blocks:
            kb.value = 0.0

    _polish_materials(meshes)

    return {
        "componentId": COMPONENT_ID,
        "variant": variant,
        "name": name,
        "armature": arm,
        "meshes": meshes,
        "face_mesh": face_mesh,
        "actions": actions,
        "license": "MIT (Microsoft Rocketbox)",
    }
