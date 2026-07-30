"""
core/godot_export_presets.py
==============================
Generates export_presets.cfg for all major Godot 4 platforms — Prosper v5.4.

Platforms: Web (HTML5), Windows, macOS, Linux, Android, iOS
"""
from __future__ import annotations

from typing import List, Optional

DEFAULT_EXPORT_PLATFORMS = ["web", "windows", "macos", "linux", "android"]


def get_platform_options(platform: str) -> dict:
    """Return the options dict for a given platform."""
    platform = platform.lower()
    if platform == "web":
        return {
            "custom_template/debug": "",
            "custom_template/release": "",
            "variant/extensions_support": False,
            "vram_texture_compression/for_desktop": True,
            "vram_texture_compression/for_mobile": False,
            "html/export_icon": True,
            "html/custom_html_shell": "",
            "html/head_include": "",
            "html/canvas_resize_policy": 2,
            "html/focus_canvas_on_start": True,
            "html/experimental_virtual_keyboard": False,
            "progressive_web_app/enabled": False,
        }
    elif platform == "windows":
        return {
            "binary_format/embed_pck": True,
            "binary_format/architecture": "x86_64",
            "texture_format/s3tc": True,
            "texture_format/etc": False,
            "texture_format/etc2": False,
            "codesign/enable": False,
            "codesign/identity": "",
            "codesign/timestamp": True,
            "application/modify_resources": True,
            "application/icon": "",
            "application/file_version": "1.0.0.0",
            "application/product_version": "1.0.0.0",
            "application/company_name": "",
            "application/product_name": "",
            "application/file_description": "",
            "application/copyright": "",
        }
    elif platform == "macos":
        return {
            "binary_format/architecture": "universal",
            "custom_template/debug": "",
            "custom_template/release": "",
            "codesign/enable": False,
            "codesign/identity": "",
            "codesign/entitlements_custom_file": "",
            "notarization/enable": False,
            "privacy/location_usage_description": "",
            "privacy/camera_usage_description": "",
            "privacy/microphone_usage_description": "",
            "application/icon": "",
            "application/bundle_identifier": "com.example.game",
            "application/version": "1.0",
            "application/short_version": "1.0",
            "application/name": "",
            "application/info": "",
            "application/copyright": "",
            "display/high_res": False,
        }
    elif platform == "linux":
        return {
            "binary_format/embed_pck": True,
            "binary_format/architecture": "x86_64",
            "texture_format/s3tc": True,
            "texture_format/etc": False,
            "texture_format/etc2": False,
        }
    elif platform == "android":
        return {
            "custom_template/debug": "",
            "custom_template/release": "",
            "custom_template/export_format": 0,
            "gradle_build/use_gradle_build": False,
            "gradle_build/export_format": 0,
            "gradle_build/min_sdk": 24,
            "gradle_build/target_sdk": 34,
            "architectures/armeabi-v7a": True,
            "architectures/arm64-v8a": True,
            "architectures/x86": False,
            "architectures/x86_64": False,
            "keystore/debug": "",
            "keystore/debug_user": "",
            "keystore/debug_password": "",
            "keystore/release": "",
            "keystore/release_user": "",
            "keystore/release_password": "",
            "one_click_deploy/clear_previous_install": False,
            "version/code": 1,
            "version/name": "1.0",
            "package/unique_name": "com.example.game",
            "package/name": "",
            "package/signed": True,
            "screen/immersive_mode": True,
            "screen/orientation": 0,
            "screen/support_small": True,
            "screen/support_normal": True,
            "screen/support_large": True,
            "screen/support_xlarge": True,
            "permissions/access_checkin_properties": False,
            "permissions/access_network_state": True,
            "permissions/internet": True,
            "permissions/vibrate": False,
        }
    elif platform == "ios":
        return {
            "custom_template/debug": "",
            "custom_template/release": "",
            "application/bundle_identifier": "com.example.game",
            "application/name": "",
            "application/short_version": "1.0",
            "application/version": "1",
            "application/icon_interpolation": 4,
            "privacy/camera_usage_description": "",
            "privacy/microphone_usage_description": "",
            "privacy/photolibrary_usage_description": "",
            "capabilities/access_wifi": False,
            "capabilities/push_notifications": False,
        }
    return {}


def _platform_meta(platform: str) -> dict:
    """Return Godot platform display name and export path info."""
    META = {
        "web":     {"name": "Web",         "godot_platform": "Web",     "ext": "html",  "path": "exports/web/index.html"},
        "windows": {"name": "Windows",     "godot_platform": "Windows", "ext": "exe",   "path": "exports/windows/game.exe"},
        "macos":   {"name": "macOS",       "godot_platform": "macOS",   "ext": "zip",   "path": "exports/macos/game.zip"},
        "linux":   {"name": "Linux",       "godot_platform": "Linux",   "ext": "x86_64","path": "exports/linux/game.x86_64"},
        "android": {"name": "Android",     "godot_platform": "Android", "ext": "apk",   "path": "exports/android/game.apk"},
        "ios":     {"name": "iOS",         "godot_platform": "iOS",     "ext": "zip",   "path": "exports/ios/game.zip"},
    }
    return META.get(platform.lower(), {"name": platform, "godot_platform": platform, "ext": "bin", "path": f"exports/{platform}/game"})


def _format_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"'
    return str(v)


def generate_export_presets(
    platforms: Optional[List[str]] = None,
    export_path_prefix: str = "exports/",
) -> str:
    """Generate a complete export_presets.cfg for the given platforms."""
    if platforms is None:
        platforms = DEFAULT_EXPORT_PLATFORMS

    sections: List[str] = []
    for idx, platform in enumerate(platforms):
        meta    = _platform_meta(platform)
        options = get_platform_options(platform)

        header_lines = [
            f"[preset.{idx}]",
            "",
            f'name="{meta["name"]}"',
            f'platform="{meta["godot_platform"]}"',
            "runnable=true",
            "dedicated_server=false",
            'custom_features=""',
            'export_filter="all_resources"',
            'include_filter="*.png,*.wav,*.ogg,*.mp3"',
            'exclude_filter=""',
            f'export_path="{meta["path"]}"',
            'encryption_include_filters=""',
            'encryption_exclude_filters=""',
            "script_export_mode=1",
        ]
        options_lines = [f"[preset.{idx}.options]", ""]
        for k, v in options.items():
            options_lines.append(f"{k}={_format_value(v)}")

        sections.append("\n".join(header_lines))
        sections.append("\n".join(options_lines))

    return "\n\n".join(sections) + "\n"
