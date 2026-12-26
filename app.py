# app.py
from __future__ import annotations

import asyncio
import math
import random
import re
from typing import Any

import flet as ft

import solver
from themes import (
    BASE_THEMES,
    DECOR_STYLE_LABELS,
    DENSITY_OPTIONS,
    FPS_OPTIONS,
    GARLAND_PALETTES,
    GARLAND_PALETTE_LABELS,
    OPACITY_OPTIONS,
    PARTICLE_TINT_LABELS,
    PARTICLE_TINT_PRESETS,
    SEASON_LABELS,
    SIZE_OPTIONS,
    SPEED_OPTIONS,
    WIND_OPTIONS,
    WINTER_STYLE_LABELS,
    build_flet_theme,
    hex_to_hsv,
    hex_with_alpha,
    hsv_to_hex,
    load_theme_prefs,
    make_accent_garland,
    resolve_accent,
    save_theme_prefs,
)
from variables import UI_SUGGESTIONS


PROCESS_OPTIONS: tuple[tuple[str, str], ...] = (
    ("none", "Не указан (обычная задача)"),
    ("изохорный", "Изохорный (V = const)"),
    ("изобарный", "Изобарный (p = const)"),
    ("изотермический", "Изотермический (T = const)"),
    ("адиабатный", "Адиабатный (Q = 0)"),
)

EXAMPLE_TASKS: tuple[dict[str, str], ...] = (
    {
        "title": "Матанализ",
        "given": "x(t) = 3*t^2 - 5*t + 2 м\nt = 3 с\nm = 2 кг",
        "target": "p",
        "process": "none",
    },
    {
        "title": "МКТ (азот)",
        "given": "m = 28 г\nV = 30 л\nv_rms = 600 м/с",
        "target": "p",
        "process": "none",
    },
    {
        "title": "Изотерма",
        "given": "nu = 2 моль\nT = 27 °C\nV1 = 10 л\nV2 = 20 л",
        "target": "A",
        "process": "изотермический",
    },
    {
        "title": "Фотоэффект",
        "given": "lambda_wave = 400 нм\nA_vyh = 2 эВ",
        "target": "U_stop",
        "process": "none",
    },
)

RAINBOW_GRADIENT_COLORS: list[str] = [
    "#FF0000",
    "#FFFF00",
    "#00FF00",
    "#00FFFF",
    "#0000FF",
    "#FF00FF",
    "#FF0000",
]

ICICLE_HEIGHTS: tuple[int, ...] = (10, 17, 9, 20, 13, 21, 11, 18, 10, 14)

SAKURA_PALETTES: tuple[tuple[str, str], ...] = (
    ("#FFC6DE", "#FF84B2"),
    ("#FFECF5", "#FFACCE"),
)

AUTUMN_PALETTES: tuple[tuple[str, str], ...] = (
    ("#FFD444", "#E88618"),
    ("#FF8A2E", "#D03E1A"),
    ("#EC484A", "#9E1C26"),
)

STAR_COLORS: tuple[str, ...] = ("#FFE06C", "#8EE0FF")
HEART_COLORS: tuple[str, ...] = ("#FF91BE", "#F0488A", "#FF5E73")


def _find_edited_line_index(prev_text: str, new_text: str) -> int:
    """Определяет индекс строки, которую пользователь редактировал последней."""
    old_lines = prev_text.split("\n")
    new_lines = new_text.split("\n")
    min_len = min(len(old_lines), len(new_lines))

    for i in range(min_len):
        if old_lines[i] != new_lines[i]:
            return i
    return max(0, len(new_lines) - 1)


def main(page: ft.Page) -> None:
    page.title = "Физический Солвер ЕГЭ"
    page.padding = 0
    try:
        page.window.width = 480
        page.window.height = 860
        page.window.min_width = 360
        page.window.min_height = 600
    except Exception:
        pass

    prefs: dict[str, Any] = load_theme_prefs(page)
    is_alive = [True]

    # Состояние физики и автокомплита
    solver_mode = ["ege"]
    active_input_type: list[str | None] = [None]
    active_textfield: list[ft.TextField | None] = [None]
    active_line_idx = [0]
    prev_given_text = [""]
    settings_open = [False]

    # Состояние движка Seasons Flow
    particles: list[dict[str, Any]] = []
    fx_stack = ft.Stack(expand=True)
    garland_bulbs: list[ft.Container] = []
    garland_bar = ft.Container(visible=False, padding=ft.padding.only(top=2, bottom=2))
    icicles_bar = ft.Container(visible=False, padding=ft.padding.symmetric(horizontal=18))

    # -------------------------------------------------------------------------
    # ХЕЛПЕРЫ ПАЛИТРЫ И СЕЗОНОВ
    # -------------------------------------------------------------------------
    def get_palette():
        _, base = build_flet_theme(prefs)
        accent, accent_soft, on_accent = resolve_accent(prefs, base)
        return base, accent, accent_soft, on_accent

    def get_viewport() -> tuple[float, float]:
        w = float(page.width or 480)
        h = float(page.height or 840)
        return max(320.0, w), max(480.0, h)

    def resolve_tint_hex() -> str | None:
        base, accent, _, _ = get_palette()
        tint_key = prefs.get("particle_tint", "auto")
        if tint_key == "accent":
            return accent
        if tint_key == "auto":
            if prefs.get("season") == "winter":
                return base.particle_auto_color
            return None
        return PARTICLE_TINT_PRESETS.get(tint_key)

    def resolve_garland_colors() -> tuple[str, ...]:
        pal_key = prefs.get("garland_palette", "assorted")
        if pal_key == "accent":
            _, accent, _, _ = get_palette()
            h, s, v = hex_to_hsv(accent)
            return make_accent_garland(h, s, v)
        return GARLAND_PALETTES.get(pal_key, GARLAND_PALETTES["assorted"])

    # -------------------------------------------------------------------------
    # ДЕКОР ПАНЕЛЕЙ (СНЕЖНАЯ ШАПКА, ГИРЛЯНДА, СОСУЛЬКИ)
    # -------------------------------------------------------------------------
    def rebuild_garland_and_icicles() -> None:
        decor_on = bool(prefs.get("decor_enabled", True))
        style = prefs.get("decor_style", "cap_garland")

        # Гирлянда с мягким провисанием (как в Seasons Flow)
        garland_bulbs.clear()
        show_garland = decor_on and style in ("cap_garland", "warm_garland")
        if show_garland:
            colors = resolve_garland_colors()
            count = 11
            for i in range(count):
                u = i / float(count - 1)
                sag = int(round(abs(math.sin(u * math.pi * 5.0)) * 5.0))
                c = colors[i % len(colors)]
                bulb = ft.Container(
                    width=9,
                    height=12,
                    border_radius=999,
                    bgcolor=c,
                    opacity=0.88,
                    margin=ft.margin.only(top=sag),
                    shadow=ft.BoxShadow(
                        blur_radius=10,
                        spread_radius=1,
                        color=hex_with_alpha(c, 0.78),
                    ),
                )
                garland_bulbs.append(bulb)

            garland_bar.content = ft.Row(
                controls=garland_bulbs,
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                spacing=2,
            )
            garland_bar.visible = True
        else:
            garland_bar.visible = False
            garland_bar.content = None

        # Сосульки под шапкой для стиля "Морозная (лёд и сосульки)"
        show_icicles = decor_on and style == "frost_icicles"
        if show_icicles:
            icicle_controls: list[ft.Control] = []
            for h_px in ICICLE_HEIGHTS:
                w_px = 5 if h_px < 15 else 7
                icicle_controls.append(
                    ft.Container(
                        width=w_px,
                        height=h_px,
                        border_radius=ft.border_radius.only(
                            top_left=2,
                            top_right=2,
                            bottom_left=99,
                            bottom_right=99,
                        ),
                        gradient=ft.LinearGradient(
                            begin=ft.alignment.top_center,
                            end=ft.alignment.bottom_center,
                            colors=[
                                hex_with_alpha("#EBF8FF", 0.82),
                                hex_with_alpha("#AFDCFF", 0.45),
                            ],
                        ),
                    )
                )
            icicles_bar.content = ft.Row(
                controls=icicle_controls,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
            icicles_bar.visible = True
        else:
            icicles_bar.visible = False
            icicles_bar.content = None

    # -------------------------------------------------------------------------
    # ДВИЖОК ЧАСТИЦ SEASONS FLOW (6 ТЕМ)
    # -------------------------------------------------------------------------
    def _build_particle_control(
        season: str,
        layer: int,
        size_mul: float,
        tint_hex: str | None,
        winter_style: str,
        x: float,
        y: float,
    ) -> tuple[ft.Control, float, float, float, float, float, bool]:
        """Создаёт контрол частицы и возвращает параметры физики."""
        if season == "rain":
            speed_y = random.uniform(220.0, 340.0) * (0.75 + 0.25 * layer)
            sway_amp = 0.0
            sway_freq = 0.5
            spin = 0.0
            base_alpha = random.uniform(0.45, 0.85)
            drop_w = max(1.8, (2.0 + 0.5 * layer) * size_mul)
            drop_h = max(10.0, (13.0 + 5.0 * layer) * size_mul)
            c_bot = tint_hex or "#EBF8FF"
            c_mid = tint_hex or "#BFE8FF"
            ctrl: ft.Control = ft.Container(
                width=drop_w,
                height=drop_h,
                border_radius=999,
                left=x,
                top=y,
                rotate=0.0,
                gradient=ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[
                        hex_with_alpha(c_mid, 0.0),
                        hex_with_alpha(c_mid, 0.65),
                        hex_with_alpha(c_bot, 0.95),
                    ],
                ),
            )
            return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, False

        if season == "spring":
            speed_y = random.uniform(24.0, 52.0) * (0.75 + 0.22 * layer)
            sway_amp = random.uniform(16.0, 34.0)
            sway_freq = random.uniform(0.7, 1.45)
            spin = random.uniform(-1.3, 1.3)
            base_alpha = random.uniform(0.62, 0.95)
            c1, c2 = random.choice(SAKURA_PALETTES)
            if tint_hex:
                c1, c2 = tint_hex, hex_with_alpha(tint_hex, 0.78)
            w_px = (7.5 + 2.6 * layer) * size_mul
            h_px = (11.5 + 3.8 * layer) * size_mul
            ctrl = ft.Container(
                width=w_px,
                height=h_px,
                left=x,
                top=y,
                rotate=random.uniform(0.0, math.tau),
                border_radius=ft.border_radius.only(
                    top_left=int(h_px),
                    bottom_right=int(h_px),
                    top_right=2,
                    bottom_left=3,
                ),
                gradient=ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[c1, c2],
                ),
                shadow=ft.BoxShadow(
                    blur_radius=6 * size_mul,
                    color=hex_with_alpha(c1, 0.35),
                ),
            )
            return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, False

        if season == "autumn":
            speed_y = random.uniform(28.0, 58.0) * (0.75 + 0.22 * layer)
            sway_amp = random.uniform(18.0, 36.0)
            sway_freq = random.uniform(0.7, 1.45)
            spin = random.uniform(-1.5, 1.5)
            base_alpha = random.uniform(0.68, 0.96)
            c1, c2 = random.choice(AUTUMN_PALETTES)
            if tint_hex:
                c1, c2 = tint_hex, hex_with_alpha(tint_hex, 0.80)
            w_px = (9.0 + 3.0 * layer) * size_mul
            h_px = (13.0 + 4.2 * layer) * size_mul
            ctrl = ft.Container(
                width=w_px,
                height=h_px,
                left=x,
                top=y,
                rotate=random.uniform(0.0, math.tau),
                border_radius=ft.border_radius.only(
                    top_left=int(h_px),
                    bottom_right=int(h_px),
                    top_right=1,
                    bottom_left=1,
                ),
                gradient=ft.LinearGradient(
                    begin=ft.alignment.top_left,
                    end=ft.alignment.bottom_right,
                    colors=[c1, c2],
                ),
            )
            return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, False

        if season == "space":
            speed_y = random.uniform(18.0, 44.0) * (0.75 + 0.22 * layer)
            sway_amp = random.uniform(6.0, 14.0)
            sway_freq = random.uniform(0.6, 1.2)
            spin = random.uniform(-0.6, 0.6)
            base_alpha = random.uniform(0.58, 0.95)
            col = tint_hex or random.choice(STAR_COLORS)
            glyph = random.choice(("✦", "✧", "★"))
            f_sz = max(9, int(round((10 + 4 * layer) * size_mul)))
            ctrl = ft.Text(
                glyph,
                size=f_sz,
                color=col,
                left=x,
                top=y,
                rotate=random.uniform(0.0, math.tau),
            )
            return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, True

        if season == "romance":
            speed_y = random.uniform(22.0, 48.0) * (0.75 + 0.22 * layer)
            sway_amp = random.uniform(10.0, 20.0)
            sway_freq = random.uniform(0.65, 1.3)
            spin = random.uniform(-0.5, 0.5)
            base_alpha = random.uniform(0.60, 0.95)
            col = tint_hex or random.choice(HEART_COLORS)
            f_sz = max(10, int(round((11 + 4 * layer) * size_mul)))
            ctrl = ft.Text(
                "♥",
                size=f_sz,
                color=col,
                left=x,
                top=y,
                rotate=random.uniform(-0.4, 0.4),
            )
            return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, False

        # Зима (по умолчанию): боке / снежинки / смешанный
        speed_y = (22.0, 44.0, 72.0)[layer] * random.uniform(0.85, 1.25)
        sway_amp = (7.0, 13.0, 20.0)[layer] * random.uniform(0.8, 1.2)
        sway_freq = (0.8, 1.1, 1.4)[layer] * random.uniform(0.85, 1.15)
        base_alpha = (0.48, 0.72, 0.92)[layer]
        col = tint_hex or "#F0F7FF"

        use_crystal = (
            (winter_style == "crystals" and layer >= 1)
            or (winter_style == "mixed" and (layer == 2 or (layer == 1 and random.random() < 0.4)))
        )
        if use_crystal:
            spin = random.uniform(-0.85, 0.85)
            f_sz = max(10, int(round((10 + 4.5 * layer) * size_mul)))
            ctrl = ft.Text(
                random.choice(("❄", "❅")),
                size=f_sz,
                color=col,
                left=x,
                top=y,
                rotate=random.uniform(0.0, math.tau),
            )
        else:
            spin = 0.0
            diam = max(3.0, (3.4, 6.0, 9.5)[layer] * size_mul)
            is_bokeh = (winter_style == "bokeh" and layer >= 1) or (layer == 2)
            ctrl = ft.Container(
                width=diam,
                height=diam,
                border_radius=999,
                bgcolor=hex_with_alpha(col, 0.88 if not is_bokeh else 0.72),
                left=x,
                top=y,
                shadow=(
                    ft.BoxShadow(
                        blur_radius=diam * (1.8 if is_bokeh else 0.9),
                        spread_radius=0.5 if is_bokeh else 0.0,
                        color=hex_with_alpha(col, 0.65 if is_bokeh else 0.35),
                    )
                    if layer >= 1
                    else None
                ),
            )
        return ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, False

    def rebuild_particles() -> None:
        particles.clear()
        fx_stack.controls.clear()

        if not bool(prefs.get("particles_enabled", True)):
            fx_stack.visible = False
            return

        width, height = get_viewport()
        season = prefs.get("season", "winter")
        winter_style = prefs.get("winter_style", "mixed")
        density = max(12, min(64, int(prefs.get("particle_density", 28))))
        size_mul = float(prefs.get("particle_size", 1.0))
        tint_hex = resolve_tint_hex()

        for _ in range(density):
            layer = random.choices((0, 1, 2), weights=(0.45, 0.37, 0.18))[0]
            x = random.uniform(0.0, width)
            y = random.uniform(0.0, height)
            ctrl, speed_y, sway_amp, sway_freq, spin, base_alpha, twinkle = _build_particle_control(
                season=season,
                layer=layer,
                size_mul=size_mul,
                tint_hex=tint_hex,
                winter_style=winter_style,
                x=x,
                y=y,
            )
            particles.append(
                {
                    "ctrl": ctrl,
                    "x": x,
                    "y": y,
                    "layer": layer,
                    "speed_y": speed_y,
                    "sway_amp": sway_amp,
                    "sway_freq": sway_freq,
                    "phase": random.uniform(0.0, math.tau),
                    "angle": float(getattr(ctrl, "rotate", 0.0) or 0.0),
                    "spin": spin,
                    "base_alpha": base_alpha,
                    "twinkle": twinkle,
                }
            )
            fx_stack.controls.append(ctrl)

        fx_stack.visible = True

    # -------------------------------------------------------------------------
    # АВТОКОМПЛИТ (С ОПРЕДЕЛЕНИЕМ РЕДАКТИРУЕМОЙ СТРОКИ)
    # -------------------------------------------------------------------------
    suggestions_list = ft.Column(spacing=0)
    suggestions_card = ft.Container(
        content=suggestions_list,
        visible=False,
        border_radius=12,
        padding=4,
    )

    def apply_suggestion(key: str) -> None:
        tf = active_textfield[0]
        if not tf:
            return

        is_given = active_input_type[0] == "given"
        insert_text = f"{key} = " if is_given else key
        current_text = tf.value or ""

        if is_given:
            lines = current_text.split("\n")
            idx = min(active_line_idx[0], len(lines) - 1)
            line = lines[idx]
            match = re.search(r"\S+$", line)
            lines[idx] = (line[: match.start()] + insert_text) if match else (line + insert_text)
            new_val = "\n".join(lines)
            tf.value = new_val
            prev_given_text[0] = new_val
        else:
            tf.value = insert_text

        suggestions_card.visible = False
        tf.focus()
        page.update()

    def show_suggestions(e: ft.ControlEvent, input_type: str) -> None:
        active_input_type[0] = input_type
        active_textfield[0] = e.control
        text = e.control.value or ""

        if input_type == "given":
            idx = _find_edited_line_index(prev_given_text[0], text)
            active_line_idx[0] = idx
            prev_given_text[0] = text
            lines = text.split("\n")
            current_line = lines[idx] if idx < len(lines) else ""
            if "=" in current_line:
                suggestions_card.visible = False
                page.update()
                return
        else:
            active_line_idx[0] = 0
            current_line = text

        if not current_line.strip():
            suggestions_card.visible = False
            page.update()
            return

        match = re.search(r"\S+$", current_line)
        if not match:
            suggestions_card.visible = False
            page.update()
            return

        query = match.group().lower()
        matches = [
            (k, desc)
            for k, desc in UI_SUGGESTIONS.items()
            if query in k.lower() or query in desc.lower()
        ]
        matches.sort(
            key=lambda item: (0 if item[0].lower().startswith(query) else 1, len(item[0]))
        )

        if not matches:
            suggestions_card.visible = False
            page.update()
            return

        _, accent, _, _ = get_palette()
        suggestions_list.controls.clear()
        for key, desc in matches[:6]:
            suggestions_list.controls.append(
                ft.ListTile(
                    dense=True,
                    title=ft.Text(desc, size=13),
                    leading=ft.Icon(ft.Icons.BOLT, size=18, color=accent),
                    on_click=lambda _ev, k=key: apply_suggestion(k),
                )
            )

        suggestions_card.visible = True
        page.update()

    # -------------------------------------------------------------------------
    # ОСНОВНЫЕ КОНТРОЛЫ СОЛВЕРА
    # -------------------------------------------------------------------------
    title_icon = ft.Icon(ft.Icons.FUNCTIONS, size=26)
    title_text = ft.Text("Физический Солвер ЕГЭ", size=20, weight=ft.FontWeight.BOLD)
    subtitle_text = ft.Text("Детерминированный движок • МКТ, механика, кванты", size=12)

    given_input = ft.TextField(
        label="Дано (каждая величина с новой строки)",
        hint_text="Например:\nm = 28 г\nV = 30 л\nv_rms = 600 м/с",
        multiline=True,
        min_lines=4,
        max_lines=9,
        text_size=15,
        border_radius=12,
        on_change=lambda e: show_suggestions(e, "given"),
    )

    target_input = ft.TextField(
        label="Найти",
        hint_text="Например: p, A, v, U_stop...",
        text_size=15,
        border_radius=12,
        on_change=lambda e: show_suggestions(e, "target"),
    )

    process_dropdown = ft.Dropdown(
        label="Термодинамический процесс",
        value="none",
        border_radius=12,
        text_size=14,
        options=[ft.dropdown.Option(key, label) for key, label in PROCESS_OPTIONS],
    )

    def on_mode_change(e: ft.ControlEvent) -> None:
        solver_mode[0] = "ege" if e.control.value else "exact"
        mode_switch.label = "ЕГЭ (g = 10)" if e.control.value else "Точный (g = 9.81)"
        page.update()

    mode_switch = ft.Switch(
        label="ЕГЭ (g = 10)",
        value=True,
        on_change=on_mode_change,
    )

    result_column = ft.Column(spacing=10)

    def copy_text(text: str) -> None:
        try:
            page.set_clipboard(text)
            page.open(ft.SnackBar(ft.Text("Ответ скопирован в буфер обмена"), duration=1800))
        except Exception:
            pass

    def make_result_card(
        header: str,
        icon: str,
        body: ft.Control,
        border_color: str,
        bg_color: str,
        trailing: ft.Control | None = None,
    ) -> ft.Container:
        head_row: list[ft.Control] = [
            ft.Icon(icon, size=18, color=border_color),
            ft.Text(header, size=13, weight=ft.FontWeight.W_600, color=border_color, expand=True),
        ]
        if trailing is not None:
            head_row.append(trailing)
        return ft.Container(
            content=ft.Column([ft.Row(head_row, spacing=6), body], spacing=6),
            padding=14,
            border_radius=14,
            bgcolor=bg_color,
            border=ft.border.all(1.2, border_color),
        )

    def render_error(message: str) -> None:
        base, _, _, _ = get_palette()
        alpha = 0.14 if base.mode == ft.ThemeMode.DARK else 0.08
        result_column.controls.clear()
        result_column.controls.append(
            make_result_card(
                header="Ошибка / Диагностика",
                icon=ft.Icons.ERROR_OUTLINE,
                body=ft.Text(message, selectable=True, size=14, color=base.text),
                border_color="#FF5662",
                bg_color=hex_with_alpha("#FF5662", alpha),
            )
        )
        page.update()

    def solve_clicked(_e: ft.ControlEvent) -> None:
        suggestions_card.visible = False
        raw_given = (given_input.value or "").strip()
        target = (target_input.value or "").strip()

        if not raw_given:
            render_error("Заполните поле «Дано».")
            return
        if not target:
            render_error("Укажите искомую величину в поле «Найти».")
            return

        given_dict: dict[str, str] = {}
        skipped_lines: list[str] = []

        for raw_line in raw_given.split("\n"):
            line = raw_line.strip()
            if not line:
                continue
            if "=" not in line:
                skipped_lines.append(line)
                continue
            k, v = line.split("=", 1)
            if not k.strip() or not v.strip():
                skipped_lines.append(line)
                continue
            given_dict[k.strip()] = v.strip()

        if not given_dict:
            render_error("В поле «Дано» используйте формат «величина = значение» (например: m = 2 кг).")
            return

        selected_process = None if process_dropdown.value in (None, "", "none") else process_dropdown.value

        try:
            res = solver.solve_and_calculate(
                given_dict,
                target,
                mode=solver_mode[0],
                process=selected_process,
            )
        except Exception as exc:
            render_error(f"Непредвиденная ошибка расчёта:\n{exc}")
            return

        if res.get("error"):
            err_msg = str(res["error"])
            if skipped_lines:
                err_msg += "\n\nПропущены строки без «=»: " + "; ".join(skipped_lines)
            render_error(err_msg)
            return

        base, accent, _, _ = get_palette()
        fx_on = bool(prefs.get("particles_enabled", True))
        card_bg = hex_with_alpha(base.card_bg, 0.85 if fx_on else 1.0)
        ans_line = f"{res['target']} = {res['final_answer_str']}"

        result_column.controls.clear()

        meta_parts = [f"Режим: {'ЕГЭ' if res.get('mode') == 'ege' else 'Точный'}"]
        if res.get("process"):
            meta_parts.append(f"Процесс: {res['process']}")
        result_column.controls.append(
            make_result_card(
                header="Ответ",
                icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
                body=ft.Column(
                    [
                        ft.Text(ans_line, selectable=True, size=22, weight=ft.FontWeight.BOLD, color=base.text),
                        ft.Text(" • ".join(meta_parts), size=12, color=base.muted),
                    ],
                    spacing=4,
                ),
                border_color=accent,
                bg_color=hex_with_alpha(accent, 0.14 if base.mode == ft.ThemeMode.DARK else 0.09),
                trailing=ft.IconButton(
                    icon=ft.Icons.CONTENT_COPY,
                    icon_size=18,
                    tooltip="Скопировать ответ",
                    on_click=lambda _ev, txt=ans_line: copy_text(txt),
                ),
            )
        )

        if res.get("si_conversions"):
            si_text = "\n".join(f"• {line}" for line in res["si_conversions"])
            result_column.controls.append(
                make_result_card(
                    header="Перевод в СИ",
                    icon=ft.Icons.SWAP_HORIZ,
                    body=ft.Text(si_text, selectable=True, size=14, color=base.text),
                    border_color=hex_with_alpha(base.border, 0.9),
                    bg_color=card_bg,
                )
            )

        steps_text = "\n".join(res.get("steps", []))
        result_column.controls.append(
            make_result_card(
                header="Ход решения",
                icon=ft.Icons.FORMAT_LIST_NUMBERED,
                body=ft.Text(steps_text, selectable=True, size=14, color=base.text),
                border_color=hex_with_alpha(base.border, 0.9),
                bg_color=card_bg,
            )
        )

        all_warnings = list(res.get("warnings") or [])
        if skipped_lines:
            all_warnings.append(
                "Пропущены некорректные строки в «Дано» (нет «=»): " + "; ".join(skipped_lines)
            )
        if all_warnings:
            warn_text = "\n".join(f"• {w}" for w in all_warnings)
            result_column.controls.append(
                make_result_card(
                    header="Предупреждения",
                    icon=ft.Icons.WARNING_AMBER_ROUNDED,
                    body=ft.Text(warn_text, selectable=True, size=13, color=base.text),
                    border_color="#FFB84E",
                    bg_color=hex_with_alpha("#FFB84E", 0.14),
                )
            )

        page.update()

    def clear_clicked(_e: ft.ControlEvent) -> None:
        given_input.value = ""
        target_input.value = ""
        prev_given_text[0] = ""
        process_dropdown.value = "none"
        suggestions_card.visible = False
        result_column.controls.clear()
        page.update()

    def load_example(example: dict[str, str]) -> None:
        given_input.value = example["given"]
        prev_given_text[0] = example["given"]
        target_input.value = example["target"]
        process_dropdown.value = example["process"]
        suggestions_card.visible = False
        page.update()

    # -------------------------------------------------------------------------
    # ПАНЕЛЬ НАСТРОЕК: БАЗОВАЯ ТЕМА + HSV-ПЕРЕКРАСКА + SEASONS FLOW
    # -------------------------------------------------------------------------
    theme_buttons: dict[str, ft.OutlinedButton] = {}

    def select_theme(key: str) -> None:
        prefs["theme_key"] = key
        if not prefs.get("accent_custom"):
            h, s, v = hex_to_hsv(BASE_THEMES[key].accent)
            prefs["accent_h"] = h
            prefs["accent_s"] = s
            prefs["accent_v"] = v
            hue_slider.value = h
            sat_slider.value = s
            val_slider.value = v
        apply_ui_theme(rebuild_fx=True, save=True)

    for t_key, icon_name in (
        ("day", ft.Icons.LIGHT_MODE),
        ("night", ft.Icons.DARK_MODE),
        ("atmosphere", ft.Icons.AUTO_AWESOME),
    ):
        theme_buttons[t_key] = ft.OutlinedButton(
            text=BASE_THEMES[t_key].label,
            icon=icon_name,
            on_click=lambda _ev, k=t_key: select_theme(k),
        )

    # --- HSV-перекраска (Оттенок / Насыщенность / Яркость) ---
    color_preview_dot = ft.Container(
        width=26,
        height=26,
        border_radius=999,
    )
    color_hex_text = ft.Text("", size=13, weight=ft.FontWeight.W_600)
    color_hsv_text = ft.Text("", size=11)

    hue_bar = ft.Container(
        height=10,
        border_radius=999,
        gradient=ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=RAINBOW_GRADIENT_COLORS,
        ),
    )
    sat_bar = ft.Container(height=10, border_radius=999)
    val_bar = ft.Container(height=10, border_radius=999)

    hue_val_label = ft.Text("", size=11)
    sat_val_label = ft.Text("", size=11)
    val_val_label = ft.Text("", size=11)

    def _on_hsv_drag(channel: str, value: float) -> None:
        prefs["accent_custom"] = True
        prefs[channel] = float(value)
        apply_ui_theme(rebuild_fx=False, save=False)

    def _on_hsv_end(_e: ft.ControlEvent) -> None:
        need_fx = (
            prefs.get("particle_tint") == "accent"
            or prefs.get("garland_palette") == "accent"
        )
        apply_ui_theme(rebuild_fx=need_fx, save=True)

    def _reset_accent(_e: ft.ControlEvent) -> None:
        prefs["accent_custom"] = False
        base = BASE_THEMES.get(prefs.get("theme_key", "atmosphere"), BASE_THEMES["atmosphere"])
        h, s, v = hex_to_hsv(base.accent)
        prefs["accent_h"] = h
        prefs["accent_s"] = s
        prefs["accent_v"] = v
        hue_slider.value = h
        sat_slider.value = s
        val_slider.value = v
        apply_ui_theme(rebuild_fx=True, save=True)

    init_h = float(prefs.get("accent_h", 202.0))
    init_s = float(prefs.get("accent_s", 57.0))
    init_v = float(prefs.get("accent_v", 100.0))

    hue_slider = ft.Slider(
        min=0,
        max=360,
        divisions=360,
        value=init_h,
        on_change=lambda e: _on_hsv_drag("accent_h", e.control.value),
        on_change_end=_on_hsv_end,
    )
    sat_slider = ft.Slider(
        min=0,
        max=100,
        divisions=100,
        value=init_s,
        on_change=lambda e: _on_hsv_drag("accent_s", e.control.value),
        on_change_end=_on_hsv_end,
    )
    val_slider = ft.Slider(
        min=10,
        max=100,
        divisions=90,
        value=init_v,
        on_change=lambda e: _on_hsv_drag("accent_v", e.control.value),
        on_change_end=_on_hsv_end,
    )

    reset_accent_btn = ft.TextButton(
        text="Авто",
        icon=ft.Icons.REFRESH,
        on_click=_reset_accent,
    )

    hsv_picker_block = ft.Column(
        [
            ft.Row(
                [
                    color_preview_dot,
                    ft.Column([color_hex_text, color_hsv_text], spacing=1, expand=True),
                    reset_accent_btn,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
            ft.Column(
                [
                    ft.Row(
                        [ft.Text("Оттенок (цвет)", size=12, expand=True), hue_val_label],
                    ),
                    hue_bar,
                    hue_slider,
                ],
                spacing=2,
            ),
            ft.Column(
                [
                    ft.Row(
                        [ft.Text("Насыщенность", size=12, expand=True), sat_val_label],
                    ),
                    sat_bar,
                    sat_slider,
                ],
                spacing=2,
            ),
            ft.Column(
                [
                    ft.Row(
                        [ft.Text("Яркость", size=12, expand=True), val_val_label],
                    ),
                    val_bar,
                    val_slider,
                ],
                spacing=2,
            ),
        ],
        spacing=6,
    )

    # --- Контролы Seasons Flow ---
    def update_pref(key: str, value: Any, *, rebuild_fx: bool = True) -> None:
        prefs[key] = value
        apply_ui_theme(rebuild_fx=rebuild_fx, save=True)

    fx_particles_switch = ft.Switch(
        label="Падающие частицы",
        value=bool(prefs.get("particles_enabled", True)),
        on_change=lambda e: update_pref("particles_enabled", bool(e.control.value)),
    )

    fx_season_dd = ft.Dropdown(
        label="Тема частиц (Seasons Flow)",
        value=prefs.get("season", "winter"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in SEASON_LABELS.items()],
        on_change=lambda e: update_pref("season", e.control.value),
    )

    fx_winter_style_dd = ft.Dropdown(
        label="Стиль снега (Зима)",
        value=prefs.get("winter_style", "mixed"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in WINTER_STYLE_LABELS.items()],
        on_change=lambda e: update_pref("winter_style", e.control.value),
    )

    fx_density_dd = ft.Dropdown(
        label="Количество",
        value=str(int(prefs.get("particle_density", 28))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in DENSITY_OPTIONS],
        on_change=lambda e: update_pref("particle_density", int(e.control.value)),
    )

    fx_speed_dd = ft.Dropdown(
        label="Скорость",
        value=str(float(prefs.get("particle_speed", 1.0))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in SPEED_OPTIONS],
        on_change=lambda e: update_pref("particle_speed", float(e.control.value), rebuild_fx=False),
    )

    fx_wind_dd = ft.Dropdown(
        label="Ветер",
        value=str(float(prefs.get("particle_wind", 16.0))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in WIND_OPTIONS],
        on_change=lambda e: update_pref("particle_wind", float(e.control.value), rebuild_fx=False),
    )

    fx_size_dd = ft.Dropdown(
        label="Размер",
        value=str(float(prefs.get("particle_size", 1.0))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in SIZE_OPTIONS],
        on_change=lambda e: update_pref("particle_size", float(e.control.value)),
    )

    fx_opacity_dd = ft.Dropdown(
        label="Прозрачность",
        value=str(float(prefs.get("particle_opacity", 1.0))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in OPACITY_OPTIONS],
        on_change=lambda e: update_pref("particle_opacity", float(e.control.value), rebuild_fx=False),
    )

    fx_tint_dd = ft.Dropdown(
        label="Оттенок частиц",
        value=prefs.get("particle_tint", "auto"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in PARTICLE_TINT_LABELS.items()],
        on_change=lambda e: update_pref("particle_tint", e.control.value),
    )

    fx_fps_dd = ft.Dropdown(
        label="Частота обновления",
        value=str(int(prefs.get("fps_cap", 20))),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in FPS_OPTIONS],
        on_change=lambda e: update_pref("fps_cap", int(e.control.value), rebuild_fx=False),
    )

    fx_decor_switch = ft.Switch(
        label="Сезонный декор панелей",
        value=bool(prefs.get("decor_enabled", True)),
        on_change=lambda e: update_pref("decor_enabled", bool(e.control.value)),
    )

    fx_decor_style_dd = ft.Dropdown(
        label="Стиль декора",
        value=prefs.get("decor_style", "cap_garland"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in DECOR_STYLE_LABELS.items()],
        on_change=lambda e: update_pref("decor_style", e.control.value),
    )

    fx_palette_dd = ft.Dropdown(
        label="Цвета гирлянды",
        value=prefs.get("garland_palette", "assorted"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in GARLAND_PALETTE_LABELS.items()],
        on_change=lambda e: update_pref("garland_palette", e.control.value),
    )

    particles_sub_block = ft.Column(
        [
            fx_season_dd,
            fx_winter_style_dd,
            ft.Row(
                [
                    ft.Container(fx_density_dd, expand=True),
                    ft.Container(fx_speed_dd, expand=True),
                ],
                spacing=8,
            ),
            ft.Row(
                [
                    ft.Container(fx_wind_dd, expand=True),
                    ft.Container(fx_size_dd, expand=True),
                ],
                spacing=8,
            ),
            ft.Row(
                [
                    ft.Container(fx_opacity_dd, expand=True),
                    ft.Container(fx_fps_dd, expand=True),
                ],
                spacing=8,
            ),
            fx_tint_dd,
        ],
        spacing=8,
    )

    decor_sub_block = ft.Column(
        [
            fx_decor_style_dd,
            fx_palette_dd,
        ],
        spacing=8,
    )

    settings_panel = ft.Container(
        visible=False,
        padding=14,
        border_radius=16,
        content=ft.Column(
            [
                ft.Text("Оформление и перекраска", size=14, weight=ft.FontWeight.BOLD),
                ft.Row(list(theme_buttons.values()), wrap=True, spacing=6),
                ft.Divider(height=8),
                ft.Text("Цвет акцента (HSV)", size=13, weight=ft.FontWeight.W_600),
                hsv_picker_block,
                ft.Divider(height=8),
                ft.Text("Атмосфера • Seasons Flow", size=13, weight=ft.FontWeight.W_600),
                fx_particles_switch,
                particles_sub_block,
                ft.Divider(height=8),
                fx_decor_switch,
                decor_sub_block,
            ],
            spacing=8,
        ),
    )

    def toggle_settings(_e: ft.ControlEvent) -> None:
        settings_open[0] = not settings_open[0]
        settings_panel.visible = settings_open[0]
        page.update()

    settings_btn = ft.IconButton(
        icon=ft.Icons.PALETTE_OUTLINED,
        tooltip="Темы, цвет HSV и Seasons Flow",
        on_click=toggle_settings,
    )

    # -------------------------------------------------------------------------
    # КАРТОЧКИ ОСНОВНОГО ЭКРАНА
    # -------------------------------------------------------------------------
    snow_cap_strip = ft.Container(
        height=5,
        border_radius=999,
        visible=False,
        margin=ft.margin.only(bottom=4),
    )

    header_card = ft.Container(
        padding=ft.padding.symmetric(horizontal=16, vertical=12),
        border_radius=18,
        content=ft.Column(
            [
                snow_cap_strip,
                garland_bar,
                ft.Row(
                    [
                        title_icon,
                        ft.Column([title_text, subtitle_text], spacing=2, expand=True),
                        settings_btn,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=4,
        ),
    )

    header_wrapper = ft.Column(
        [
            header_card,
            icicles_bar,
        ],
        spacing=0,
    )

    examples_row = ft.Row(
        controls=[
            ft.TextButton(
                text=ex["title"],
                on_click=lambda _ev, item=ex: load_example(item),
            )
            for ex in EXAMPLE_TASKS
        ],
        scroll=ft.ScrollMode.AUTO,
        spacing=2,
    )

    solve_btn = ft.ElevatedButton(
        text="Решить",
        icon=ft.Icons.CALCULATE,
        on_click=solve_clicked,
        height=48,
        expand=True,
    )
    clear_btn = ft.OutlinedButton(
        text="Очистить",
        icon=ft.Icons.DELETE_OUTLINE,
        on_click=clear_clicked,
        height=48,
    )

    input_card = ft.Container(
        padding=16,
        border_radius=18,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("Примеры:", size=12),
                        ft.Container(examples_row, expand=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
                given_input,
                target_input,
                suggestions_card,
                process_dropdown,
                ft.Row(
                    [mode_switch],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row([solve_btn, clear_btn], spacing=10),
            ],
            spacing=12,
        ),
    )

    # -------------------------------------------------------------------------
    # ПРИМЕНЕНИЕ ТЕМЫ И HSV К КОНТРОЛАМ
    # -------------------------------------------------------------------------
    def update_hsv_visuals(base, accent: str) -> None:
        if prefs.get("accent_custom"):
            h = float(prefs.get("accent_h", 202.0))
            s = float(prefs.get("accent_s", 57.0))
            v = float(prefs.get("accent_v", 100.0))
        else:
            h, s, v = hex_to_hsv(accent)

        color_preview_dot.bgcolor = accent
        color_preview_dot.border = ft.border.all(1.5, base.text)
        color_preview_dot.shadow = ft.BoxShadow(
            blur_radius=10,
            color=hex_with_alpha(accent, 0.55),
        )
        mode_tag = "Кастом" if prefs.get("accent_custom") else "Авто"
        color_hex_text.value = f"{accent} ({mode_tag})"
        color_hex_text.color = base.text
        color_hsv_text.value = f"H: {int(round(h))}° • S: {int(round(s))}% • V: {int(round(v))}%"
        color_hsv_text.color = base.muted

        hue_val_label.value = f"{int(round(h))}°"
        hue_val_label.color = base.muted
        sat_val_label.value = f"{int(round(s))}%"
        sat_val_label.color = base.muted
        val_val_label.value = f"{int(round(v))}%"
        val_val_label.color = base.muted

        sat_bar.gradient = ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[hsv_to_hex(h, 0.0, v), hsv_to_hex(h, 100.0, v)],
        )
        val_bar.gradient = ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[hsv_to_hex(h, s, 10.0), hsv_to_hex(h, s, 100.0)],
        )

        pure_hue = hsv_to_hex(h, 100.0, 100.0)
        hue_slider.active_color = pure_hue
        hue_slider.thumb_color = pure_hue
        sat_slider.active_color = accent
        sat_slider.thumb_color = accent
        val_slider.active_color = accent
        val_slider.thumb_color = accent

    def apply_ui_theme(*, rebuild_fx: bool = True, save: bool = True) -> None:
        theme, base = build_flet_theme(prefs)
        _, accent, accent_soft, on_accent = get_palette()

        page.theme_mode = base.mode
        page.theme = theme
        page.bgcolor = base.bg
        if save:
            save_theme_prefs(page, prefs)

        fx_on = bool(prefs.get("particles_enabled", True))
        decor_on = bool(prefs.get("decor_enabled", True))
        decor_style = prefs.get("decor_style", "cap_garland")
        season = prefs.get("season", "winter")

        card_bg = hex_with_alpha(base.card_bg, 0.84 if fx_on else 1.0)
        surface_bg = hex_with_alpha(base.surface, 0.90 if fx_on else 1.0)

        border_col = base.border
        header_gradient = None
        card_shadow = None

        if decor_on:
            if decor_style == "frost_icicles":
                border_col = "#A8DCFF"
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[hex_with_alpha("#7FD0FF", 0.28), card_bg],
                )
                card_shadow = ft.BoxShadow(
                    blur_radius=14,
                    color=hex_with_alpha("#7FD0FF", 0.24),
                )
            elif decor_style == "warm_garland":
                border_col = "#FFD058"
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[hex_with_alpha("#FFD058", 0.18), card_bg],
                )
                card_shadow = ft.BoxShadow(
                    blur_radius=14,
                    color=hex_with_alpha("#FFD058", 0.20),
                )
            elif decor_style == "frost_rim":
                border_col = hex_with_alpha(accent, 0.85)
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[hex_with_alpha(accent, 0.18), card_bg],
                )
                card_shadow = ft.BoxShadow(
                    blur_radius=12,
                    color=hex_with_alpha(accent, 0.18),
                )
            else:  # cap_garland
                border_col = hex_with_alpha("#9FD8FF", 0.85)
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[hex_with_alpha("#80D6FF", 0.22), card_bg],
                )
                card_shadow = ft.BoxShadow(
                    blur_radius=12,
                    color=hex_with_alpha("#6ECCFF", 0.20),
                )

        # Снежная шапка сверху карточки
        snow_cap_strip.visible = decor_on and decor_style in ("cap_garland", "frost_icicles")
        snow_cap_strip.gradient = ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[
                hex_with_alpha("#FFFFFF", 0.18),
                hex_with_alpha("#FFFFFF", 0.95),
                hex_with_alpha("#BCE2FF", 0.95),
                hex_with_alpha("#FFFFFF", 0.18),
            ],
        )

        # Обновление видимости подблоков настроек
        particles_sub_block.visible = fx_on
        fx_winter_style_dd.visible = fx_on and season == "winter"
        decor_sub_block.visible = decor_on
        fx_palette_dd.visible = decor_on and decor_style in ("cap_garland", "warm_garland")

        # Шапка и карточки
        title_icon.name = ft.Icons.AC_UNIT if (fx_on and season == "winter") else ft.Icons.FUNCTIONS
        title_icon.color = accent
        title_text.color = base.text
        subtitle_text.color = base.muted
        settings_btn.icon_color = accent

        header_card.bgcolor = card_bg
        header_card.gradient = header_gradient
        header_card.border = ft.border.all(1.3 if decor_on else 1.0, border_col)
        header_card.shadow = card_shadow

        settings_panel.bgcolor = surface_bg
        settings_panel.border = ft.border.all(1.2 if decor_on else 1.0, border_col)

        input_card.bgcolor = card_bg
        input_card.border = ft.border.all(1.2 if decor_on else 1.0, border_col)
        input_card.shadow = card_shadow

        suggestions_card.bgcolor = surface_bg
        suggestions_card.border = ft.border.all(1.0, accent)

        for tf in (given_input, target_input):
            tf.border_color = border_col
            tf.focused_border_color = accent
            tf.color = base.text

        process_dropdown.border_color = border_col
        process_dropdown.focused_border_color = accent

        solve_btn.bgcolor = accent
        solve_btn.color = on_accent

        for k, btn in theme_buttons.items():
            active = k == base.key
            btn.style = ft.ButtonStyle(
                bgcolor=accent_soft if active else None,
                side=ft.BorderSide(1.5 if active else 1.0, accent if active else base.border),
            )

        update_hsv_visuals(base, accent)

        if rebuild_fx:
            rebuild_garland_and_icicles()
            rebuild_particles()

        page.update()

    # -------------------------------------------------------------------------
    # ФОНОВАЯ АНИМАЦИЯ SEASONS FLOW
    # -------------------------------------------------------------------------
    async def animate_fx() -> None:
        t = 0.0
        while is_alive[0]:
            fps = max(12, min(30, int(prefs.get("fps_cap", 20))))
            dt = 1.0 / float(fps)
            await asyncio.sleep(dt)

            fx_active = fx_stack.visible and bool(particles)
            garland_active = garland_bar.visible and bool(garland_bulbs)
            if not fx_active and not garland_active:
                await asyncio.sleep(0.25)
                continue

            t += dt

            # Плавное мерцание гирлянды
            if garland_active:
                wave_even = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.6))
                wave_odd = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.6 - 2.2))
                for idx, bulb in enumerate(garland_bulbs):
                    bulb.opacity = wave_even if idx % 2 == 0 else wave_odd
                try:
                    garland_bar.update()
                except Exception:
                    break

            # Обновление физики частиц
            if fx_active:
                width, height = get_viewport()
                season = prefs.get("season", "winter")
                speed_mul = float(prefs.get("particle_speed", 1.0))
                wind_base = float(prefs.get("particle_wind", 16.0))
                op_mul = float(prefs.get("particle_opacity", 1.0))

                # Синусоидальные порывы ветра из Seasons Flow
                wind_gust = (
                    wind_base * (0.68 + 0.32 * math.sin(t * 0.45))
                    if wind_base > 0.0
                    else 0.0
                )
                rain_angle = -math.atan2(wind_gust, 260.0) if season == "rain" else 0.0

                top_fade = height * 0.06
                bot_start = height * 0.89
                inv_bot = 1.0 / max(1.0, height - bot_start)

                for p in particles:
                    layer_k = 0.50 + 0.28 * p["layer"]
                    sway = (
                        math.sin(t * p["sway_freq"] + p["phase"]) * p["sway_amp"]
                        if p["sway_amp"] > 0.0
                        else 0.0
                    )
                    p["y"] += p["speed_y"] * speed_mul * dt
                    p["x"] += (wind_gust * layer_k + sway * 0.45) * dt

                    if p["y"] > height + 24.0:
                        p["y"] = -18.0
                        p["x"] = random.uniform(-16.0, width + 16.0)
                    elif p["x"] > width + 24.0:
                        p["x"] = -18.0
                    elif p["x"] < -24.0:
                        p["x"] = width + 18.0

                    # Плавное появление сверху и исчезновение снизу
                    fy = p["y"]
                    edge_fade = 1.0
                    if fy < top_fade:
                        edge_fade = fy / top_fade if fy > 0.0 else 0.0
                    elif fy > bot_start:
                        edge_fade = max(0.0, 1.0 - (fy - bot_start) * inv_bot)

                    twinkle_mul = (
                        0.55 + 0.45 * math.sin(t * 3.0 + p["phase"])
                        if p["twinkle"]
                        else 1.0
                    )
                    alpha = max(0.0, min(1.0, p["base_alpha"] * edge_fade * op_mul * twinkle_mul))

                    ctrl = p["ctrl"]
                    ctrl.left = p["x"]
                    ctrl.top = fy
                    ctrl.opacity = alpha

                    if season == "rain":
                        ctrl.rotate = rain_angle
                    elif p["spin"] != 0.0:
                        p["angle"] = (p["angle"] + p["spin"] * dt) % math.tau
                        ctrl.rotate = p["angle"]

                try:
                    fx_stack.update()
                except Exception:
                    break

    def on_resized(_e: ft.ControlEvent) -> None:
        if fx_stack.visible and particles:
            w, h = get_viewport()
            for p in particles:
                if p["x"] > w + 24.0:
                    p["x"] = random.uniform(0.0, w)
                if p["y"] > h + 24.0:
                    p["y"] = random.uniform(0.0, h)

    def on_disconnect(_e: ft.ControlEvent) -> None:
        is_alive[0] = False

    page.on_resized = on_resized
    page.on_disconnect = on_disconnect

    # -------------------------------------------------------------------------
    # СБОРКА ЭКРАНА
    # -------------------------------------------------------------------------
    content_scroll = ft.Column(
        controls=[
            header_wrapper,
            settings_panel,
            input_card,
            result_column,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    root = ft.Stack(
        controls=[
            fx_stack,
            ft.SafeArea(
                content=ft.Container(
                    content=content_scroll,
                    padding=ft.padding.symmetric(horizontal=14, vertical=10),
                    expand=True,
                ),
                expand=True,
            ),
        ],
        expand=True,
    )

    page.add(root)
    apply_ui_theme(rebuild_fx=True, save=False)
    page.run_task(animate_fx)


if __name__ == "__main__":
    ft.app(target=main)
