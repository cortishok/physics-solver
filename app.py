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
    ACCENT_PRESETS,
    GARLAND_PALETTES,
    SNOW_COLOR_PRESETS,
    THEMES,
    build_flet_theme,
    load_theme_prefs,
    save_theme_prefs,
)
from variables import UI_SUGGESTIONS


FESTIVE_STYLE_LABELS: dict[str, str] = {
    "garland": "Снежная шапка + гирлянда",
    "frost": "Морозная (лёд и иней)",
    "warm": "Тёплая гирлянда",
    "aurora": "Северное сияние",
}

GARLAND_PALETTE_LABELS: dict[str, str] = {
    "assorted": "Новогоднее ассорти",
    "gold": "Тёплое золото",
    "neon": "Ледяной неон",
}

SNOW_COLOR_LABELS: dict[str, str] = {
    "auto": "Авто (по теме)",
    "white": "Белый",
    "ice": "Ледяной голубой",
    "warm": "Тёплый новогодний",
}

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


def _hex_with_alpha(hex_color: str, alpha: float) -> str:
    """Преобразует #RRGGBB + alpha [0..1] в #AARRGGBB для Flet."""
    h = hex_color.lstrip("#")
    if len(h) == 8:
        h = h[2:]
    if len(h) != 6:
        return hex_color
    a = max(0, min(255, int(round(alpha * 255))))
    return f"#{a:02X}{h.upper()}"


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
        page.window.height = 840
        page.window.min_width = 360
        page.window.min_height = 600
    except Exception:
        pass

    prefs: dict[str, Any] = load_theme_prefs(page)
    is_alive = [True]

    # Состояние физики и автокомплита
    solver_mode = ["ege"]  # "ege" | "exact"
    active_input_type: list[str | None] = [None]
    active_textfield: list[ft.TextField | None] = [None]
    active_line_idx = [0]
    prev_given_text = [""]
    settings_open = [False]

    # Состояние анимации снега и гирлянды
    snow_particles: list[dict[str, Any]] = []
    snow_stack = ft.Stack(expand=True)
    garland_bulbs: list[ft.Container] = []
    garland_bar = ft.Container(visible=False, padding=ft.padding.only(top=4, bottom=2))

    # -------------------------------------------------------------------------
    # ХЕЛПЕРЫ ТЕКУЩЕЙ ПАЛИТРЫ
    # -------------------------------------------------------------------------
    def get_palette():
        _, base = build_flet_theme(prefs)
        accent = prefs.get("accent") or base.accent
        is_ny = base.key == "newyear"
        style = prefs.get("festive_style", "garland") if is_ny else "none"
        return base, accent, is_ny, style

    def resolve_snow_hex() -> str:
        base, _, _, _ = get_palette()
        key = prefs.get("snow_color", "auto")
        if key == "auto":
            return base.snow_color
        return SNOW_COLOR_PRESETS.get(key, "#FFFFFF")

    def resolve_garland_colors() -> tuple[str, ...]:
        pal_key = prefs.get("garland_palette", "assorted")
        return GARLAND_PALETTES.get(pal_key, GARLAND_PALETTES["assorted"])

    def rebuild_garland() -> None:
        _, _, is_ny, style = get_palette()
        show = is_ny and bool(prefs.get("garland_enabled", True)) and style in ("garland", "warm")
        garland_bulbs.clear()

        if not show:
            garland_bar.visible = False
            garland_bar.content = None
            return

        colors = resolve_garland_colors()
        count = 12
        for i in range(count):
            c = colors[i % len(colors)]
            bulb = ft.Container(
                width=9,
                height=13,
                border_radius=999,
                bgcolor=c,
                opacity=0.85,
                margin=ft.margin.only(top=(i % 2) * 3),
                shadow=ft.BoxShadow(
                    blur_radius=10,
                    spread_radius=1,
                    color=_hex_with_alpha(c, 0.75),
                ),
            )
            garland_bulbs.append(bulb)

        garland_bar.content = ft.Row(
            controls=garland_bulbs,
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            spacing=2,
        )
        garland_bar.visible = True

    def rebuild_snow() -> None:
        _, _, is_ny, _ = get_palette()
        snow_particles.clear()
        snow_stack.controls.clear()

        if not (is_ny and bool(prefs.get("snow_enabled", True))):
            snow_stack.visible = False
            return

        width = float(page.width or 480)
        height = float(page.height or 840)
        density = int(prefs.get("snow_density", 36))
        density = max(12, min(70, density))
        size_mul = float(prefs.get("snow_size", 1.0))
        base_opacity = float(prefs.get("snow_opacity", 0.75))
        color = resolve_snow_hex()

        for _ in range(density):
            layer = random.choices((0, 1, 2), weights=(0.5, 0.35, 0.15))[0]
            base_r = (3.5, 5.5, 8.0)[layer] * size_mul
            speed_y = random.uniform(22.0, 38.0) * (0.7 + 0.45 * layer)
            alpha = max(0.18, min(0.95, base_opacity * (0.55 + 0.22 * layer)))
            x = random.uniform(0.0, width)
            y = random.uniform(0.0, height)
            is_crystal = layer == 2 and random.random() < 0.65

            if is_crystal:
                ctrl: ft.Control = ft.Text(
                    "❄",
                    size=max(9, int(base_r * 1.7)),
                    color=_hex_with_alpha(color, alpha),
                    left=x,
                    top=y,
                )
            else:
                ctrl = ft.Container(
                    width=base_r,
                    height=base_r,
                    border_radius=999,
                    bgcolor=_hex_with_alpha(color, alpha),
                    left=x,
                    top=y,
                    shadow=(
                        ft.BoxShadow(
                            blur_radius=base_r * 1.4,
                            color=_hex_with_alpha(color, alpha * 0.6),
                        )
                        if layer >= 1
                        else None
                    ),
                )

            snow_particles.append(
                {
                    "ctrl": ctrl,
                    "x": x,
                    "y": y,
                    "layer": layer,
                    "speed_y": speed_y,
                    "sway_amp": random.uniform(8.0, 22.0),
                    "sway_freq": random.uniform(0.6, 1.5),
                    "phase": random.uniform(0.0, math.tau),
                }
            )
            snow_stack.controls.append(ctrl)

        snow_stack.visible = True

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
        # Приоритет тем, что начинаются с введённого префикса
        matches.sort(key=lambda item: (0 if item[0].lower().startswith(query) else 1, len(item[0])))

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
        head_row = [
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
        base, _, is_ny, _ = get_palette()
        err_bg = _hex_with_alpha("#FF5662", 0.14 if is_ny or base.mode == ft.ThemeMode.DARK else 0.08)
        result_column.controls.clear()
        result_column.controls.append(
            make_result_card(
                header="Ошибка / Диагностика",
                icon=ft.Icons.ERROR_OUTLINE,
                body=ft.Text(message, selectable=True, size=14, color=base.text),
                border_color="#FF5662",
                bg_color=err_bg,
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

        base, accent, is_ny, _ = get_palette()
        card_alpha = 0.86 if is_ny else 1.0
        card_bg = _hex_with_alpha(base.card_bg, card_alpha)
        ans_line = f"{res['target']} = {res['final_answer_str']}"

        result_column.controls.clear()

        # 1. Итоговый ответ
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
                bg_color=_hex_with_alpha(accent, 0.14 if is_ny or base.mode == ft.ThemeMode.DARK else 0.09),
                trailing=ft.IconButton(
                    icon=ft.Icons.CONTENT_COPY,
                    icon_size=18,
                    tooltip="Скопировать ответ",
                    on_click=lambda _ev, txt=ans_line: copy_text(txt),
                ),
            )
        )

        # 2. Перевод в СИ
        if res.get("si_conversions"):
            si_text = "\n".join(f"• {line}" for line in res["si_conversions"])
            result_column.controls.append(
                make_result_card(
                    header="Перевод в СИ",
                    icon=ft.Icons.SWAP_HORIZ,
                    body=ft.Text(si_text, selectable=True, size=14, color=base.text),
                    border_color=_hex_with_alpha(base.border, 0.9),
                    bg_color=card_bg,
                )
            )

        # 3. Ход решения
        steps_text = "\n".join(res.get("steps", []))
        result_column.controls.append(
            make_result_card(
                header="Ход решения",
                icon=ft.Icons.FORMAT_LIST_NUMBERED,
                body=ft.Text(steps_text, selectable=True, size=14, color=base.text),
                border_color=_hex_with_alpha(base.border, 0.9),
                bg_color=card_bg,
            )
        )

        # 4. Предупреждения (второй корень, пропущенные строки)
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
                    bg_color=_hex_with_alpha("#FFB84E", 0.14),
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
    # ПАНЕЛЬ НАСТРОЕК ТЕМЫ И НОВОГОДНЕГО ОФОРМЛЕНИЯ
    # -------------------------------------------------------------------------
    theme_buttons: dict[str, ft.OutlinedButton] = {}

    def select_theme(key: str) -> None:
        prefs["theme_key"] = key
        apply_ui_theme(rebuild_fx=True)

    for t_key, icon_name in (
        ("day", ft.Icons.LIGHT_MODE),
        ("night", ft.Icons.DARK_MODE),
        ("newyear", ft.Icons.AC_UNIT),
    ):
        theme_buttons[t_key] = ft.OutlinedButton(
            text=THEMES[t_key].label,
            icon=icon_name,
            on_click=lambda _ev, k=t_key: select_theme(k),
        )

    accent_row = ft.Row(spacing=8, wrap=True)

    def build_accent_swatches() -> None:
        base, current_accent, _, _ = get_palette()
        accent_row.controls.clear()

        # Кнопка «По умолчанию для темы»
        is_default = prefs.get("accent") is None
        accent_row.controls.append(
            ft.Container(
                content=ft.Text("Авто", size=11, weight=ft.FontWeight.W_600, color=base.text),
                padding=ft.padding.symmetric(horizontal=10, vertical=6),
                border_radius=999,
                bgcolor=base.accent_soft if is_default else "transparent",
                border=ft.border.all(1.5 if is_default else 1.0, base.accent if is_default else base.border),
                on_click=lambda _ev: set_accent(None),
            )
        )

        for label, hex_c in ACCENT_PRESETS:
            selected = prefs.get("accent") == hex_c
            accent_row.controls.append(
                ft.Container(
                    width=28,
                    height=28,
                    border_radius=999,
                    bgcolor=hex_c,
                    tooltip=label,
                    border=ft.border.all(2.5, "#FFFFFF" if selected else "transparent"),
                    shadow=(
                        ft.BoxShadow(blur_radius=8, color=_hex_with_alpha(hex_c, 0.7))
                        if selected
                        else None
                    ),
                    on_click=lambda _ev, c=hex_c: set_accent(c),
                )
            )

    def set_accent(hex_color: str | None) -> None:
        prefs["accent"] = hex_color
        apply_ui_theme(rebuild_fx=False)

    def update_pref(key: str, value: Any, *, rebuild_fx: bool = True) -> None:
        prefs[key] = value
        apply_ui_theme(rebuild_fx=rebuild_fx)

    ny_snow_switch = ft.Switch(
        label="Падающий снег",
        value=bool(prefs.get("snow_enabled", True)),
        on_change=lambda e: update_pref("snow_enabled", bool(e.control.value)),
    )
    ny_garland_switch = ft.Switch(
        label="Гирлянда в шапке",
        value=bool(prefs.get("garland_enabled", True)),
        on_change=lambda e: update_pref("garland_enabled", bool(e.control.value)),
    )
    ny_style_dd = ft.Dropdown(
        label="Стиль оформления",
        value=prefs.get("festive_style", "garland"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in FESTIVE_STYLE_LABELS.items()],
        on_change=lambda e: update_pref("festive_style", e.control.value),
    )
    ny_palette_dd = ft.Dropdown(
        label="Цвета гирлянды",
        value=prefs.get("garland_palette", "assorted"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in GARLAND_PALETTE_LABELS.items()],
        on_change=lambda e: update_pref("garland_palette", e.control.value),
    )
    ny_snow_color_dd = ft.Dropdown(
        label="Цвет снега",
        value=prefs.get("snow_color", "auto"),
        border_radius=10,
        text_size=13,
        options=[ft.dropdown.Option(k, v) for k, v in SNOW_COLOR_LABELS.items()],
        on_change=lambda e: update_pref("snow_color", e.control.value),
    )
    ny_density_dd = ft.Dropdown(
        label="Плотность снега",
        value=str(int(prefs.get("snow_density", 36))),
        border_radius=10,
        text_size=13,
        options=[
            ft.dropdown.Option("18", "Лёгкий"),
            ft.dropdown.Option("36", "Средний"),
            ft.dropdown.Option("58", "Сильный"),
        ],
        on_change=lambda e: update_pref("snow_density", int(e.control.value)),
    )
    ny_speed_dd = ft.Dropdown(
        label="Скорость",
        value=str(float(prefs.get("snow_speed", 1.0))),
        border_radius=10,
        text_size=13,
        options=[
            ft.dropdown.Option("0.6", "Медленно"),
            ft.dropdown.Option("1.0", "Обычно"),
            ft.dropdown.Option("1.55", "Быстро"),
        ],
        on_change=lambda e: update_pref("snow_speed", float(e.control.value), rebuild_fx=False),
    )
    ny_wind_dd = ft.Dropdown(
        label="Ветер",
        value=str(float(prefs.get("snow_wind", 18.0))),
        border_radius=10,
        text_size=13,
        options=[
            ft.dropdown.Option("0.0", "Штиль"),
            ft.dropdown.Option("18.0", "Лёгкий бриз"),
            ft.dropdown.Option("48.0", "Метель"),
        ],
        on_change=lambda e: update_pref("snow_wind", float(e.control.value), rebuild_fx=False),
    )

    ny_controls_block = ft.Column(
        [
            ft.Divider(height=10),
            ft.Text("Новогодние эффекты", size=13, weight=ft.FontWeight.W_600),
            ft.Row([ny_snow_switch, ny_garland_switch], wrap=True),
            ny_style_dd,
            ny_palette_dd,
            ny_snow_color_dd,
            ft.Row(
                [
                    ft.Container(ny_density_dd, expand=True),
                    ft.Container(ny_speed_dd, expand=True),
                    ft.Container(ny_wind_dd, expand=True),
                ],
                spacing=8,
            ),
        ],
        spacing=8,
        visible=False,
    )

    settings_panel = ft.Container(
        visible=False,
        padding=14,
        border_radius=16,
        content=ft.Column(
            [
                ft.Text("Оформление и цвета", size=14, weight=ft.FontWeight.BOLD),
                ft.Row(list(theme_buttons.values()), wrap=True, spacing=6),
                ft.Text("Акцентный цвет", size=12),
                accent_row,
                ny_controls_block,
            ],
            spacing=10,
        ),
    )

    def toggle_settings(_e: ft.ControlEvent) -> None:
        settings_open[0] = not settings_open[0]
        settings_panel.visible = settings_open[0]
        page.update()

    settings_btn = ft.IconButton(
        icon=ft.Icons.PALETTE_OUTLINED,
        tooltip="Темы и новогоднее оформление",
        on_click=toggle_settings,
    )

    # -------------------------------------------------------------------------
    # КАРТОЧКИ ОСНОВНОГО ЭКРАНА
    # -------------------------------------------------------------------------
    snow_cap_strip = ft.Container(
        height=4,
        border_radius=999,
        visible=False,
        margin=ft.margin.only(bottom=6),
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
    # ПРИМЕНЕНИЕ ТЕМЫ К КОНТРОЛАМ
    # -------------------------------------------------------------------------
    def apply_ui_theme(*, rebuild_fx: bool = True) -> None:
        theme, base = build_flet_theme(prefs)
        _, accent, is_ny, style = get_palette()

        page.theme_mode = base.mode
        page.theme = theme
        page.bgcolor = base.bg
        save_theme_prefs(page, prefs)

        # Полупрозрачность карточек в новогоднем режиме, чтобы был виден снег на фоне
        card_bg = _hex_with_alpha(base.card_bg, 0.86 if is_ny else 1.0)
        surface_bg = _hex_with_alpha(base.surface, 0.90 if is_ny else 1.0)

        # Стилизация рамок и градиентов под выбранный новогодний стиль
        header_gradient = None
        border_col = base.border
        card_shadow = None

        if is_ny:
            if style == "frost":
                border_col = "#A8DCFF"
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[_hex_with_alpha("#7FD0FF", 0.28), card_bg],
                )
                card_shadow = ft.BoxShadow(blur_radius=14, color=_hex_with_alpha("#7FD0FF", 0.25))
            elif style == "warm":
                border_col = "#FFD058"
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[_hex_with_alpha("#FFD058", 0.18), card_bg],
                )
                card_shadow = ft.BoxShadow(blur_radius=14, color=_hex_with_alpha("#FFD058", 0.20))
            elif style == "aurora":
                border_col = "#62EEE0"
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_left,
                    end=ft.alignment.bottom_right,
                    colors=[
                        _hex_with_alpha("#52E898", 0.22),
                        _hex_with_alpha("#4CC9F0", 0.22),
                        card_bg,
                    ],
                )
                card_shadow = ft.BoxShadow(blur_radius=16, color=_hex_with_alpha("#62EEE0", 0.25))
            else:  # garland
                border_col = _hex_with_alpha("#9FD8FF", 0.85)
                header_gradient = ft.LinearGradient(
                    begin=ft.alignment.top_center,
                    end=ft.alignment.bottom_center,
                    colors=[_hex_with_alpha("#80D6FF", 0.22), card_bg],
                )
                card_shadow = ft.BoxShadow(blur_radius=12, color=_hex_with_alpha("#6ECCFF", 0.20))

        # Снежная шапка (тонкая морозная кромка сверху карточки)
        snow_cap_strip.visible = is_ny and style in ("garland", "frost")
        snow_cap_strip.gradient = ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[
                _hex_with_alpha("#FFFFFF", 0.15),
                _hex_with_alpha("#FFFFFF", 0.92),
                _hex_with_alpha("#BCE2FF", 0.92),
                _hex_with_alpha("#FFFFFF", 0.15),
            ],
        )

        # Обновление карточек и текстов
        title_icon.name = ft.Icons.AC_UNIT if is_ny else ft.Icons.FUNCTIONS
        title_icon.color = accent
        title_text.color = base.text
        subtitle_text.color = base.muted
        settings_btn.icon_color = accent

        header_card.bgcolor = card_bg
        header_card.gradient = header_gradient
        header_card.border = ft.border.all(1.3 if is_ny else 1.0, border_col)
        header_card.shadow = card_shadow

        settings_panel.bgcolor = surface_bg
        settings_panel.border = ft.border.all(1.2 if is_ny else 1.0, border_col)
        ny_controls_block.visible = is_ny

        input_card.bgcolor = card_bg
        input_card.border = ft.border.all(1.2 if is_ny else 1.0, border_col)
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
        solve_btn.color = "#0B1520" if base.mode == ft.ThemeMode.DARK else "#FFFFFF"

        # Подсветка активной кнопки темы
        for k, btn in theme_buttons.items():
            active = k == base.key
            btn.style = ft.ButtonStyle(
                bgcolor=base.accent_soft if active else None,
                side=ft.BorderSide(1.5 if active else 1.0, accent if active else base.border),
            )

        build_accent_swatches()

        if rebuild_fx:
            rebuild_garland()
            rebuild_snow()

        page.update()

    # -------------------------------------------------------------------------
    # ФОНОВАЯ АНИМАЦИЯ СНЕГА И ГИРЛЯНДЫ
    # -------------------------------------------------------------------------
    async def animate_fx() -> None:
        t = 0.0
        dt = 0.05  # ~20 FPS: плавно и не грузит телефон
        while is_alive[0]:
            await asyncio.sleep(dt)
            _, _, is_ny, _ = get_palette()
            if not is_ny:
                await asyncio.sleep(0.25)
                continue

            t += dt

            # Плавное переливание гирлянды (две чередующиеся фазы)
            if garland_bar.visible and garland_bulbs:
                wave_even = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.6))
                wave_odd = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.6 - 2.2))
                for idx, bulb in enumerate(garland_bulbs):
                    bulb.opacity = wave_even if idx % 2 == 0 else wave_odd
                try:
                    garland_bar.update()
                except Exception:
                    break

            # Движение снежинок
            if snow_stack.visible and snow_particles:
                width = float(page.width or 480)
                height = float(page.height or 840)
                speed_mul = float(prefs.get("snow_speed", 1.0))
                wind_base = float(prefs.get("snow_wind", 18.0))
                wind_gust = wind_base * (0.65 + 0.35 * math.sin(t * 0.45))

                for p in snow_particles:
                    sway = math.sin(t * p["sway_freq"] + p["phase"]) * p["sway_amp"]
                    layer_wind = wind_gust * (0.45 + 0.3 * p["layer"])
                    p["y"] += p["speed_y"] * speed_mul * dt
                    p["x"] += (layer_wind + sway * 0.4) * dt

                    if p["y"] > height + 16.0:
                        p["y"] = -14.0
                        p["x"] = random.uniform(0.0, width)
                    elif p["x"] > width + 16.0:
                        p["x"] = -12.0
                    elif p["x"] < -16.0:
                        p["x"] = width + 12.0

                    p["ctrl"].left = p["x"]
                    p["ctrl"].top = p["y"]

                try:
                    snow_stack.update()
                except Exception:
                    break

    def on_disconnect(_e: ft.ControlEvent) -> None:
        is_alive[0] = False

    page.on_disconnect = on_disconnect

    # -------------------------------------------------------------------------
    # СБОРКА ЭКРАНА
    # -------------------------------------------------------------------------
    content_scroll = ft.Column(
        controls=[
            header_card,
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
            snow_stack,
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
    apply_ui_theme(rebuild_fx=True)
    page.run_task(animate_fx)


if __name__ == "__main__":
    ft.app(target=main)
