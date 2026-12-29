# units.py
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from constants import ConstantMode, DEFAULT_MODE, get_constant, get_unit_factors

# Единицы градусов Цельсия: смещение +273.15 применяется только к абсолютной T, но не к delta_T
CELSIUS_UNITS: set[str] = {"°C", "°С", "℃", "C", "С"}

# Базовые коэффициенты перевода в СИ: единица -> (множитель, смещение)
# Регистр важен: мА != МА, мОм != МОм, с (секунды) != С (Цельсий)
BASE_UNIT_CONVERSIONS: dict[str, tuple[float, float]] = {
    "": (1.0, 0.0),
    # Безразмерные и углы (углы в движке хранятся в градусах)
    "%": (0.01, 0.0),
    "град": (1.0, 0.0),
    "°": (1.0, 0.0),
    "рад": (180.0 / math.pi, 0.0),
    # Масса
    "кг": (1.0, 0.0),
    "г": (1e-3, 0.0),
    "мг": (1e-6, 0.0),
    "мкг": (1e-9, 0.0),
    "ц": (1e2, 0.0),
    "т": (1e3, 0.0),
    # Длина
    "м": (1.0, 0.0),
    "дм": (1e-1, 0.0),
    "см": (1e-2, 0.0),
    "мм": (1e-3, 0.0),
    "км": (1e3, 0.0),
    # Площадь
    "м2": (1.0, 0.0),
    "м^2": (1.0, 0.0),
    "м²": (1.0, 0.0),
    "дм2": (1e-2, 0.0),
    "дм^2": (1e-2, 0.0),
    "дм²": (1e-2, 0.0),
    "см2": (1e-4, 0.0),
    "см^2": (1e-4, 0.0),
    "см²": (1e-4, 0.0),
    "мм2": (1e-6, 0.0),
    "мм^2": (1e-6, 0.0),
    "мм²": (1e-6, 0.0),
    "км2": (1e6, 0.0),
    "км^2": (1e6, 0.0),
    "км²": (1e6, 0.0),
    # Объём
    "м3": (1.0, 0.0),
    "м^3": (1.0, 0.0),
    "м³": (1.0, 0.0),
    "дм3": (1e-3, 0.0),
    "дм^3": (1e-3, 0.0),
    "дм³": (1e-3, 0.0),
    "см3": (1e-6, 0.0),
    "см^3": (1e-6, 0.0),
    "см³": (1e-6, 0.0),
    "мм3": (1e-9, 0.0),
    "мм^3": (1e-9, 0.0),
    "мм³": (1e-9, 0.0),
    "л": (1e-3, 0.0),
    "мл": (1e-6, 0.0),
    # Время
    "с": (1.0, 0.0),
    "мс": (1e-3, 0.0),
    "мкс": (1e-6, 0.0),
    "нс": (1e-9, 0.0),
    "мин": (60.0, 0.0),
    "ч": (3600.0, 0.0),
    "сут": (86400.0, 0.0),
    # Скорость, ускорение, вращение
    "м/с": (1.0, 0.0),
    "см/с": (1e-2, 0.0),
    "км/ч": (1.0 / 3.6, 0.0),
    "км/с": (1e3, 0.0),
    "м/с2": (1.0, 0.0),
    "м/с^2": (1.0, 0.0),
    "м/с²": (1.0, 0.0),
    "рад/с": (1.0, 0.0),
    "об/с": (1.0, 0.0),
    "об/мин": (1.0 / 60.0, 0.0),
    # Сила, жёсткость, импульс, плотность, давление
    "Н": (1.0, 0.0),
    "мН": (1e-3, 0.0),
    "кН": (1e3, 0.0),
    "МН": (1e6, 0.0),
    "Н/м": (1.0, 0.0),
    "кН/м": (1e3, 0.0),
    "Н/см": (1e2, 0.0),
    "кг·м/с": (1.0, 0.0),
    "кг*м/с": (1.0, 0.0),
    "кг/м3": (1.0, 0.0),
    "кг/м^3": (1.0, 0.0),
    "кг/м³": (1.0, 0.0),
    "г/см3": (1e3, 0.0),
    "г/см^3": (1e3, 0.0),
    "г/см³": (1e3, 0.0),
    "г/л": (1.0, 0.0),
    "Па": (1.0, 0.0),
    "гПа": (1e2, 0.0),
    "кПа": (1e3, 0.0),
    "МПа": (1e6, 0.0),
    "мм.рт.ст.": (133.322, 0.0),
    # Энергия, работа, мощность, теплота, МКТ
    "Дж": (1.0, 0.0),
    "мДж": (1e-3, 0.0),
    "кДж": (1e3, 0.0),
    "МДж": (1e6, 0.0),
    "ГДж": (1e9, 0.0),
    "кал": (4.1868, 0.0),
    "ккал": (4186.8, 0.0),
    "Вт": (1.0, 0.0),
    "мВт": (1e-3, 0.0),
    "кВт": (1e3, 0.0),
    "МВт": (1e6, 0.0),
    "Дж/(кг·К)": (1.0, 0.0),
    "Дж/(кг*К)": (1.0, 0.0),
    "Дж/(кг·°C)": (1.0, 0.0),
    "кДж/(кг·К)": (1e3, 0.0),
    "Дж/кг": (1.0, 0.0),
    "кДж/кг": (1e3, 0.0),
    "МДж/кг": (1e6, 0.0),
    "моль": (1.0, 0.0),
    "ммоль": (1e-3, 0.0),
    "кмоль": (1e3, 0.0),
    "кг/моль": (1.0, 0.0),
    "г/моль": (1e-3, 0.0),
    # Концентрация молекул
    "м^-3": (1.0, 0.0),
    "м⁻³": (1.0, 0.0),
    "1/м3": (1.0, 0.0),
    "1/м^3": (1.0, 0.0),
    "1/м³": (1.0, 0.0),
    "см^-3": (1e6, 0.0),
    "см⁻³": (1e6, 0.0),
    "1/см3": (1e6, 0.0),
    "1/см^3": (1e6, 0.0),
    "1/см³": (1e6, 0.0),
    "дм^-3": (1e3, 0.0),
    "1/л": (1e3, 0.0),
    # Теплоёмкость и молярная теплоёмкость газов (C_V, C_p)
    "Дж/К": (1.0, 0.0),
    "кДж/К": (1e3, 0.0),
    "Дж/(моль·К)": (1.0, 0.0),
    "Дж/(моль*К)": (1.0, 0.0),
    "кДж/(моль·К)": (1e3, 0.0),
    # Температура
    "К": (1.0, 0.0),
    "K": (1.0, 0.0),
    "°C": (1.0, 273.15),
    "°С": (1.0, 273.15),
    "℃": (1.0, 273.15),
    "C": (1.0, 273.15),
    "С": (1.0, 273.15),
    # Электричество и магнетизм
    "А": (1.0, 0.0),
    "мА": (1e-3, 0.0),
    "мкА": (1e-6, 0.0),
    "кА": (1e3, 0.0),
    "В": (1.0, 0.0),
    "мВ": (1e-3, 0.0),
    "мкВ": (1e-6, 0.0),
    "кВ": (1e3, 0.0),
    "МВ": (1e6, 0.0),
    "В/м": (1.0, 0.0),
    "кВ/м": (1e3, 0.0),
    "Н/Кл": (1.0, 0.0),
    "Ом": (1.0, 0.0),
    "мОм": (1e-3, 0.0),
    "кОм": (1e3, 0.0),
    "МОм": (1e6, 0.0),
    "Ом·м": (1.0, 0.0),
    "Ом*м": (1.0, 0.0),
    "Ом·мм2/м": (1e-6, 0.0),
    "Ом·мм^2/м": (1e-6, 0.0),
    "Ом·мм²/м": (1e-6, 0.0),
    "Ом*мм2/м": (1e-6, 0.0),
    "Ом*мм^2/м": (1e-6, 0.0),
    "Ом*мм²/м": (1e-6, 0.0),
    "Кл": (1.0, 0.0),
    "мКл": (1e-3, 0.0),
    "мкКл": (1e-6, 0.0),
    "нКл": (1e-9, 0.0),
    "пКл": (1e-12, 0.0),
    "Тл": (1.0, 0.0),
    "мТл": (1e-3, 0.0),
    "мкТл": (1e-6, 0.0),
    "Вб": (1.0, 0.0),
    "мВб": (1e-3, 0.0),
    "мкВб": (1e-6, 0.0),
    "Ф": (1.0, 0.0),
    "мФ": (1e-3, 0.0),
    "мкФ": (1e-6, 0.0),
    "нФ": (1e-9, 0.0),
    "пФ": (1e-12, 0.0),
    "Гн": (1.0, 0.0),
    "мГн": (1e-3, 0.0),
    "мкГн": (1e-6, 0.0),
    # Колебания, волны, оптика, ядерная физика
    "Гц": (1.0, 0.0),
    "кГц": (1e3, 0.0),
    "МГц": (1e6, 0.0),
    "ГГц": (1e9, 0.0),
    "ТГц": (1e12, 0.0),
    "с^-1": (1.0, 0.0),
    "с⁻¹": (1.0, 0.0),
    "1/с": (1.0, 0.0),
    "Бк": (1.0, 0.0),
    "Дж·с": (1.0, 0.0),
    "Дж*с": (1.0, 0.0),
    "моль⁻¹": (1.0, 0.0),
    "1/моль": (1.0, 0.0),
    "дптр": (1.0, 0.0),
}


def get_unit_conversions(mode: ConstantMode = DEFAULT_MODE) -> dict[str, tuple[float, float]]:
    """Собирает полную таблицу единиц с учётом выбранного режима констант ('ege' / 'exact')."""
    table = dict(BASE_UNIT_CONVERSIONS)
    factors = get_unit_factors(mode)

    # Внесистемные единицы из constants.py + популярные варианты регистра
    extra_units = {
        "эв": factors["эв"],
        "эВ": factors["эв"],
        "ev": factors["ev"],
        "eV": factors["ev"],
        "кэв": factors["кэв"],
        "кэВ": factors["кэв"],
        "kev": factors["kev"],
        "keV": factors["kev"],
        "мэВ": factors["эв"] * 1e-3,
        "meV": factors["ev"] * 1e-3,
        "мэв": factors["мэв"],
        "МэВ": factors["мэв"],
        "mev": factors["mev"],
        "MeV": factors["mev"],
        "нм": factors["нм"],
        "nm": factors["nm"],
        "мкм": factors["мкм"],
        "um": factors["um"],
        "аем": factors["аем"],
        "а.е.м.": factors["а.е.м."],
        "amu": factors["amu"],
        "атм": get_constant("p_atm", mode),
        "atm": get_constant("p_atm", mode),
    }
    for unit_key, mult in extra_units.items():
        table[unit_key] = (mult, 0.0)
    return table


# Обратная совместимость со старыми импортами
UNIT_CONVERSIONS: dict[str, tuple[float, float]] = get_unit_conversions(DEFAULT_MODE)


@dataclass(frozen=True)
class ParsedValue:
    value: float | str          # Итоговое значение в СИ (или выражение функции)
    raw_str: str                # Исходная строка ввода
    raw_number: float | None    # Число до перевода в СИ (None для функций)
    unit: str                   # Распознанная единица измерения (или "")
    converted: bool             # Был ли применён пересчёт (множитель != 1 или смещение != 0)
    is_func: bool = False


_NUM_UNIT_RE = re.compile(
    r"^\s*"
    r"(?P<num>"
    r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*[*·×xX]\s*10(?:\^|\*\*)(?:\([+-]?\d+\)|[+-]?\d+)"
    r"|[+-]?10(?:\^|\*\*)(?:\([+-]?\d+\)|[+-]?\d+)"
    r"|[+-]?(?:\d+(?:\.\d*)?|\.\d+)/(?:\d+(?:\.\d*)?|\.\d+)"
    r"|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
    r")"
    r"\s*(?P<unit>.*?)\s*$"
)

_MANTISSA_POW10_RE = re.compile(
    r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*[*·×xX]\s*10(?:\^|\*\*)(?:\(([+-]?\d+)\)|([+-]?\d+))$"
)
_BARE_POW10_RE = re.compile(
    r"^([+-]?)10(?:\^|\*\*)(?:\(([+-]?\d+)\)|([+-]?\d+))$"
)
_CYRILLIC_OR_UNIT_SIGN_RE = re.compile(r"[а-яА-ЯёЁ°%]")


def _normalize_numeric_input(s: str) -> str:
    """Приводит юникодный минус и десятичные запятые к стандартному виду."""
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    return s.strip()


def _eval_number_token(num_str: str) -> float:
    """Преобразует числовой токен (включая 2*10^5, 10^-3, 1/2, 2e5) во float."""
    try:
        m = _MANTISSA_POW10_RE.match(num_str)
        if m:
            mantissa = float(m.group(1))
            exp = int(m.group(2) if m.group(2) is not None else m.group(3))
            return mantissa * (10.0 ** exp)

        m = _BARE_POW10_RE.match(num_str)
        if m:
            sign = -1.0 if m.group(1) == "-" else 1.0
            exp = int(m.group(2) if m.group(2) is not None else m.group(3))
            return sign * (10.0 ** exp)

        if "/" in num_str:
            left_s, right_s = num_str.split("/", 1)
            denom = float(right_s)
            if denom == 0.0:
                raise ValueError(f"Ошибка разбора: деление на ноль в числе '{num_str}'")
            return float(left_s) / denom

        return float(num_str)
    except OverflowError as exc:
        raise ValueError(f"Ошибка разбора: слишком большое число '{num_str}'") from exc


def parse_with_details(
    raw_str: str | int | float,
    *,
    is_func: bool = False,
    is_delta: bool = False,
    mode: ConstantMode = DEFAULT_MODE,
) -> ParsedValue:
    """
    Разбирает входную строку и возвращает ParsedValue с данными для лога перевода в СИ.
    Для функций (is_func=True) очищает конечную единицу и при необходимости масштабирует выражение.
    """
    if isinstance(raw_str, (int, float)):
        val = float(raw_str)
        return ParsedValue(
            value=val,
            raw_str=str(raw_str),
            raw_number=val,
            unit="",
            converted=False,
            is_func=False,
        )

    original = str(raw_str).strip()
    if not original:
        raise ValueError("Ошибка разбора: пустое значение")

    s = _normalize_numeric_input(original)
    unit_table = get_unit_conversions(mode)

    if is_func:
        parts = s.split()
        unit_part = ""
        expr_str = s

        if len(parts) > 1:
            last = parts[-1]
            if last in unit_table:
                unit_part = last
                expr_str = " ".join(parts[:-1]).strip()
            elif _CYRILLIC_OR_UNIT_SIGN_RE.search(last):
                raise ValueError(f"Ошибка разбора: неизвестная единица измерения '{last}'")

        if not expr_str:
            raise ValueError(f"Ошибка разбора: пустое выражение функции '{original}'")

        converted = False
        if unit_part:
            mult, offset = unit_table[unit_part]
            if unit_part in CELSIUS_UNITS and is_delta:
                offset = 0.0
            if offset != 0.0:
                expr_str = f"({expr_str}) * {mult} + {offset}"
                converted = True
            elif mult != 1.0:
                expr_str = f"({expr_str}) * {mult}"
                converted = True

        return ParsedValue(
            value=expr_str,
            raw_str=original,
            raw_number=None,
            unit=unit_part,
            converted=converted,
            is_func=True,
        )

    match = _NUM_UNIT_RE.match(s)
    if not match:
        raise ValueError(f"Ошибка разбора синтаксиса числа: '{original}'")

    num_part = match.group("num")
    unit_part = match.group("unit").strip()
    raw_val = _eval_number_token(num_part)

    if unit_part not in unit_table:
        raise ValueError(f"Ошибка разбора: неизвестная единица измерения '{unit_part}'")

    mult, offset = unit_table[unit_part]
    if unit_part in CELSIUS_UNITS and is_delta:
        offset = 0.0

    si_val = raw_val * mult + offset
    converted = (mult != 1.0) or (offset != 0.0)

    return ParsedValue(
        value=si_val,
        raw_str=original,
        raw_number=raw_val,
        unit=unit_part,
        converted=converted,
        is_func=False,
    )


def parse_value_with_unit(
    raw_str: str | int | float,
    is_func: bool = False,
    is_delta: bool = False,
    mode: ConstantMode = DEFAULT_MODE,
) -> float | str:
    """Совместимая обёртка: возвращает только итоговое значение в СИ (float или str)."""
    return parse_with_details(
        raw_str,
        is_func=is_func,
        is_delta=is_delta,
        mode=mode,
    ).value


# The keys match VARIABLE_UNITS. An empty input unit means the canonical unit.
_UNIT_GROUPS = {
    "": "%", "°": "град ° рад", "кг": "кг г мг мкг ц т аем а.е.м. amu",
    "м": "м дм см мм км нм nm мкм um",
    "м²": " ".join(prefix+suffix for prefix in ("м","дм","см","мм","км") for suffix in ("2","^2","²")),
    "м³": "л мл " + " ".join(prefix+suffix for prefix in ("м","дм","см","мм") for suffix in ("3","^3","³")),
    "с": "с мс мкс нс мин ч сут", "м/с": "м/с см/с км/ч км/с", "м/с²": "м/с² м/с2 м/с^2",
    "рад/с": "рад/с об/с об/мин", "Гц": "Гц кГц МГц ГГц ТГц с^-1 с⁻¹ 1/с об/с об/мин",
    "с⁻¹": "с^-1 с⁻¹ 1/с", "Н": "Н мН кН МН", "Н/м": "Н/м кН/м Н/см",
    "кг·м/с": "кг·м/с кг*м/с", "кг/м³": "кг/м3 кг/м^3 кг/м³ г/см3 г/см^3 г/см³ г/л",
    "Па": "Па гПа кПа МПа мм.рт.ст. атм atm",
    "Дж": "Дж мДж кДж МДж ГДж кал ккал эв эВ ev eV кэв кэВ kev keV мэв МэВ mev MeV мэВ meV",
    "Вт": "Вт мВт кВт МВт", "Дж/(кг·К)": "Дж/(кг·К) Дж/(кг*К) Дж/(кг·°C) кДж/(кг·К)",
    "Дж/кг": "Дж/кг кДж/кг МДж/кг", "моль": "моль ммоль кмоль", "кг/моль": "кг/моль г/моль",
    "м⁻³": "м^-3 м⁻³ 1/м3 1/м^3 1/м³ см^-3 см⁻³ 1/см3 1/см^3 1/см³ дм^-3 1/л",
    "Дж/К": "Дж/К кДж/К", "Дж/(моль·К)": "Дж/(моль·К) Дж/(моль*К) кДж/(моль·К)",
    "К": "К K °C °С ℃ C С", "А": "А мА мкА кА", "В": "В мВ мкВ кВ МВ",
    "Ом": "Ом мОм кОм МОм", "Кл": "Кл мКл мкКл нКл пКл", "Тл": "Тл мТл мкТл",
    "Вб": "Вб мВб мкВб", "Ф": "Ф мФ мкФ нФ пФ", "Гн": "Гн мГн мкГн",
    "Бк": "Бк", "Дж·с": "Дж·с Дж*с", "моль⁻¹": "моль⁻¹ 1/моль",
}


def check_unit(unit: str, expected: str, label: str) -> None:
    if unit and unit not in _UNIT_GROUPS.get(expected, expected).split():
        raise ValueError(f"Для {label} ожидается {expected or 'безразмерная величина'}, получено {unit}.")
