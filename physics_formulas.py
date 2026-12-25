# physics_formulas.py
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

import math_engine
from variables import ThermoProcess, Variable


@dataclass(frozen=True)
class FormulaContext:
    """Контекст задачи, передаваемый в condition() при построении графа вывода."""
    known_values: dict[Variable, Any]
    user_vars: set[Variable]
    target_var: Variable
    process: ThermoProcess | None = None


@dataclass(frozen=True)
class Formula:
    id: str
    section: str
    name: str
    result_variable: Variable
    requires: tuple[Variable, ...]
    calc: Callable[[dict], float | str]
    pretty: str
    is_bridge: bool = False
    forward_only: bool = False
    is_symbolic: bool = False
    condition: Callable[[FormulaContext], bool] | None = None


def _deg_sin(deg: float) -> float:
    return math.sin(math.radians(deg))


def _deg_cos(deg: float) -> float:
    return math.cos(math.radians(deg))


def _safe_div(a: float, b: float) -> float:
    if abs(b) == 0.0:
        raise ZeroDivisionError("Деление на 0")
    return a / b


def _safe_sqrt(x: float) -> float:
    if x < 0:
        raise ValueError("math domain error: корень из отрицательного числа")
    return math.sqrt(x)


def _safe_ln(x: float) -> float:
    if x <= 0:
        raise ValueError("math domain error: логарифм неположительного числа")
    return math.log(x)


def _calc_photoeffect_ek(d: dict) -> float:
    e_ph = d[Variable.PHOTON_ENERGY]
    a_vyh = d[Variable.WORK_FUNCTION]
    if e_ph < a_vyh:
        raise ValueError("Фотоэффект невозможен: энергия фотона меньше работы выхода")
    return e_ph - a_vyh


_QUANTUM_VARS = {
    Variable.WORK_FUNCTION,
    Variable.PHOTON_ENERGY,
    Variable.FREQ_LIGHT,
    Variable.WAVELENGTH,
}

_THERMO_GAS_VARS = {
    Variable.PRESSURE,
    Variable.PRESSURE_1,
    Variable.PRESSURE_2,
    Variable.VOLUME,
    Variable.VOLUME_1,
    Variable.VOLUME_2,
    Variable.DELTA_V,
    Variable.TEMP,
    Variable.TEMP_1,
    Variable.TEMP_2,
    Variable.AMOUNT_SUBSTANCE,
    Variable.MOLAR_MASS,
    Variable.CONCENTRATION,
    Variable.INTERNAL_ENERGY,
    Variable.DELTA_U,
    Variable.DEGREES_OF_FREEDOM,
    Variable.C_V,
    Variable.C_P,
    Variable.ADIABATIC_INDEX,
}


def _no_friction(ctx: FormulaContext) -> bool:
    return (
        Variable.FRICTION_COEFF not in ctx.user_vars
        and Variable.FORCE_FRICTION not in ctx.user_vars
    )


def _is_not_gas_thermo(ctx: FormulaContext) -> bool:
    return ctx.process is None and not (ctx.user_vars & _THERMO_GAS_VARS)


FORMULAS_LIST: list[Formula] = [
    # =========================================================================
    # 1. МАТАНАЛИЗ И АНАЛИТИЧЕСКИЕ ФУНКЦИИ
    # =========================================================================
    Formula(
        id="calc_dx_dt",
        section="calculus",
        name="Производная координаты x'(t)",
        result_variable=Variable.V_FUNC,
        requires=(Variable.X_FUNC,),
        calc=lambda d: math_engine.symbolic_derivative_str(d[Variable.X_FUNC], "t"),
        pretty="v(t) = x'(t)",
        forward_only=True,
        is_symbolic=True,
    ),
    Formula(
        id="calc_dv_dt",
        section="calculus",
        name="Производная скорости v'(t)",
        result_variable=Variable.A_FUNC,
        requires=(Variable.V_FUNC,),
        calc=lambda d: math_engine.symbolic_derivative_str(d[Variable.V_FUNC], "t"),
        pretty="a(t) = v'(t)",
        forward_only=True,
        is_symbolic=True,
    ),
    Formula(
        id="calc_f_func",
        section="calculus",
        name="Зависимость силы от времени F(t) = m·a(t)",
        result_variable=Variable.F_FUNC,
        requires=(Variable.MASS, Variable.A_FUNC),
        calc=lambda d: math_engine.scale_function_str(d[Variable.A_FUNC], d[Variable.MASS], "t"),
        pretty="F(t) = m·a(t)",
        forward_only=True,
        is_symbolic=True,
    ),
    Formula(
        id="calc_eval_v",
        section="calculus",
        name="Значение скорости v(t) в момент t",
        result_variable=Variable.VELOCITY,
        requires=(Variable.V_FUNC, Variable.TIME),
        calc=lambda d: math_engine.eval_ast(d[Variable.V_FUNC], {"t": d[Variable.TIME]}),
        pretty="v = v(t)",
        forward_only=True,
    ),
    Formula(
        id="calc_eval_a",
        section="calculus",
        name="Значение ускорения a(t) в момент t",
        result_variable=Variable.ACCELERATION,
        requires=(Variable.A_FUNC, Variable.TIME),
        calc=lambda d: math_engine.eval_ast(d[Variable.A_FUNC], {"t": d[Variable.TIME]}),
        pretty="a = a(t)",
        forward_only=True,
    ),
    Formula(
        id="calc_int_a_with_v0",
        section="calculus",
        name="Интеграл ускорения с начальной скоростью v = v0 + ∫a(t)dt",
        result_variable=Variable.VELOCITY,
        requires=(Variable.VELOCITY_0, Variable.A_FUNC, Variable.TIME_START, Variable.TIME_END),
        calc=lambda d: d[Variable.VELOCITY_0]
        + math_engine.definite_integral(
            d[Variable.A_FUNC], d[Variable.TIME_START], d[Variable.TIME_END]
        ),
        pretty="v = v0 + ∫a(t)dt",
        forward_only=True,
    ),
    Formula(
        id="calc_int_a_zero_v0",
        section="calculus",
        name="Интеграл ускорения (при v0 = 0) v = ∫a(t)dt",
        result_variable=Variable.VELOCITY,
        requires=(Variable.A_FUNC, Variable.TIME_START, Variable.TIME_END),
        calc=lambda d: math_engine.definite_integral(
            d[Variable.A_FUNC], d[Variable.TIME_START], d[Variable.TIME_END]
        ),
        pretty="v = ∫a(t)dt",
        forward_only=True,
        condition=lambda ctx: (
            Variable.VELOCITY_0 not in ctx.user_vars
            or ctx.known_values.get(Variable.VELOCITY_0) == 0.0
        ),
    ),
    Formula(
        id="calc_int_v",
        section="calculus",
        name="Интеграл скорости S = ∫v(t)dt",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.V_FUNC, Variable.TIME_START, Variable.TIME_END),
        calc=lambda d: math_engine.definite_integral(
            d[Variable.V_FUNC], d[Variable.TIME_START], d[Variable.TIME_END]
        ),
        pretty="S = ∫v(t)dt",
        forward_only=True,
    ),

    # =========================================================================
    # 2. КИНЕМАТИКА И ДВИЖЕНИЕ ПО ОКРУЖНОСТИ
    # =========================================================================
    Formula(
        id="kin_incline_path",
        section="kinematics",
        name="Путь по наклонной плоскости через высоту",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.HEIGHT, Variable.ANGLE),
        calc=lambda d: _safe_div(d[Variable.HEIGHT], _deg_sin(d[Variable.ANGLE])),
        pretty="S = h / sin(α)",
        forward_only=True,
    ),
    Formula(
        id="kin_v_at",
        section="kinematics",
        name="Скорость при равноускоренном движении",
        result_variable=Variable.VELOCITY,
        requires=(Variable.VELOCITY_0, Variable.ACCELERATION, Variable.TIME),
        calc=lambda d: d[Variable.VELOCITY_0] + d[Variable.ACCELERATION] * d[Variable.TIME],
        pretty="v = v0 + a·t",
    ),
    Formula(
        id="kin_s_v0t_at2",
        section="kinematics",
        name="Перемещение при равноускоренном движении",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.VELOCITY_0, Variable.TIME, Variable.ACCELERATION),
        calc=lambda d: d[Variable.VELOCITY_0] * d[Variable.TIME]
        + 0.5 * d[Variable.ACCELERATION] * (d[Variable.TIME] ** 2),
        pretty="S = v0·t + a·t² / 2",
    ),
    Formula(
        id="kin_a_2s_t2",
        section="kinematics",
        name="Ускорение через путь и время (без начальной скорости)",
        result_variable=Variable.ACCELERATION,
        requires=(Variable.DISPLACEMENT, Variable.TIME),
        calc=lambda d: _safe_div(2.0 * d[Variable.DISPLACEMENT], d[Variable.TIME] ** 2),
        pretty="a = 2·S / t²",
        condition=lambda ctx: (
            Variable.VELOCITY_0 not in ctx.user_vars
            or ctx.known_values.get(Variable.VELOCITY_0) == 0.0
        ),
    ),
    Formula(
        id="kin_s_avg_v",
        section="kinematics",
        name="Перемещение через среднюю скорость",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.VELOCITY_0, Variable.VELOCITY, Variable.TIME),
        calc=lambda d: 0.5 * (d[Variable.VELOCITY_0] + d[Variable.VELOCITY]) * d[Variable.TIME],
        pretty="S = (v0 + v)·t / 2",
    ),
    Formula(
        id="kin_v2_v02_2as",
        section="kinematics",
        name="Формула перемещения без времени v² - v0² = 2·a·S",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.VELOCITY, Variable.VELOCITY_0, Variable.ACCELERATION),
        calc=lambda d: _safe_div(
            (d[Variable.VELOCITY] ** 2) - (d[Variable.VELOCITY_0] ** 2),
            2.0 * d[Variable.ACCELERATION],
        ),
        pretty="S = (v² - v0²) / (2·a)",
    ),
    Formula(
        id="kin_omega_freq",
        section="kinematics",
        name="Угловая скорость через частоту",
        result_variable=Variable.OMEGA,
        requires=(Variable.FREQUENCY_ROT,),
        calc=lambda d: 2.0 * math.pi * d[Variable.FREQUENCY_ROT],
        pretty="ω = 2π·ν",
    ),
    Formula(
        id="kin_period_freq",
        section="kinematics",
        name="Период обращения через частоту",
        result_variable=Variable.PERIOD,
        requires=(Variable.FREQUENCY_ROT,),
        calc=lambda d: _safe_div(1.0, d[Variable.FREQUENCY_ROT]),
        pretty="T = 1 / ν",
    ),
    Formula(
        id="kin_omega_period",
        section="kinematics",
        name="Угловая скорость через период",
        result_variable=Variable.OMEGA,
        requires=(Variable.PERIOD,),
        calc=lambda d: _safe_div(2.0 * math.pi, d[Variable.PERIOD]),
        pretty="ω = 2π / T",
    ),
    Formula(
        id="kin_v_omega_r",
        section="kinematics",
        name="Линейная скорость при движении по окружности",
        result_variable=Variable.VELOCITY,
        requires=(Variable.OMEGA, Variable.RADIUS),
        calc=lambda d: d[Variable.OMEGA] * d[Variable.RADIUS],
        pretty="v = ω·R",
    ),
    Formula(
        id="kin_centripetal_a",
        section="kinematics",
        name="Центростремительное ускорение",
        result_variable=Variable.ACCELERATION,
        requires=(Variable.VELOCITY, Variable.RADIUS),
        calc=lambda d: _safe_div(d[Variable.VELOCITY] ** 2, d[Variable.RADIUS]),
        pretty="a = v² / R",
        condition=lambda ctx: (
            Variable.VELOCITY_0 not in ctx.user_vars
            and Variable.DISPLACEMENT not in ctx.user_vars
        ),
    ),
    Formula(
        id="kin_turn_vmax",
        section="kinematics",
        name="Максимальная скорость в повороте по трению",
        result_variable=Variable.VELOCITY_MAX,
        requires=(Variable.FRICTION_COEFF, Variable.G_ACCEL, Variable.RADIUS),
        calc=lambda d: _safe_sqrt(
            d[Variable.FRICTION_COEFF] * d[Variable.G_ACCEL] * d[Variable.RADIUS]
        ),
        pretty="v_max = √(μ·g·R)",
    ),
    Formula(
        id="kin_turn_v",
        section="kinematics",
        name="Скорость в повороте по трению (алиас v)",
        result_variable=Variable.VELOCITY,
        requires=(Variable.FRICTION_COEFF, Variable.G_ACCEL, Variable.RADIUS),
        calc=lambda d: _safe_sqrt(
            d[Variable.FRICTION_COEFF] * d[Variable.G_ACCEL] * d[Variable.RADIUS]
        ),
        pretty="v = √(μ·g·R)",
        condition=lambda ctx: (
            Variable.CHARGE not in ctx.user_vars
            and Variable.MAGNETIC_B not in ctx.user_vars
        ),
    ),
    Formula(
        id="kin_turn_angle",
        section="kinematics",
        name="Предельный угол наклона мотоциклиста в повороте",
        result_variable=Variable.ANGLE,
        requires=(Variable.FRICTION_COEFF,),
        calc=lambda d: math.degrees(math.atan(d[Variable.FRICTION_COEFF])),
        pretty="α = arctg(μ)",
        condition=lambda ctx: (
            ctx.target_var == Variable.ANGLE
            and Variable.FORCE not in ctx.user_vars
            and Variable.FORCE_PULL not in ctx.user_vars
        ),
    ),

    # =========================================================================
    # 3. ДИНАМИКА, СИЛЫ, ГИДРОСТАТИКА
    # =========================================================================
    Formula(
        id="dyn_newton_2",
        section="dynamics",
        name="Второй закон Ньютона",
        result_variable=Variable.FORCE,
        requires=(Variable.MASS, Variable.ACCELERATION),
        calc=lambda d: d[Variable.MASS] * d[Variable.ACCELERATION],
        pretty="F = m·a",
    ),
    Formula(
        id="dyn_normal_horizontal",
        section="dynamics",
        name="Нормальная реакция на горизонтальной поверхности",
        result_variable=Variable.NORMAL_FORCE,
        requires=(Variable.MASS, Variable.G_ACCEL),
        calc=lambda d: d[Variable.MASS] * d[Variable.G_ACCEL],
        pretty="N = m·g",
        condition=lambda ctx: Variable.ANGLE not in ctx.user_vars,
    ),
    Formula(
        id="dyn_normal_incline",
        section="dynamics",
        name="Нормальная реакция на наклонной плоскости",
        result_variable=Variable.NORMAL_FORCE,
        requires=(Variable.MASS, Variable.G_ACCEL, Variable.ANGLE),
        calc=lambda d: d[Variable.MASS] * d[Variable.G_ACCEL] * _deg_cos(d[Variable.ANGLE]),
        pretty="N = m·g·cos(α)",
        condition=lambda ctx: (
            Variable.ANGLE in ctx.user_vars
            and Variable.FORCE not in ctx.user_vars
        ),
    ),
    Formula(
        id="dyn_normal_force_up_angle",
        section="dynamics",
        name="Нормальная реакция с силой под углом вверх",
        result_variable=Variable.NORMAL_FORCE,
        requires=(Variable.MASS, Variable.G_ACCEL, Variable.FORCE, Variable.ANGLE),
        calc=lambda d: d[Variable.MASS] * d[Variable.G_ACCEL]
        - d[Variable.FORCE] * _deg_sin(d[Variable.ANGLE]),
        pretty="N = m·g - F·sin(α)",
        condition=lambda ctx: (
            Variable.FORCE in ctx.user_vars
            and Variable.ANGLE in ctx.user_vars
            and Variable.FORCE_PULL not in ctx.user_vars
        ),
    ),
    Formula(
        id="dyn_friction",
        section="dynamics",
        name="Сила трения скольжения",
        result_variable=Variable.FORCE_FRICTION,
        requires=(Variable.FRICTION_COEFF, Variable.NORMAL_FORCE),
        calc=lambda d: d[Variable.FRICTION_COEFF] * d[Variable.NORMAL_FORCE],
        pretty="F_тр = μ·N",
    ),
    Formula(
        id="dyn_incline_pull",
        section="dynamics",
        name="Сила тяги вверх по наклонной плоскости с ускорением",
        result_variable=Variable.FORCE_PULL,
        requires=(
            Variable.MASS,
            Variable.ACCELERATION,
            Variable.G_ACCEL,
            Variable.ANGLE,
            Variable.FRICTION_COEFF,
        ),
        calc=lambda d: d[Variable.MASS]
        * (
            d[Variable.ACCELERATION]
            + d[Variable.G_ACCEL] * _deg_sin(d[Variable.ANGLE])
            + d[Variable.FRICTION_COEFF] * d[Variable.G_ACCEL] * _deg_cos(d[Variable.ANGLE])
        ),
        pretty="F_тяги = m·(a + g·sin(α) + μ·g·cos(α))",
    ),
    Formula(
        id="dyn_incline_force",
        section="dynamics",
        name="Сила F вверх по наклонной плоскости с ускорением",
        result_variable=Variable.FORCE,
        requires=(
            Variable.MASS,
            Variable.ACCELERATION,
            Variable.G_ACCEL,
            Variable.ANGLE,
            Variable.FRICTION_COEFF,
        ),
        calc=lambda d: d[Variable.MASS]
        * (
            d[Variable.ACCELERATION]
            + d[Variable.G_ACCEL] * _deg_sin(d[Variable.ANGLE])
            + d[Variable.FRICTION_COEFF] * d[Variable.G_ACCEL] * _deg_cos(d[Variable.ANGLE])
        ),
        pretty="F = m·(a + g·sin(α) + μ·g·cos(α))",
    ),
    Formula(
        id="dyn_hooke_pull",
        section="dynamics",
        name="Закон Гука (через силу тяги)",
