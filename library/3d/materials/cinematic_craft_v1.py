"""mat_cinematic_craft_v1 — Módulo reutilizável de acabamento visual cinematográfico 3D.

Práticas técnicas extraídas do benchmark visual (reel DhahZh3h7YT, qualidade visual apenas):
- Micro-textura PBR procedural (Noise/Wave/Voronoi Bump + Ambient Occlusion em vincos + variação de roughness)
- Shader de pele com Subsurface Scattering quente + micro-poros + AO
- Shader de tecido com trama cruzada procedural + Sheen + AO
- Shader de cabelo com fios direcionais + variação raiz/ponta (sem brilho de plástico)
- Color management AgX Medium High Contrast + compositor Glare suave
- Partículas atmosféricas sutis (micro-poeira/bokeh, nunca bolhas ovais gigantes)
- Câmera com profundidade de campo rasa (DOF f/2.0-2.8) separando sujeito do fundo
"""
import math
import random
import bpy


def apply_cinematic_color_management(scene, exposure=0.25):
    vs = scene.view_settings
    for vt in ("AgX", "Filmic"):
        try:
            vs.view_transform = vt
            break
        except Exception:
            continue
    for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            vs.look = lk
            break
        except Exception:
            continue
    vs.exposure = exposure
    vs.gamma = 1.0

    # Subtle compositor Fog Glow for warm lamp/bokeh bloom
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.35
    glare.size = 7
    glare.mix = -0.65
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def _wire_ao_and_bump(nt, bsdf, base_color, bump_scale=85.0, bump_strength=0.14, rough_lo=0.38, rough_hi=0.52):
    """Conecta Ambient Occlusion + Noise micro-bump + variação de roughness no Principled BSDF."""
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    # Ambient Occlusion darkening crevices organically
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.12
    ao.inputs["Color"].default_value = (*base_color, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.45
    dark = tuple(max(0.02, c * 0.58) for c in base_color)
    mix_ao.inputs["A"].default_value = (*base_color, 1.0)
    mix_ao.inputs["B"].default_value = (*dark, 1.0)

    # Use AO factor to darken crevices
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.25
    ramp_ao.color_ramp.elements[0].color = (*dark, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.85
    ramp_ao.color_ramp.elements[1].color = (*base_color, 1.0)
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])
    nt.links.new(ramp_ao.outputs["Color"], bsdf.inputs["Base Color"])

    # Multi-scale procedural Noise for micro-bump & roughness breakup
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = bump_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = rough_lo
    map_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])


def make_micro_textured_skin(name, base_color=(0.88, 0.67, 0.54)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    _wire_ao_and_bump(nt, bsdf, base_color, bump_scale=140.0, bump_strength=0.06, rough_lo=0.38, rough_hi=0.48)
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.30
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.018
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    return mat


def make_micro_textured_fabric(name, base_color=(0.20, 0.25, 0.36), weave_scale=160.0, satin=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    _wire_ao_and_bump(
        nt, bsdf, base_color,
        bump_scale=weave_scale,
        bump_strength=0.10 if satin else 0.18,
        rough_lo=0.30 if satin else 0.72,
        rough_hi=0.44 if satin else 0.88,
    )
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.75 if satin else 0.45
    return mat


def make_micro_textured_hair(name, base_color=(0.16, 0.09, 0.05)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (18.0, 3.0, 18.0)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 12.0
    wave.inputs["Distortion"].default_value = 3.5
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    dark = tuple(max(0.015, c * 0.52) for c in base_color)
    hi = tuple(min(0.95, c * 1.28) for c in base_color)
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (*dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*hi, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.54
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def add_atmospheric_bokeh_motes(center=(0.0, 0.0, 1.2), count=20, radius=0.9, frames=90, color=(1.0, 0.90, 0.68), seed=42):
    """Micro-partículas sutis de luz/poeira (0.004-0.010m) com flutuação suave — substitui bolhas ovais gigantes."""
    rng = random.Random(seed)
    mat = bpy.data.materials.new("Mat_AtmosphericMote")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.2
    objs = []
    for i in range(count):
        r = rng.uniform(0.0035, 0.0085)
        x0 = center[0] + rng.uniform(-radius, radius)
        y0 = center[1] + rng.uniform(-radius * 0.5, radius * 0.5)
        z0 = center[2] + rng.uniform(-radius * 0.4, radius * 0.45)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(x0, y0, z0))
        o = bpy.context.active_object
        o.name = f"Mote_{i:02d}"
        o.data.materials.append(mat)
        o.keyframe_insert(data_path="location", frame=1)
        o.location = (x0 + rng.uniform(-0.08, 0.08), y0, z0 + rng.uniform(0.06, 0.16))
        o.keyframe_insert(data_path="location", frame=max(2, frames))
        objs.append(o)
    return objs
