# Catálogo de Componentes 3D v2

Referência rápida para montar cenas densas em `lib/blender/{clay3d,character3d,scene_kit3d}.py`.

## 1. Materiais e Luz (`clay3d.py`)
- `clay_textured(name, color, rough=0.72, bump_scale=26.0, bump_strength=0.05, sss=0.0, coat=0.0)`
- `tile_mat(name, color, grout_color, scale=7.0, rough=0.22)`
- `wood_mat(name, color1, color2, scale=6.0, rough=0.62)`
- `metal_mat(name, color, rough=0.20, metallic=0.88)`
- `glass_mat(name, color, rough=0.06, alpha=0.22)`
- `emissive_mat(name, color, strength=3.2)`
- `lighting_preset(preset, target, scale)`: `'studio_bright'`, `'bathroom_clean'`, `'cozy_indoor'`, `'dramatic_macro'`, `'hero_product'`

## 2. Câmera e Animação (`clay3d.py`)
- `cam_dolly_arc(cam, tgt, l0, l1, t0, t1, f0, f1, arc=0.35, steps=10)`
- `cam_micro_shake(cam, f0, f1, amp=0.03, every=2)`
- `bounce_in(obj, frame, dur=8, overshoot=1.18, final=None)`
- `pulse_scale(obj, f0, f1, amp=0.10, period=12)`
- `float_bob(obj, f0, f1, dz=0.12, rot_deg=4.0, cycles=1.0)`

## 3. Personagem Adulto Articulado (`character3d.py`)
- `character_v2(C, loc=(0,0,0), rotz=0, s=1.0, style='male_adult'|'female_adult', hair='short_wavy'|'side_part'|'curly_fade'|'bob'|'long_waves'|'ponytail'|'bun', shirt_color=..., pants_color=..., skin_color=..., hair_color=..., beard=False, glasses=False, watch=False, earrings=False, cap=False, arm=0.35, grey=False, seed=7)`
- `set_expression(C, ch, expr, frame=None)`: `neutral`, `happy`, `big_smile`, `shocked`, `embarrassed`, `disgusted`, `effort`, `smug`, `relieved`, `confused`
- `set_pose(C, ch, pose, frame=None)`: `idle`, `hold_front`, `hold_right`, `hold_device_to_mouth`, `facepalm`, `shrug`, `recoil`, `lean_in`, `point_down`, `celebrate`, `thumbs_up`, `arms_crossed`
- `animate_blink(C, ch, frames, dur=4)`
- `animate_breathe(C, ch, f0, f1, amp=0.025, period=36)`
- `animate_talk(C, ch, f0, f1, every=4)`

## 4. Ambientes Completos (`scene_kit3d.py`)
- `env_bathroom(C, accent=(0.18, 0.72, 0.90), floor_z=0.0)`
- `env_cafe_date(C, floor_z=0.0)`
- `env_living_room(C, wall_rgb=(0.95, 0.91, 0.84), floor_z=0.0)`
- `env_bedroom(C, floor_z=0.0)`
- `env_studio_stage(C, accent=(0.16, 0.72, 0.95), dark=False, nf=60)`
- `hero_product_stage(C, cutout_path, cam_moves, nf, accent=..., dark=..., height=4.8, x=0.0, z_extra=0.92, res=(720,1280), samples=6, extra_props_fn=None, cutout_fn=None, shadow_fn=None)`

## 5. Infográficos, Cortes e Ação (`scene_kit3d.py`)
- `gauge_3d(C, loc, val0, val1, f0, f1, radius=0.9, rot=(0,0,0))`
- `timer_3d(C, loc, f0, f1, sweeps=1.0, radius=0.85)`
- `progress_bar_3d(C, loc, val0, val1, f0, f1, width=2.4, color=...)`
- `badge_check_3d(C, loc, radius=0.52)` / `badge_x_3d(C, loc, radius=0.52)`
- `magnifier_ring_3d(C, loc, radius=1.35, color=..., with_handle=True)`
- `split_divider_3d(C, x=0.0, height=6.2, color=...)`
- `cutaway_slab_3d(C, layers, width=6.0, depth=2.6, top_z=0.0)`
- `water_jet_3d(C, p0, p1, f0, f1, pulses=8, radius=0.075, color=...)`
- `particle_burst_3d(C, loc, count=14, kind='sparkle'|'droplet'|'bubble'|'confetti'|'plaque', f0=1, f1=30, spread=1.0, seed=7)`

## 6. Props de Storytelling (`scene_kit3d.py`)
`prop_plant`, `prop_mug`, `prop_mirror`, `prop_toothbrush`, `prop_toothpick`, `prop_gear`, `prop_piston_pump`, `prop_heart_3d`, `prop_sweat_drop`, `prop_stink_waves`, `prop_sparkles`.
