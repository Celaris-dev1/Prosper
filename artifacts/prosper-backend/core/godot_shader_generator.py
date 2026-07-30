"""
core/godot_shader_generator.py
================================
Genre-appropriate .gdshader file generator for Godot 4 — Prosper v5.4.

Genres → Shaders:
  retro/pixel     → CRT scanlines + chromatic aberration (canvas_item)
  stylized/toon   → Cel shading + outline (spatial)
  adventure/rpg   → Water shader (spatial)
  sci_fi/shooter  → Neon glow / bloom (canvas_item)
  horror          → Vignette + film grain (canvas_item)
  survival        → Weather overlay rain + fog (canvas_item)
"""
from __future__ import annotations

from typing import Dict, List

# ── Shader definitions ────────────────────────────────────────────────────────

_SHADERS: Dict[str, List[Dict[str, str]]] = {
    "retro": [
        {
            "name": "crt_scanlines",
            "description": "CRT scanlines + chromatic aberration retro effect",
            "shader_type": "canvas_item",
            "code": """shader_type canvas_item;

uniform float scanline_count : hint_range(100.0, 800.0) = 300.0;
uniform float scanline_strength : hint_range(0.0, 1.0) = 0.4;
uniform float chroma_offset : hint_range(0.0, 0.01) = 0.002;
uniform float vignette_strength : hint_range(0.0, 1.0) = 0.4;

void fragment() {
    vec2 uv = UV;

    // Chromatic aberration
    float r = texture(TEXTURE, uv + vec2(chroma_offset, 0.0)).r;
    float g = texture(TEXTURE, uv).g;
    float b = texture(TEXTURE, uv - vec2(chroma_offset, 0.0)).b;
    vec4 col = vec4(r, g, b, 1.0);

    // Scanlines
    float line = mod(uv.y * scanline_count, 1.0);
    float scanline = smoothstep(0.4, 0.6, line);
    col.rgb *= mix(1.0 - scanline_strength, 1.0, scanline);

    // Vignette
    vec2 vig_uv = uv * (1.0 - uv.yx);
    float vignette = vig_uv.x * vig_uv.y * 15.0;
    vignette = pow(vignette, vignette_strength);
    col.rgb *= vignette;

    COLOR = col;
}
""",
        },
    ],
    "stylized": [
        {
            "name": "cel_shading",
            "description": "Cel/toon shading with step-quantized diffuse and outline",
            "shader_type": "spatial",
            "code": """shader_type spatial;

uniform vec4 albedo : source_color = vec4(1.0);
uniform int toon_steps : hint_range(2, 8) = 3;
uniform float outline_width : hint_range(0.0, 0.1) = 0.02;
uniform vec4 outline_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);

void vertex() {
    // Outline pass — expand vertices along normals
    vec3 normal = normalize(NORMAL_MATRIX * NORMAL);
    POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
    POSITION /= POSITION.w;
    POSITION.xy += normal.xy * outline_width;
}

void fragment() {
    // Step-quantized diffuse lighting
    float diff = max(dot(NORMAL, LIGHT), 0.0);
    float steps = float(toon_steps);
    diff = floor(diff * steps) / steps;

    ALBEDO = albedo.rgb * diff;
    // Rim light
    float rim = 1.0 - dot(NORMAL, VIEW);
    rim = pow(rim, 4.0) * 0.5;
    ALBEDO += vec3(rim);
}
""",
        },
    ],
    "adventure": [
        {
            "name": "water",
            "description": "Animated water shader with UV distortion, Fresnel, and depth color",
            "shader_type": "spatial",
            "code": """shader_type spatial;
render_mode depth_draw_opaque, blend_mix;

uniform sampler2D normal_map_a : hint_normal;
uniform sampler2D normal_map_b : hint_normal;
uniform vec4 deep_color   : source_color = vec4(0.0, 0.2, 0.4, 1.0);
uniform vec4 shallow_color: source_color = vec4(0.1, 0.5, 0.7, 1.0);
uniform float wave_speed  : hint_range(0.0, 2.0) = 0.5;
uniform float wave_scale  : hint_range(0.1, 10.0) = 3.0;
uniform float fresnel_power: hint_range(1.0, 10.0) = 5.0;

void fragment() {
    float t = TIME * wave_speed;
    vec2 uv  = UV * wave_scale;

    vec3 nA = texture(normal_map_a, uv + vec2(t * 0.3, t * 0.1)).rgb * 2.0 - 1.0;
    vec3 nB = texture(normal_map_b, uv - vec2(t * 0.1, t * 0.2)).rgb * 2.0 - 1.0;
    vec3 normal = normalize(nA + nB);

    float fresnel = pow(1.0 - dot(normal, VIEW), fresnel_power);
    vec3 water_col = mix(deep_color.rgb, shallow_color.rgb, fresnel);

    ALBEDO = water_col;
    METALLIC = 0.0;
    ROUGHNESS = 0.05;
    NORMAL = normal;
    ALPHA = mix(0.85, 0.95, fresnel);
}
""",
        },
    ],
    "rpg": [
        {
            "name": "water",
            "description": "Animated water shader",
            "shader_type": "spatial",
            "code": """shader_type spatial;
render_mode depth_draw_opaque, blend_mix;
uniform vec4 deep_color   : source_color = vec4(0.0, 0.15, 0.35, 1.0);
uniform vec4 shallow_color: source_color = vec4(0.1, 0.45, 0.65, 1.0);
uniform float wave_speed  : hint_range(0.0, 2.0) = 0.4;
uniform float fresnel_power: hint_range(1.0, 10.0) = 4.0;

void fragment() {
    float t = TIME * wave_speed;
    vec2 uv = UV * 4.0 + vec2(sin(t * 0.3), cos(t * 0.2)) * 0.1;
    float wave = sin(uv.x * 6.0 + t) * cos(uv.y * 4.0 + t) * 0.02;
    vec3 normal = normalize(vec3(wave, 1.0, wave));
    float fresnel = pow(1.0 - dot(normal, VIEW), fresnel_power);
    ALBEDO = mix(deep_color.rgb, shallow_color.rgb, fresnel);
    ROUGHNESS = 0.08;
    ALPHA = 0.88;
}
""",
        },
    ],
    "sci_fi": [
        {
            "name": "neon_glow",
            "description": "Neon bloom/glow effect via luminance threshold",
            "shader_type": "canvas_item",
            "code": """shader_type canvas_item;

uniform float glow_threshold : hint_range(0.0, 1.0) = 0.6;
uniform float glow_intensity : hint_range(0.0, 5.0) = 2.0;
uniform vec4  glow_color : source_color = vec4(0.0, 0.8, 1.0, 1.0);
uniform float blur_size  : hint_range(0.0, 20.0) = 6.0;

void fragment() {
    vec2 px = TEXTURE_PIXEL_SIZE;
    vec4 col = texture(TEXTURE, UV);

    // Simple 5x5 luminance blur for bloom
    vec4 blur = vec4(0.0);
    float total = 0.0;
    for (int x = -2; x <= 2; x++) {
        for (int y = -2; y <= 2; y++) {
            vec2 offset = vec2(float(x), float(y)) * px * blur_size;
            vec4 s = texture(TEXTURE, UV + offset);
            float lum = dot(s.rgb, vec3(0.299, 0.587, 0.114));
            if (lum > glow_threshold) {
                blur += s;
                total += 1.0;
            }
        }
    }
    if (total > 0.0) blur /= total;

    vec4 glow = blur * glow_color * glow_intensity;
    COLOR = col + glow;
}
""",
        },
    ],
    "shooter": [
        {
            "name": "neon_glow",
            "description": "Neon glow for sci-fi/shooter HUD elements",
            "shader_type": "canvas_item",
            "code": """shader_type canvas_item;
uniform float glow_intensity : hint_range(0.0, 4.0) = 1.5;
uniform vec4 glow_color : source_color = vec4(1.0, 0.3, 0.0, 1.0);
uniform float blur_size : hint_range(0.0, 10.0) = 4.0;

void fragment() {
    vec2 px = TEXTURE_PIXEL_SIZE;
    vec4 col = texture(TEXTURE, UV);
    vec4 blur = vec4(0.0);
    for (int x = -1; x <= 1; x++) {
        for (int y = -1; y <= 1; y++) {
            blur += texture(TEXTURE, UV + vec2(float(x), float(y)) * px * blur_size);
        }
    }
    blur /= 9.0;
    float lum = dot(col.rgb, vec3(0.3, 0.6, 0.1));
    COLOR = col + blur * glow_color * glow_intensity * lum;
}
""",
        },
    ],
    "horror": [
        {
            "name": "vignette_grain",
            "description": "Vignette darkening + animated film grain",
            "shader_type": "canvas_item",
            "code": """shader_type canvas_item;

uniform float vignette_strength : hint_range(0.0, 2.0) = 0.8;
uniform float grain_strength    : hint_range(0.0, 0.5) = 0.08;
uniform float grain_speed       : hint_range(0.0, 60.0) = 24.0;
uniform vec4  tint_color : source_color = vec4(0.08, 0.05, 0.05, 1.0);

float rand(vec2 co) {
    return fract(sin(dot(co, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
    vec4 col = texture(TEXTURE, UV);

    // Tint
    col.rgb = mix(col.rgb, tint_color.rgb, 0.15);

    // Vignette
    vec2 vig_uv = UV * (1.0 - UV.yx);
    float vignette = vig_uv.x * vig_uv.y * 15.0;
    vignette = pow(clamp(vignette, 0.0, 1.0), vignette_strength);
    col.rgb *= vignette;

    // Film grain
    float frame = floor(TIME * grain_speed);
    float grain = rand(UV + vec2(frame * 0.1, frame * 0.3));
    col.rgb += (grain - 0.5) * grain_strength;

    COLOR = col;
}
""",
        },
    ],
    "survival": [
        {
            "name": "weather_overlay",
            "description": "Rain streaks + fog overlay for weather effects",
            "shader_type": "canvas_item",
            "code": """shader_type canvas_item;

uniform float rain_speed    : hint_range(0.0, 5.0) = 2.0;
uniform float rain_density  : hint_range(0.0, 1.0) = 0.3;
uniform float fog_strength  : hint_range(0.0, 1.0) = 0.25;
uniform vec4  fog_color : source_color = vec4(0.6, 0.65, 0.7, 1.0);
uniform vec4  rain_color: source_color = vec4(0.7, 0.75, 0.85, 0.5);

float rand(vec2 co) {
    return fract(sin(dot(co, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
    vec4 col = texture(TEXTURE, UV);

    // Fog
    col.rgb = mix(col.rgb, fog_color.rgb, fog_strength);

    // Rain streaks — diagonal lines moving downward
    vec2 rain_uv = UV;
    rain_uv.y += TIME * rain_speed;
    rain_uv.x += TIME * rain_speed * 0.1;
    float streak = rain_uv.y * 60.0;
    float id     = floor(rain_uv.x * 40.0);
    float offset = rand(vec2(id, 0.0));
    float alpha  = step(1.0 - rain_density, fract(streak + offset)) *
                   step(fract(rain_uv.x * 40.0), 0.05);

    col.rgb = mix(col.rgb, rain_color.rgb, alpha * rain_color.a);

    COLOR = col;
}
""",
        },
    ],
}

# Alias genres to their shader set
_GENRE_ALIASES: Dict[str, str] = {
    "platformer": "retro",
    "pixel":      "retro",
    "toon":       "stylized",
    "cartoon":    "stylized",
    "mmo":        "rpg",
    "fantasy":    "rpg",
    "space":      "sci_fi",
    "fps":        "shooter",
    "tps":        "shooter",
    "stealth":    "horror",
    "thriller":   "horror",
    "crafting":   "survival",
    "sandbox":    "survival",
    "tower_defense": "sci_fi",
    "racing":     "sci_fi",
}


def _resolve_genre(genre: str) -> str:
    g = genre.lower().replace(" ", "_").replace("-", "_")
    return _GENRE_ALIASES.get(g, g)


def generate_shaders_for_genre(genre: str) -> Dict[str, str]:
    """Return {shader_filename.gdshader: shader_content} for the genre."""
    resolved = _resolve_genre(genre)
    shaders = _SHADERS.get(resolved, _SHADERS.get("retro", []))
    return {
        f"{s['name']}.gdshader": s["code"]
        for s in shaders
    }


def generate_shader_material_setup(shader_name: str) -> str:
    """Return a .tres ShaderMaterial resource file for the given shader."""
    return f"""[gd_resource type="ShaderMaterial" load_steps=2 format=3]

[ext_resource type="Shader" path="res://shaders/{shader_name}.gdshader" id="1"]

[resource]
shader = ExtResource("1")
"""


def generate_all_shaders() -> Dict[str, str]:
    """Return every shader across all genres."""
    result: Dict[str, str] = {}
    seen: set = set()
    for genre_shaders in _SHADERS.values():
        for s in genre_shaders:
            if s["name"] not in seen:
                result[f"{s['name']}.gdshader"] = s["code"]
                seen.add(s["name"])
    return result


def get_shader_application_guide(genre: str) -> str:
    """Markdown guide explaining which nodes to attach each shader to."""
    resolved = _resolve_genre(genre)
    shaders  = _SHADERS.get(resolved, [])
    if not shaders:
        return f"No shaders defined for genre '{genre}'."

    lines = [f"# Shader Application Guide — {genre.title()}", ""]
    for s in shaders:
        lines += [
            f"## {s['name'].replace('_', ' ').title()}",
            f"**Type**: `shader_type {s['shader_type']}`",
            f"**Description**: {s['description']}",
            "",
        ]
        if s["shader_type"] == "canvas_item":
            lines += [
                "**How to apply**:",
                "1. Create a `ColorRect` or `TextureRect` covering the screen",
                "2. In the Inspector → **Material** → New `ShaderMaterial`",
                "3. Set **Shader** → Load from `res://shaders/{}.gdshader`".format(s["name"]),
                "4. Adjust uniform parameters in the Inspector",
                "",
            ]
        else:
            lines += [
                "**How to apply**:",
                "1. Select a `MeshInstance3D` node (or the terrain/water mesh)",
                "2. In the Inspector → **Material Override** → New `ShaderMaterial`",
                "3. Set **Shader** → Load from `res://shaders/{}.gdshader`".format(s["name"]),
                "4. Adjust uniform parameters in the Inspector",
                "",
            ]
    return "\n".join(lines)
