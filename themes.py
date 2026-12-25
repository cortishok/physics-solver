# themes.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import flet as ft


@dataclass(frozen=True)
class ThemePalette:
    key: str
    label: str
    mode: ft.ThemeMode
    seed_color: str
    bg: str
    surface: str
    card_bg: str
    border: str
    text: str
    muted: str
    accent: str
    accent_soft: str
    snow_color: str
    garland_colors: tuple[str, ...]
    festive_style: str = "garland"  # "none" | "garland" | "frost" | "warm" | "aurora"
    show_snow: bool = False
    show_garland: bool = False


THEMES: dict[str, ThemePalette] = {
    "day": ThemePalette(
        key="day",
        label="Дневная",
        mode=ft.ThemeMode.LIGHT,
        seed_color="#1D6FA5",
        bg="#F4F6F9",
        surface="#FFFFFF",
        card_bg="#FFFFFF",
        border="#DCE3EC",
        text="#141B24",
        muted="#5B6878",
        accent="#1D6FA5",
        accent_soft="#E6F1F8",
        snow_color="#76A5D6",
        garland_colors=(),
        festive_style="none",
        show_snow=False,
        show_garland=False,
    ),
    "night": ThemePalette(
        key="night",
        label="Ночная",
        mode=ft.ThemeMode.DARK,
        seed_color="#58A6FF",
        bg="#0D1117",
        surface="#161B22",
        card_bg="#161B22",
        border="#2B3440",
        text="#E6EDF3",
        muted="#8B949E",
        accent="#58A6FF",
        accent_soft="#18283B",
        snow_color="#F0F7FF",
        garland_colors=(),
        festive_style="none",
        show_snow=False,
        show_garland=False,
    ),
    "newyear": ThemePalette(
        key="newyear",
        label="Новогодняя",
        mode=ft.ThemeMode.DARK,
        seed_color="#4CC9F0",
        bg="#0B1520",
        surface="#112233",
        card_bg="#13273B",
        border="#6EC6FF",
        text="#F3F8FF",
        muted="#9FC2DB",
        accent="#FFD058",
        accent_soft="#1B364E",
        snow_color="#FFF1CC",
        garland_colors=("#FFD058", "#FF5662", "#52E898", "#6ECCFF"),
        festive_style="garland",
        show_snow=True,
        show_garland=True,
    ),
}

SNOW_COLOR_PRESETS: dict[str, str] = {
    "auto": "Авто (по теме)",
    "white": "#FFFFFF",
    "ice": "#BCE2FF",
    "warm": "#FFF1CC",
}

GARLAND_PALETTES: dict[str, tuple[str, ...]] = {
    "assorted": ("#FFD058", "#FF5662", "#52E898", "#6ECCFF"),
    "gold": ("#FFD666", "#FFECA8", "#FFB84E"),
    "neon": ("#80D6FF", "#EBF8FF", "#62EEE0"),
}

ACCENT_PRESETS: tuple[tuple[str, str], ...] = (
    ("Лёд", "#4CC9F0"),
    ("Золото", "#FFD058"),
    ("Изумруд", "#52E898"),
    ("Рубин", "#FF5662"),
    ("Сапфир", "#58A6FF"),
)

STORAGE_KEY = "physics_solver.ui_theme_v1"


def load_theme_prefs(page: ft.Page) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "theme_key": "day",
        "accent": None,
        "snow_enabled": True,
        "garland_enabled": True,
        "festive_style": "garland",
        "garland_palette": "assorted",
        "snow_color": "auto",
        "snow_density": 45,
        "snow_speed": 1.0,
        "snow_wind": 18.0,
        "snow_size": 1.0,
        "snow_opacity": 0.75,
    }
    try:
        saved = page.client_storage.get(STORAGE_KEY)
        if isinstance(saved, dict):
            defaults.update(saved)
    except Exception:
        pass
    if defaults["theme_key"] not in THEMES:
        defaults["theme_key"] = "day"
    return defaults


def save_theme_prefs(page: ft.Page, prefs: dict[str, Any]) -> None:
    try:
        page.client_storage.set(STORAGE_KEY, prefs)
    except Exception:
        pass


def build_flet_theme(prefs: dict[str, Any]) -> tuple[ft.Theme, ThemePalette]:
    base = THEMES[prefs.get("theme_key", "day")]
    accent = prefs.get("accent") or base.accent
    theme = ft.Theme(
        color_scheme_seed=accent,
        use_material3=True,
    )
    return theme, base
