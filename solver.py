# solver.py
from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Any

import constants
from constants import ConstantMode, DEFAULT_MODE, get_constants
import math_engine
from physics_formulas import FORMULAS_LIST, Formula, FormulaContext
from units import parse_with_details, check_unit
from variables import (
    STRING_TO_PROCESS,
    STRING_TO_VARIABLE,
    ThermoProcess,
    VARIABLE_DISPLAY_NAMES,
    VARIABLE_UNITS,
    Variable,
    resolve_variable_name,
)

_FUNC_VARS = {
    Variable.FORCE_X, Variable.CURRENT_FUNC,
    Variable.X_FUNC,
    Variable.V_FUNC,
    Variable.A_FUNC,
    Variable.F_FUNC,
}

_SPEED_VARS = {
    Variable.VELOCITY,
    Variable.VELOCITY_0,
    Variable.VELOCITY_1,
    Variable.VELOCITY_2,
    Variable.VELOCITY_MAX,
    Variable.U_SPEED,
    Variable.V_RMS,
}

_PROCESS_KEYS = {"process", "процесс", "изопроцесс"}

_SUPERSCRIPT_MAP = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")

_SI_PREFIX_MAP: dict[int, str] = {
    -15: "ф",
    -12: "п",
    -9: "н",
    -6: "мк",
    -3: "м",
    3: "к",
    6: "М",
    9: "Г",
    12: "Т",
    15: "П",
}

_KG_UNIT_MAP: dict[int, str] = {
    -15: "пг",
    -12: "нг",
    -9: "мкг",
    -6: "мг",
    -3: "г",
    3: "т",
}

_FULL_PREFIX_UNITS: frozenset[str] = frozenset(
    {
        "Па",
        "Дж",
        "Вт",
        "Н",
        "В",
        "А",
        "Ом",
        "Кл",
        "Ф",
        "Гн",
        "Тл",
        "Вб",
        "Гц",
        "моль",
        "эВ",
        "В/м",
    }
)


def get_display_name(var: Variable) -> str:
    return VARIABLE_DISPLAY_NAMES.get(var, var.value)


def _to_superscript(exp: int) -> str:
    return str(exp).translate(_SUPERSCRIPT_MAP)


def _format_plain_number(val: float, sig_digits: int = 4) -> str:
    """Форматирует число без научной записи с заданным числом значащих цифр."""
    if not math.isfinite(val):
        return str(val)
    if val == 0.0:
        return "0"
    if float(val).is_integer() and abs(val) < 1e12:
        res = str(int(round(val)))
        return "0" if res == "-0" else res

    exp = int(math.floor(math.log10(abs(val))))
    decimals = max(0, sig_digits - 1 - exp)
    with localcontext() as ctx:
        ctx.prec = max(32, exp + decimals + 2)
        formatted = format(Decimal(str(val)).quantize(
            Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP), "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return "0" if formatted in ("-0", "") else formatted


def _format_sci_unicode(val: float, sig_digits: int = 4) -> str:
    """Форматирует число в виде 1.24 × 10⁵ (или 10⁻⁷ при мантиссе 1)."""
    if not math.isfinite(val):
        return str(val)
    if val == 0.0:
        return "0"

    mantissa, exponent = f"{val:.16e}".split("e")
    mant, exp = float(mantissa), int(exponent)
    mant_str = f"{mant:.{max(0, sig_digits - 1)}f}"
    if "." in mant_str:
        mant_str = mant_str.rstrip("0").rstrip(".")

    if abs(float(mant_str)) >= 10.0:
        mant /= 10.0
        exp += 1
        mant_str = f"{mant:.{max(0, sig_digits - 1)}f}"
        if "." in mant_str:
            mant_str = mant_str.rstrip("0").rstrip(".")

    if exp == 0:
        return "0" if mant_str == "-0" else mant_str
    if mant_str == "1":
        return f"10{_to_superscript(exp)}"
    if mant_str == "-1":
        return f"-10{_to_superscript(exp)}"
    return f"{mant_str} × 10{_to_superscript(exp)}"


def _format_val(val: Any) -> str:
    """Форматирует безразмерное значение без 'e+05' (для ошибок ОДЗ и КПД)."""
    if isinstance(val, str):
        return val
    fval = float(val)
    if not math.isfinite(fval):
        return str(fval)
    if fval == 0.0:
        return "0"
    if abs(fval) >= 1e5 or (0.0 < abs(fval) < 1e-3):
        return _format_sci_unicode(fval, sig_digits=4)
    return _format_plain_number(fval, sig_digits=4)


def format_base_si(val: Any, unit: str = "", *, sig_digits: int = 4) -> str:
    """Форматирует величину строго в базовых единицах СИ (для лога перевода в СИ)."""
    unit_clean = (unit or "").strip()
    suffix = f" {unit_clean}" if unit_clean else ""

    if isinstance(val, str):
        return f"{val}{suffix}".strip()

    fval = float(val)
    if not math.isfinite(fval):
        return f"{fval}{suffix}".strip()
    if fval == 0.0:
        return f"0{suffix}".strip()

    if abs(fval) >= 1e5 or (0.0 < abs(fval) < 1e-3):
        return f"{_format_sci_unicode(fval, sig_digits=sig_digits)}{suffix}"
    return f"{_format_plain_number(fval, sig_digits=sig_digits)}{suffix}"


def _pick_prefixed_unit(unit_clean: str, prefix_exp: int) -> str | None:
    """Возвращает строку единицы с приставкой СИ, если приставка уместна."""
    if unit_clean == "кг":
        return _KG_UNIT_MAP.get(prefix_exp)

    prefix = _SI_PREFIX_MAP.get(prefix_exp)
    if not prefix:
        return None

    if unit_clean in _FULL_PREFIX_UNITS:
        return f"{prefix}{unit_clean}"
    if unit_clean == "м" and -15 <= prefix_exp <= 3:
        return f"{prefix}м"
    if unit_clean == "с" and -15 <= prefix_exp <= -3:
        return f"{prefix}с"
    if unit_clean == "м/с" and prefix_exp == 3:
        return "км/с"

    return None


def format_si_output(val: Any, unit: str = "", *, sig_digits: int = 4) -> str:
    """
    Форматирует физическую величину с приставкой СИ, обязательными единицами
    измерения и базовой записью со степенью десятки в скобках.
    """
    unit_clean = (unit or "").strip()
    suffix = f" {unit_clean}" if unit_clean else ""

    if isinstance(val, str):
        return f"{val}{suffix}".strip()

    fval = float(val)
    if not math.isfinite(fval):
        return f"{fval}{suffix}".strip()
    if fval == 0.0:
        return f"0{suffix}".strip()

    abs_v = abs(fval)
    exp10 = int(math.floor(math.log10(abs_v)))

    # Комфортный диапазон [0.01; 1000): приставка не нужна
    if -2 <= exp10 <= 2:
        return f"{_format_plain_number(fval, sig_digits=sig_digits)}{suffix}"

    # Попытка подобрать кратную приставку СИ
    if unit_clean and -15 <= exp10 <= 17:
        prefix_exp = 3 * (exp10 // 3)
        prefixed_unit = _pick_prefixed_unit(unit_clean, prefix_exp)

        if prefixed_unit is not None:
            scaled = fval / (10.0 ** prefix_exp)
            scaled_str = _format_plain_number(scaled, sig_digits=sig_digits)

            # Защита от округления 999.99 в 1000 с переходом на следующую приставку
            if abs(float(scaled_str)) >= 1000.0:
                next_exp = prefix_exp + 3
                if next_exp == 0:
                    sci_base = _format_sci_unicode(fval, sig_digits=sig_digits)
                    return f"{_format_plain_number(fval, sig_digits=sig_digits)}{suffix} ({sci_base}{suffix})"
                next_unit = _pick_prefixed_unit(unit_clean, next_exp)
                if next_unit is not None:
                    prefix_exp = next_exp
                    prefixed_unit = next_unit
                    scaled = fval / (10.0 ** prefix_exp)
                    scaled_str = _format_plain_number(scaled, sig_digits=sig_digits)

            sci_base = _format_sci_unicode(fval, sig_digits=sig_digits)
            return f"{scaled_str} {prefixed_unit} ({sci_base}{suffix})"

    # Если приставка не подходит (например, м⁻³, К, кг·м/с или порядок ~10²³)
    if abs_v >= 1e4 or abs_v < 1e-2:
        return f"{_format_sci_unicode(fval, sig_digits=sig_digits)}{suffix}"
    return f"{_format_plain_number(fval, sig_digits=sig_digits)}{suffix}"


def _build_default_constants(mode: ConstantMode) -> dict[Variable, float]:
    c = get_constants(mode)
    return {
        Variable.G_ACCEL: c["g"],
        Variable.SPEED_OF_LIGHT: c["c_light"],
        Variable.PLANCK: c["h_planck"],
        Variable.ELEM_CHARGE: c["e_charge"],
        Variable.GAS_CONSTANT: c["R_gas"],
        Variable.BOLTZMANN: c["k_boltzmann"],
        Variable.AVOGADRO: c["N_A"],
    }


def _parse_process(raw_process: str | ThermoProcess | None) -> ThermoProcess | None:
    if raw_process is None:
        return None
    if isinstance(raw_process, ThermoProcess):
        return raw_process
    cleaned = str(raw_process).strip().lower().replace(" ", "")
    if not cleaned:
        return None
    proc = STRING_TO_PROCESS.get(cleaned)
    if proc is None:
        allowed = "изохорный, изобарный, изотермический, адиабатный"
        raise ValueError(
            f"Неизвестный тип процесса '{raw_process}'. Доступны: {allowed}"
        )
    return proc


def _validate_physical_value(
    var: Variable,
    val: Any,
    c_light: float,
    *,
    is_input: bool = False,
) -> tuple[Any, str | None]:
    """Проверяет физическое ОДЗ величины. Возвращает (очищенное_значение, ошибка_или_None)."""
    if not isinstance(val, (int, float)):
        return val, None

    fval = float(val)
    label = get_display_name(var)
    prefix = "Физическая ошибка в Дано" if is_input else "Физическое противоречие"

    if not math.isfinite(fval):
        return fval, f"{prefix}: недопустимое числовое значение для {label}."

    if var == Variable.ANGLE and not 0 <= fval <= 90:
        return fval, f"{prefix}: угол наклона должен быть от 0 до 90°."
    if var == Variable.EFFICIENCY:
        if fval < 0.0 or fval > 1.0 + 1e-12:
            return (
                fval,
                f"{prefix}: КПД ({label} = {_format_val(fval)}) должен быть в диапазоне [0; 1] (или до 100%).",
            )
        return min(fval, 1.0), None

    if var == Variable.ADIABATIC_INDEX and fval <= 1.0:
        return (
            fval,
            f"{prefix}: показатель адиабаты ({label} = {_format_val(fval)}) должен быть больше 1.",
        )

    if var in math_engine.STRICTLY_POSITIVE_VARS:
        if fval <= 0.0:
            return (
                fval,
                f"{prefix}: {label} = {_format_val(fval)} должна быть строго больше нуля.",
            )

    elif var in math_engine.NON_NEGATIVE_VARS:
        if fval < 0.0:
            return (
                fval,
                f"{prefix}: {label} = {_format_val(fval)} не может быть отрицательной.",
            )

    if var in _SPEED_VARS and abs(fval) > c_light * (1.0 + 1e-9):
        return (
            fval,
            f"{prefix}: скорость {label} = {_format_val(fval)} м/с превышает скорость света.",
        )

    return fval, None


def _diagnose_missing(
    target_var: Variable,
    known_vars: set[Variable],
    derivation: dict[Variable, tuple[str, Formula]],
    ctx: FormulaContext,
) -> str:
    """Формирует понятную подсказку, чего не хватает для замыкания цепочки."""
    lines = [
        f"Не удалось найти решение для '{get_display_name(target_var)}': цепочка формул не замкнулась."
    ]

    if derivation:
        derived_names = ", ".join(get_display_name(v) for v in list(derivation.keys())[:8])
        lines.append(f"В графе достижимы промежуточные величины: {derived_names}.")

    candidates: list[tuple[int, int, str, list[Variable]]] = []
    seen_keys: set[tuple[str, tuple[Variable, ...]]] = set()

    for formula in FORMULAS_LIST:
        if formula.condition is not None and not formula.condition(ctx):
            continue

        missing: list[Variable] | None = None
        if formula.result_variable == target_var:
            missing = [r for r in formula.requires if r not in known_vars]
        elif (
            not formula.is_bridge
            and not formula.forward_only
            and not formula.is_symbolic
            and target_var in formula.requires
        ):
            needed = [formula.result_variable] + [r for r in formula.requires if r != target_var]
            missing = [v for v in needed if v not in known_vars]

        if missing:
            dedup_key = (formula.pretty, tuple(missing))
            if dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                candidates.append(
                    (len(missing), 1 if formula.is_bridge else 0, formula.pretty, missing)
                )

    candidates.sort(key=lambda item: (item[0], item[1]))
    if candidates:
        lines.append("Ближайшие формулы для цели:")
        for _, _, pretty, missing in candidates[:3]:
            miss_str = ", ".join(get_display_name(v) for v in missing)
            lines.append(f"  • {pretty} — не хватает: {miss_str}")

    if ctx.process is None and target_var in {
        Variable.WORK,
        Variable.HEAT,
        Variable.DELTA_U,
        Variable.PRESSURE_2,
        Variable.VOLUME_2,
    }:
        lines.append(
            "Подсказка: если это задача на газовый процесс, укажите в Дано: "
            "process = изохорный / изобарный / изотермический / адиабатный."
        )

    return "\n".join(lines)


def _search_derivation(
    known_values: dict[Variable, float | str],
    user_vars: set[Variable],
    target_var: Variable,
    ctx: FormulaContext,
    blocked_edges: set[tuple[str, Variable, str]],
) -> tuple[set[Variable], dict[Variable, tuple[str, Formula]]]:
    """Послойный поиск оптимального дерева вывода в графе формул."""
    known_vars = set(known_values.keys())
    derivation: dict[Variable, tuple[str, Formula]] = {}

    def _tree_stats(deps: list[Variable], step_mode: str, formula: Formula) -> tuple:
        u_vars: set[Variable] = set()
        all_direct = 1 if step_mode == "direct" else 0
        bridges = 1 if formula.is_bridge else 0
        steps_count = 1

        stack = list(deps)
        seen: set[Variable] = set()
        while stack:
            curr = stack.pop()
            if curr in seen:
                continue
            seen.add(curr)
            if curr in user_vars:
                u_vars.add(curr)
            if curr in known_values or curr not in derivation:
                continue
            steps_count += 1
            m_curr, f_curr = derivation[curr]
            if m_curr != "direct":
                all_direct = 0
            if f_curr.is_bridge:
                bridges += 1
            if m_curr == "direct":
                stack.extend(f_curr.requires)
            else:
                stack.append(f_curr.result_variable)
                stack.extend(r for r in f_curr.requires if r != curr)

        is_phys_law = 0 if formula.is_bridge else 1
        return (-steps_count, -bridges, len(u_vars), all_direct, is_phys_law, len(formula.requires))

    for _ in range(len(Variable)):
        if target_var in known_vars:
            break
        updates_in_layer: dict[Variable, tuple[str, Formula, tuple]] = {}

        for formula in FORMULAS_LIST:
            if formula.condition is not None and not formula.condition(ctx):
                continue

            res_var = formula.result_variable

            # Прямой шаг
            if (
                res_var not in known_vars
                and all(req in known_vars for req in formula.requires)
                and (formula.id, res_var, "direct") not in blocked_edges
            ):
                cand_score = _tree_stats(list(formula.requires), "direct", formula)
                existing_score = (
                    updates_in_layer[res_var][2]
                    if res_var in updates_in_layer
                    else None
                )
                if existing_score is None or cand_score > existing_score:
                    updates_in_layer[res_var] = ("direct", formula, cand_score)

            # Обратный алгебраический шаг
            elif (
                not formula.is_bridge
                and not formula.forward_only
                and not formula.is_symbolic
                and res_var in known_vars
            ):
                missing = [req for req in formula.requires if req not in known_vars]
                if len(missing) == 1:
                    miss_var = missing[0]
                    if (
                        miss_var not in known_values
                        and miss_var not in _FUNC_VARS
                        and (formula.id, miss_var, "inverse") not in blocked_edges
                    ):
                        if (miss_var == Variable.TIME and formula.id in {"kin_s_final", "kin_s_v0t_at2"}
                                and {Variable.VELOCITY, Variable.VELOCITY_0} <= known_vars):
                            continue
                        deps = [res_var] + [r for r in formula.requires if r != miss_var]
                        cand_score = _tree_stats(deps, "inverse", formula)
                        existing_score = (
                            updates_in_layer[miss_var][2]
                            if miss_var in updates_in_layer
                            else None
                        )
                        if existing_score is None or cand_score > existing_score:
                            updates_in_layer[miss_var] = ("inverse", formula, cand_score)

        if not updates_in_layer:
            break

        for v, (m, f, _) in updates_in_layer.items():
            known_vars.add(v)
            derivation[v] = (m, f)

    return known_vars, derivation


def _check_consistency(state, supplied, process):
    """Check independent constraints on given and actually used quantities."""
    v = Variable

    def require_equal(x, y, label, scale=0.0):
        if not math.isfinite(x) or not math.isfinite(y) or not math.isclose(x, y, rel_tol=1e-7, abs_tol=1e-12*scale):
            raise ValueError(f"Противоречие в данных: {label}.")

    fixed = {
        ThermoProcess.ISOCHORIC: ((v.VOLUME,v.VOLUME_1,v.VOLUME_2), (v.DELTA_V,v.WORK)),
        ThermoProcess.ISOTHERMAL: ((v.TEMP,v.TEMP_1,v.TEMP_2), (v.DELTA_TEMP,v.DELTA_U)),
        ThermoProcess.ISOBARIC: ((v.PRESSURE,v.PRESSURE_1,v.PRESSURE_2), ()),
        ThermoProcess.ADIABATIC: ((), (v.HEAT,)),
    }
    if process:
        group, zeros = fixed[process]
        values = [state[k] for k in group if k in supplied]
        for x in values[1:]:
            require_equal(x, values[0], f"{process.value}, {group[0].value} = const")
        for k in zeros:
            if k in supplied:
                require_equal(state[k], 0, f"{process.value}, {k.value} = 0")

    laws = {
        "en_net_work", "dyn_newton_2", "thermo_heat_cm_dt", "thermo_delta_u_cv",
        "thermo_delta_u_nurt", "thermo_u_int_nurt", "thermo_u_int_pv",
        "thermo_heater_eta", "bridge_q_joule", "q_decay_activity",
        "mkt_concentration", "mkt_particles_nu", "el_charge", "el_thomson_period", "dyn_momentum", "dyn_density_mass", "en_kinetic",
        "en_potential", "en_mech_total", "el_ohm_law", "el_power_ui",
        "el_power_voltage", "el_power_resistor", "el_joule_lenz", "el_heat_power",
        "thermo_delta_t", "thermo_delta_v", "thermo_first_law", "thermo_combined_gas_law",
        "thermo_gamma_cp_cv", "q_photoeffect", "q_wave_c_lambda_nu", "q_photon_h_nu",
        "q_photon_hc_lambda", "q_stopping_voltage", "kin_period_freq", "kin_omega_freq",
        "kin_omega_period", "kin_v_omega_r", "mkt_mendeleev_p", "mkt_mass_nu_molar",
    }
    if {v.CURRENT,v.VOLTAGE,v.TIME,v.HEAT} <= supplied and not process:
        require_equal(state[v.HEAT], state[v.CURRENT]*state[v.VOLTAGE]*state[v.TIME]
                      *state.get(v.EFFICIENCY,1), "Q = η·U·I·t")
    if v.TIME in supplied and supplied & _FUNC_VARS:
        t = state[v.TIME]
        for fn, scalar in ((v.V_FUNC,v.VELOCITY),(v.A_FUNC,v.ACCELERATION),(v.F_FUNC,v.FORCE)):
            if {fn,scalar} <= supplied:
                require_equal(state[scalar], math_engine.eval_ast(state[fn], {"t":t}), fn.value)
        if v.X_FUNC in supplied:
            velocity = math_engine.symbolic_derivative_str(state[v.X_FUNC])
            if v.VELOCITY in supplied:
                require_equal(state[v.VELOCITY], math_engine.eval_ast(velocity, {"t":t}), "v = x′(t)")
            if v.ACCELERATION in supplied:
                acceleration = math_engine.symbolic_derivative_str(velocity)
                require_equal(state[v.ACCELERATION], math_engine.eval_ast(acceleration, {"t":t}), "a = x″(t)")
    if not supplied & _FUNC_VARS:
        laws.update({"kin_s_v0t_at2", "kin_v_at", "kin_s_avg_v", "kin_s_final"})
    if process:
        laws.update({"thermo_boyle_mariotte", "thermo_charles", "thermo_gay_lussac",
                     "thermo_work_isobaric_pv", "thermo_work_isobaric_nurt",
                     "thermo_work_isothermal_p", "thermo_work_isothermal_v"})
    for law in FORMULAS_LIST:
        if law.id not in laws or law.result_variable not in supplied:
            continue
        if not all(k in state for k in law.requires):
            continue
        if law.condition and not law.condition(FormulaContext(state, supplied, law.result_variable, process)):
            continue
        actual = state[law.result_variable]
        expected = law.calc(state)
        scale = max(abs(actual), abs(expected))
        if law.id in {"kin_v_at", "kin_s_v0t_at2", "kin_s_final"}:
            scale = max(scale, abs(state[v.ACCELERATION]*state[v.TIME]**(1 if law.id == "kin_v_at" else 2)))
        elif law.id == "thermo_first_law":
            scale = max(scale, abs(state[v.WORK]))
        require_equal(actual, expected, law.pretty, scale)


def solve_and_calculate(
    given: dict,
    target_str: str,
    *,
    mode: ConstantMode = DEFAULT_MODE,
    process: str | ThermoProcess | None = None,
) -> dict[str, Any]:
    target_clean = str(target_str).strip()
    all_input_keys = {str(k).strip() for k in given.keys()} | {target_clean}

    # 1. Разбор режима констант и типа термодинамического процесса
    try:
        default_consts = _build_default_constants(mode)
        c_light = default_consts[Variable.SPEED_OF_LIGHT]
    except Exception as exc:
        return {"error": str(exc)}

    resolved_process: ThermoProcess | None = None
    try:
        if process is not None:
            resolved_process = _parse_process(process)
        for raw_k, raw_v in given.items():
            if str(raw_k).strip().lower() in _PROCESS_KEYS:
                selected = _parse_process(raw_v)
                if resolved_process and selected != resolved_process:
                    raise ValueError("Указаны разные термодинамические процессы.")
                resolved_process = selected
    except ValueError as exc:
        return {"error": str(exc)}

    # Unit-qualified inputs also disambiguate the requested quantity.
    for k, raw in given.items():
        if str(k).strip() in {"S", "R", "p", "P", "L", "T", "nu", "ν", "U"}:
            resolved = resolve_variable_name(str(k), str(raw), all_input_keys)
            if resolved:
                all_input_keys.add(resolved.value)
    target_var = resolve_variable_name(target_clean, "", all_input_keys)
    if target_var is None:
        return {"error": f"Целевая переменная '{target_clean}' не распознана."}

    # 2. Парсинг входного словаря Дано и сбор лога перевода в СИ
    known_values: dict[Variable, float | str] = dict(default_consts)
    user_vars: set[Variable] = set()
    si_conversions: list[str] = []
    molar_masses_map: dict[str, float] = getattr(constants, "MOLAR_MASSES", {})

    for raw_k, raw_v in given.items():
        k_str = str(raw_k).strip()
        if k_str.lower() in _PROCESS_KEYS:
            continue

        var_enum = resolve_variable_name(k_str, str(raw_v), all_input_keys)
        if var_enum is None:
            return {"error": f"Ошибка разбора: неизвестная переменная '{k_str}'"}

        if isinstance(raw_v, bool):
            return {"error": f"Для {k_str} ожидается число."}
        if var_enum in user_vars:
            return {"error": f"Величина {var_enum.value} задана несколько раз."}

        # Поддержка справочника газов для молярной массы (например, M = O2 или M = воздух)
        if var_enum == Variable.MOLAR_MASS and isinstance(raw_v, str):
            gas_key = raw_v.strip()
            if gas_key in molar_masses_map:
                mol_val = molar_masses_map[gas_key]
                known_values[var_enum] = mol_val
                user_vars.add(var_enum)
                si_conversions.append(
                    f"{get_display_name(var_enum)} ({gas_key}) = {format_base_si(mol_val, 'кг/моль')}"
                )
                continue

        is_func_var = var_enum in _FUNC_VARS
        is_delta_var = var_enum == Variable.DELTA_TEMP

        try:
            parsed = parse_with_details(
                raw_v,
                is_func=is_func_var,
                is_delta=is_delta_var,
                mode=mode,
            )
            check_unit(parsed.unit, VARIABLE_UNITS.get(var_enum, ""), k_str)
            if parsed.unit == "%" and var_enum not in {Variable.EFFICIENCY, Variable.FRICTION_COEFF}:
                raise ValueError(f"Проценты не подходят для {k_str}")
            val = str(parsed.value) if is_func_var else parsed.value
            if var_enum == Variable.OMEGA and parsed.unit in {"об/мин", "об/с"}:
                val *= 2 * math.pi

            # КПД, введённый числом без знака '%' (например, eta = 80 -> 0.8)
            if (
                var_enum == Variable.EFFICIENCY
                and isinstance(val, (int, float))
                and not parsed.converted
                and 1.0 < val <= 100.0
            ):
                si_conversions.append(
                    f"{get_display_name(var_enum)} = {_format_val(val)} % → {_format_val(val / 100.0)}"
                )
                val = val / 100.0
            elif parsed.converted or parsed.unit == "об/с" and var_enum == Variable.OMEGA:
                unit_si = VARIABLE_UNITS.get(var_enum, "")
                si_str = format_base_si(val, unit_si)
                si_conversions.append(
                    f"{get_display_name(var_enum)} = {parsed.raw_str} → {si_str}"
                )

            cleaned_val, odz_err = _validate_physical_value(
                var_enum, val, c_light, is_input=True
            )
            if odz_err:
                return {"error": odz_err}

            known_values[var_enum] = cleaned_val
            user_vars.add(var_enum)
        except Exception as exc:
            return {"error": str(exc)}

    # A requested constant is unknown, even during the consistency check.
    if target_var not in user_vars:
        known_values.pop(target_var, None)
    try:
        overrides = {v.value: known_values[v] for v in user_vars & default_consts.keys()}
        for v in user_vars & _FUNC_VARS:
            known_values[v] = math_engine.bind_expression(
                known_values[v], "x" if v == Variable.FORCE_X else "t", mode, overrides)
        _check_consistency(known_values, user_vars, resolved_process)
    except (ValueError, ArithmeticError, TypeError) as exc:
        return {"error": str(exc)}

    # Контекстная маршрутизация цели
    if target_var == Variable.MOMENTUM and user_vars & {Variable.FREQ_LIGHT, Variable.PHOTON_ENERGY, Variable.WAVELENGTH}:
        target_var = Variable.MOMENTUM_PHOTONS

    if (
        target_var == Variable.FORCE
        and Variable.X_FUNC in user_vars
        and Variable.TIME not in user_vars
    ):
        target_var = Variable.F_FUNC

    if target_var == Variable.PERIOD and (
        Variable.INDUCTANCE in user_vars or Variable.CAPACITANCE in user_vars
    ):
        target_var = Variable.THOMSON_PERIOD

    # Если цель уже задана пользователем
    if target_var in user_vars:
        val = known_values[target_var]
        unit = VARIABLE_UNITS.get(target_var, "")
        ans_str = format_si_output(val, unit)
        step_text = f"1. {get_display_name(target_var)} = {ans_str} (из условия)"
        return {
            "target": get_display_name(target_var),
            "result": val,
            "unit": unit,
            "final_answer_str": ans_str,
            "si_conversions": si_conversions,
            "steps": [step_text],
            "steps_detailed": [
                {
                    "step": 1,
                    "formula_id": "given",
                    "formula": "Из условия",
                    "mode": "given",
                    "variable": get_display_name(target_var),
                    "value": val,
                    "result_str": ans_str,
                }
            ],
            "warnings": [],
            "mode": mode,
            "process": resolved_process.value if resolved_process else None,
            "error": None,
        }

    ctx = FormulaContext(
        known_values=known_values,
        user_vars=user_vars,
        target_var=target_var,
        process=resolved_process,
    )

    # 3. Поиск и вычисление с откатом веток при ошибках ОДЗ / деления на 0
    blocked_edges: set[tuple[str, Variable, str]] = set()
    last_runtime_error: str | None = None
    last_known_vars: set[Variable] = set(known_values.keys())
    last_derivation: dict[Variable, tuple[str, Formula]] = {}

    for _attempt in range(len(FORMULAS_LIST) + 1):
        known_vars, derivation = _search_derivation(
            known_values=known_values,
            user_vars=user_vars,
            target_var=target_var,
            ctx=ctx,
            blocked_edges=blocked_edges,
        )
        last_known_vars = known_vars
        last_derivation = derivation

        if target_var not in known_vars:
            if last_runtime_error:
                return {"error": last_runtime_error}
            return {
                "error": _diagnose_missing(
                    target_var=target_var,
                    known_vars=last_known_vars,
                    derivation=last_derivation,
                    ctx=ctx,
                )
            }

        # Топологическая сортировка нужной части дерева
        pruned_vars: list[Variable] = []
        visited_topo: set[Variable] = set()

        def _topo_dfs(v: Variable):
            if v in visited_topo or v in known_values or v not in derivation:
                return
            visited_topo.add(v)
            step_mode, formula = derivation[v]
            if step_mode == "direct":
                for req in formula.requires:
                    _topo_dfs(req)
            else:
                _topo_dfs(formula.result_variable)
                for req in formula.requires:
                    if req != v:
                        _topo_dfs(req)
            pruned_vars.append(v)

        _topo_dfs(target_var)

        # Пошаговое вычисление с проверкой ОДЗ
        state = dict(known_values)
        steps_str: list[str] = []
        steps_detailed: list[dict[str, Any]] = []
        warnings: list[str] = []
        if Variable.EFFICIENCY in user_vars and any(" % → " in item for item in si_conversions):
            warnings.append("КПД больше единицы без знака % интерпретирован как процент.")
        failed_edge: tuple[str, Variable, str] | None = None

        for idx, out_var in enumerate(pruned_vars, 1):
            step_mode, formula = derivation[out_var]
            try:
                if formula.id == "bridge_q_joule":
                    warnings.append("Принято, что всё джоулево тепло передано нагреваемому телу.")
                if formula.id == "kin_uniform" and Variable.ACCELERATION not in user_vars:
                    warnings.append("Принято равномерное движение. Для разгона укажите a или v0.")
                if step_mode == "direct":
                    if formula.id in ("calc_eval_v", "calc_eval_a", "calc_eval_force"):
                        for source in (Variable.X_FUNC, Variable.V_FUNC, Variable.A_FUNC, Variable.F_FUNC):
                            if source in user_vars:
                                math_engine.eval_ast(state[source], {"t": state[Variable.TIME]})
                    val = formula.calc(state)
                else:
                    known_sub = {r: state[r] for r in formula.requires if r != out_var}
                    expected_y = state[formula.result_variable]
                    solved = math_engine.solve_implicit_detailed(
                        formula.calc, known_sub, out_var, expected_y
                    )
                    val = solved.value
                    if solved.warning and formula.id == "kin_v2_v02_2as" and out_var in {Variable.VELOCITY, Variable.VELOCITY_0}:
                        a = state[Variable.ACCELERATION]
                        candidates = [root for root in solved.all_roots
                                      if ((root-state[Variable.VELOCITY_0])/a if out_var == Variable.VELOCITY
                                          else (state[Variable.VELOCITY]-root)/a) >= 0]
                        if not candidates:
                            raise ValueError("Нет решения при t ≥ 0.")
                        if len(candidates) == 1:
                            val = candidates[0]
                            solved = math_engine.ImplicitSolveResult(val, tuple(candidates))
                    if solved.warning:
                        if out_var != target_var:
                            raise ValueError(solved.warning)
                        warnings.append(solved.warning)
            except Exception as exc:
                if str(exc).startswith("Неоднозначно"):
                    return {"error": str(exc)}
                last_runtime_error = f"Математическая ошибка при расчёте ({formula.pretty}): {exc}"
                failed_edge = (formula.id, out_var, step_mode)
                break

            cleaned_val, odz_err = _validate_physical_value(
                out_var, val, c_light, is_input=False
            )
            if odz_err:
                last_runtime_error = f"{odz_err} (шаг: {formula.pretty})"
                failed_edge = (formula.id, out_var, step_mode)
                break

            state[out_var] = cleaned_val
            unit = VARIABLE_UNITS.get(out_var, "")
            val_str = format_si_output(cleaned_val, unit)
            var_name = get_display_name(out_var)

            if step_mode == "direct":
                step_line = f"{idx}. {formula.pretty} ➔ {val_str}"
            else:
                step_line = f"{idx}. Из [{formula.pretty}] выражаем {var_name} ➔ {val_str}"

            steps_str.append(step_line)
            steps_detailed.append(
                {
                    "step": idx,
                    "formula_id": formula.id,
                    "formula": formula.pretty,
                    "mode": step_mode,
                    "variable": var_name,
                    "value": cleaned_val,
                    "result_str": val_str,
                }
            )

        if failed_edge is not None:
            blocked_edges.add(failed_edge)
            continue

        try:
            _check_consistency(state, user_vars | set(pruned_vars), resolved_process)
        except (ValueError, ArithmeticError) as exc:
            return {"error": str(exc)}
        final_val = state[target_var]
        final_unit = VARIABLE_UNITS.get(target_var, "")
        final_answer_str = format_si_output(final_val, final_unit)

        return {
            "target": get_display_name(target_var),
            "result": final_val,
            "unit": final_unit,
            "final_answer_str": final_answer_str,
            "si_conversions": si_conversions,
            "steps": steps_str,
            "steps_detailed": steps_detailed,
            "warnings": warnings,
            "mode": mode,
            "process": resolved_process.value if resolved_process else None,
            "error": None,
        }

    return {"error": last_runtime_error or "Не удалось найти физически корректное решение."}
