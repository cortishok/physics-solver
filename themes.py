# themes.py
from __future__ import annotations

import colorsys
import json
from dataclasses import dataclass
from typing import Any

import flet as ft


STORAGE_KEY = "physics_solver_theme_v2"
LEGACY_STORAGE_KEY = "physics_solver_theme_prefs"


@dataclass(frozen=True)
class ThemePalette:
    key: str
    label: str
    mode: ft.ThemeMode
    bg: str
    surface: str
    card_bg: str
    border: str
    text: str
    muted: str
    accent: str
    accent_soft: str
    particle_auto_color: str


BASE_THEMES: dict[str, ThemePalette] = {
    "day": ThemePalette(
        key="day",
        label="Дневная",
        mode=ft.ThemeMode.LIGHT,
        bg="#F2F5FA",
        surface="#FFFFFF",
        card_bg="#FFFFFF",
        border="#D4DFEE",
        text="#121A26",
        muted="#5B6B82",
        accent="#2563EB",
        accent_soft="#222563EB",
        particle_auto_color="#76A5D6",
    ),
    "night": ThemePalette(
        key="night",
        label="Ночная",
        mode=ft.ThemeMode.DARK,
        bg="#0E131B",
        surface="#151C27",
        card_bg="#18202D",
        border="#2B374B",
        text="#EDF2FA",
        muted="#91A1B8",
        accent="#5AA9FF",
        accent_soft="#295AA9FF",
        particle_auto_color="#F0F7FF",
    ),
    "atmosphere": ThemePalette(
        key="atmosphere",
        label="Атмосферная",
        mode=ft.ThemeMode.DARK,
        bg="#08121E",
        surface="#0E1B2B",
        card_bg="#102033",
        border="#2B4666",
        text="#F0F7FF",
        muted="#8EB0D4",
        accent="#6ECCFF",
        accent_soft="#2E6ECCFF",
        particle_auto_color="#F0F7FF",
    ),
}

# Совместимость со старым ключом
THEMES = BASE_THEMES


SEASON_LABELS: dict[str, str] = {
    "winter": "Зима (Снег и снежинки)",
    "spring": "Весна (Лепестки сакуры)",
    "autumn": "Осень (Осенние листья)",
    "space": "Космос (Сияющие звёзды)",
    "romance": "Романтика (Сердечки)",
    "rain": "Непогода (Капли дождя)",
}

WINTER_STYLE_LABELS: dict[str, str] = {
    "bokeh": "Боке (мягкое свечение)",
    "crystals": "Снежинки",
    "mixed": "Смешанный",
}

DECOR_STYLE_LABELS: dict[str, str] = {
    "cap_garland": "Снежная шапка + гирлянда",
    "frost_icicles": "Морозная (лёд и сосульки)",
    "warm_garland": "Тёплая гирлянда",
    "frost_rim": "Морозная обводка",
}

GARLAND_PALETTES: dict[str, tuple[str, ...]] = {
    "assorted": ("#FFD058", "#FF5662", "#52E898", "#6ECCFF"),
    "gold": ("#FFD666", "#FFECA8", "#FFB84E"),
    "neon": ("#80D6FF", "#EBF8FF", "#62EEE0"),
}

GARLAND_PALETTE_LABELS: dict[str, str] = {
    "assorted": "Новогоднее ассорти",
    "gold": "Тёплое золото",
    "neon": "Ледяной неон",
    "accent": "В тон акценту",
}

PARTICLE_TINT_PRESETS: dict[str, str | None] = {
    "auto": None,
    "accent": None,
    "white": "#FFFFFF",
    "ice": "#BCE2FF",
    "gold": "#FFF1CC",
}

PARTICLE_TINT_LABELS: dict[str, str] = {
    "auto": "Авто (родные цвета темы)",
    "accent": "В тон акценту (HSV)",
    "white": "Белый",
    "ice": "Ледяной голубой",
    "gold": "Тёплый золотой",
}

DENSITY_OPTIONS: tuple[tuple[str, str], ...] = (
    ("16", "Мало (16)"),
    ("28", "Оптимально (28)"),
    ("44", "Средне (44)"),
    ("64", "Много (64)"),
)

SPEED_OPTIONS: tuple[tuple[str, str], ...] = (
    ("0.6", "Медленно"),
    ("1.0", "Обычно"),
    ("1.5", "Быстро"),
)

WIND_OPTIONS: tuple[tuple[str, str], ...] = (
    ("0.0", "Штиль"),
    ("16.0", "Лёгкий бриз"),
    ("42.0", "Сильный ветер"),
)

SIZE_OPTIONS: tuple[tuple[str, str], ...] = (
    ("0.55", "Мелкий (55%)"),
    ("0.75", "Небольшой (75%)"),
    ("1.0", "Обычный (100%)"),
    ("1.35", "Крупный (135%)"),
    ("1.65", "Очень крупный (165%)"),
)

OPACITY_OPTIONS: tuple[tuple[str, str], ...] = (
    ("0.3", "Едва заметно (30%)"),
    ("0.55", "Полупрозрачно (55%)"),
    ("0.8", "Мягко (80%)"),
    ("1.0", "Обычно (100%)"),
    ("1.25", "Ярко (125%)"),
)

FPS_OPTIONS: tuple[tuple[str, str], ...] = (
    ("15", "15 FPS (экономно)"),
    ("20", "20 FPS (баланс)"),
    ("30", "30 FPS (плавно)"),
)


DEFAULT_PREFS: dict[str, Any] = {
    "theme_key": "atmosphere",
    "accent_custom": False,
    "accent_h": 202.0,
    "accent_s": 57.0,
    "accent_v": 100.0,
    "particles_enabled": True,
    "season": "winter",
    "winter_style": "mixed",
    "particle_density": 28,
    "particle_speed": 1.0,
    "particle_wind": 16.0,
    "particle_size": 1.0,
    "particle_opacity": 1.0,
    "particle_tint": "auto",
    "fps_cap": 20,
    "decor_enabled": True,
    "decor_style": "cap_garland",
    "garland_palette": "assorted",
}


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def hsv_to_hex(h: float, s: float, v: float) -> str:
    """Преобразует H [0..360], S [0..100], V [0..100] в #RRGGBB."""
    h_norm = (float(h) % 360.0) / 360.0
    s_norm = clamp(float(s), 0.0, 100.0) / 100.0
    v_norm = clamp(float(v), 0.0, 100.0) / 100.0
    r, g, b = colorsys.hsv_to_rgb(h_norm, s_norm, v_norm)
    return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"


def hex_to_hsv(hex_color: str) -> tuple[float, float, float]:
    """Преобразует #RRGGBB в (H [0..360], S [0..100], V [0..100])."""
    h_str = hex_color.lstrip("#")
    if len(h_str) == 8:
        h_str = h_str[2:]
    if len(h_str) != 6:
        return (202.0, 57.0, 100.0)
    r = int(h_str[0:2], 16) / 255.0
    g = int(h_str[2:4], 16) / 255.0
    b = int(h_str[4:6], 16) / 255.0
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    return (round(hh * 360.0, 1), round(ss * 100.0, 1), round(vv * 100.0, 1))


def hex_with_alpha(hex_color: str, alpha: float) -> str:
    """Преобразует #RRGGBB + alpha [0..1] в #AARRGGBB для Flet."""
    h_str = hex_color.lstrip("#")
    if len(h_str) == 8:
        h_str = h_str[2:]
    if len(h_str) != 6:
        return hex_color
    a = int(round(clamp(alpha, 0.0, 1.0) * 255))
    return f"#{a:02X}{h_str.upper()}"


def contrast_text_color(hex_color: str) -> str:
    """Подбирает контрастный цвет текста на фоне заданного #RRGGBB."""
    h_str = hex_color.lstrip("#")
    if len(h_str) == 8:
        h_str = h_str[2:]
    if len(h_str) != 6:
        return "#FFFFFF"
    r = int(h_str[0:2], 16)
    g = int(h_str[2:4], 16)
    b = int(h_str[4:6], 16)
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    return "#0B1520" if luma > 148 else "#FFFFFF"


def make_accent_garland(h: float, s: float, v: float) -> tuple[str, ...]:
    """Генерирует гармоничную палитру гирлянды из выбранного HSV-цвета."""
    base_v = clamp(max(v, 78.0), 78.0, 100.0)
    base_s = clamp(max(s, 45.0), 45.0, 100.0)
    return (
        hsv_to_hex(h, base_s, base_v),
        hsv_to_hex((h + 32.0) % 360.0, base_s * 0.85, min(100.0, base_v + 8.0)),
        hsv_to_hex((h - 32.0) % 360.0, base_s * 0.90, base_v),
        hsv_to_hex(h, base_s * 0.35, 100.0),
    )


def resolve_accent(prefs: dict[str, Any], base: ThemePalette) -> tuple[str, str, str]:
    """Возвращает (accent_hex, accent_soft_hex, accent_on_text_hex)."""
    if prefs.get("accent_custom"):
        accent = hsv_to_hex(
            prefs.get("accent_h", 202.0),
            prefs.get("accent_s", 57.0),
            prefs.get("accent_v", 100.0),
        )
    else:
        accent = base.accent
    soft_alpha = 0.18 if base.mode == ft.ThemeMode.DARK else 0.14
    return accent, hex_with_alpha(accent, soft_alpha), contrast_text_color(accent)


def _sanitize_prefs(raw: dict[str, Any]) -> dict[str, Any]:
    merged = dict(DEFAULT_PREFS)
    if isinstance(raw, dict):
        merged.update(raw)

    # Миграция старого ключа темы
    if merged.get("theme_key") == "newyear":
        merged["theme_key"] = "atmosphere"
    if merged.get("theme_key") not in BASE_THEMES:
        merged["theme_key"] = "atmosphere"

    if merged.get("season") not in SEASON_LABELS:
        merged["season"] = "winter"
    if merged.get("winter_style") not in WINTER_STYLE_LABELS:
        merged["winter_style"] = "mixed"
    if merged.get("decor_style") not in DECOR_STYLE_LABELS:
        merged["decor_style"] = "cap_garland"
    if merged.get("garland_palette") not in GARLAND_PALETTE_LABELS:
        merged["garland_palette"] = "assorted"
    if merged.get("particle_tint") not in PARTICLE_TINT_LABELS:
        merged["particle_tint"] = "auto"

    merged["accent_custom"] = bool(merged.get("accent_custom", False))
    merged["accent_h"] = clamp(float(merged.get("accent_h", 202.0)), 0.0, 360.0)
    merged["accent_s"] = clamp(float(merged.get("accent_s", 57.0)), 0.0, 100.0)
    merged["accent_v"] = clamp(float(merged.get("accent_v", 100.0)), 10.0, 100.0)

    valid_densities = {int(k) for k, _ in DENSITY_OPTIONS}
    try:
        d = int(merged.get("particle_density", 28))
    except Exception:
        d = 28
    merged["particle_density"] = d if d in valid_densities else 28

    valid_speeds = {float(k) for k, _ in SPEED_OPTIONS}
    try:
        sp = float(merged.get("particle_speed", 1.0))
    except Exception:
        sp = 1.0
    merged["particle_speed"] = sp if sp in valid_speeds else 1.0

    valid_winds = {float(k) for k, _ in WIND_OPTIONS}
    try:
        wd = float(merged.get("particle_wind", 16.0))
    except Exception:
        wd = 16.0
    merged["particle_wind"] = wd if wd in valid_winds else 16.0

    valid_sizes = {float(k) for k, _ in SIZE_OPTIONS}
    try:
        sz = float(merged.get("particle_size", 1.0))
    except Exception:
        sz = 1.0
    merged["particle_size"] = sz if sz in valid_sizes else 1.0

    valid_opacities = {float(k) for k, _ in OPACITY_OPTIONS}
    try:
        op = float(merged.get("particle_opacity", 1.0))
    except Exception:
        op = 1.0
    merged["particle_opacity"] = op if op in valid_opacities else 1.0

    valid_fps = {int(k) for k, _ in FPS_OPTIONS}
    try:
        fps = int(merged.get("fps_cap", 20))
    except Exception:
        fps = 20
    merged["fps_cap"] = fps if fps in valid_fps else 20

    merged["particles_enabled"] = bool(merged.get("particles_enabled", True))
    merged["decor_enabled"] = bool(merged.get("decor_enabled", True))
    return merged


def load_theme_prefs(page: ft.Page) -> dict[str, Any]:
    raw: dict[str, Any] = {}
    try:
        stored = page.client_storage.get(STORAGE_KEY)
        if isinstance(stored, str):
            raw = json.loads(stored)
        elif isinstance(stored, dict):
            raw = stored
        else:
            legacy = page.client_storage.get(LEGACY_STORAGE_KEY)
            if isinstance(legacy, str):
                legacy = json.loads(legacy)
            if isinstance(legacy, dict) and legacy.get("theme_key"):
                raw["theme_key"] = legacy["theme_key"]
    except Exception:
        raw = {}
    return _sanitize_prefs(raw)


def save_theme_prefs(page: ft.Page, prefs: dict[str, Any]) -> None:
    try:
        page.client_storage.set(STORAGE_KEY, json.dumps(prefs, ensure_ascii=False))
    except Exception:
        pass


def build_flet_theme(prefs: dict[str, Any]) -> tuple[ft.Theme, ThemePalette]:
    key = prefs.get("theme_key", "atmosphere")
    base = BASE_THEMES.get(key, BASE_THEMES["atmosphere"])
    accent, _, _ = resolve_accent(prefs, base)
    theme = ft.Theme(
        color_scheme_seed=accent,
        use_material3=True,
    )
    return theme, base
