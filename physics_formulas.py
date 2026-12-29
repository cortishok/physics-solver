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
    return 0.0 if deg == 90 else math.cos(math.radians(deg))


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


def _non_photon_count(ctx):
    return not ctx.user_vars & {Variable.PHOTON_ENERGY, Variable.FREQ_LIGHT,
                               Variable.WAVELENGTH, Variable.MOMENTUM_PHOTONS}


def _uniform(ctx):
    v = Variable
    return (ctx.target_var in {v.DISPLACEMENT, v.TIME, v.VELOCITY}
            and not ctx.user_vars & {v.VELOCITY_0, v.FORCE, v.FORCE_PULL,
                v.A_FUNC, v.V_FUNC, v.X_FUNC, v.ANGLE, v.OMEGA, v.RADIUS}
            and ctx.known_values.get(v.ACCELERATION, 0) == 0)


def _constant_acceleration(ctx):
    return not ctx.user_vars & {Variable.X_FUNC, Variable.V_FUNC, Variable.A_FUNC,
                                Variable.F_FUNC, Variable.OMEGA, Variable.FREQUENCY_ROT}


def _integrate_velocity_from_zero(d):
    return math_engine.definite_integral(d[Variable.V_FUNC], 0, d[Variable.TIME])


FORMULAS_LIST: list[Formula] = [
    # =========================================================================
    # 1. МАТАНАЛИЗ И АНАЛИТИЧЕСКИЕ ФУНКЦИИ
    # =========================================================================
    Formula("calc_int_force", "calculus", "Работа переменной силы", Variable.WORK,
            (Variable.FORCE_X, Variable.COORD_START, Variable.COORD_END),
            lambda d: math_engine.definite_integral(d[Variable.FORCE_X], d[Variable.COORD_START],
                                                   d[Variable.COORD_END], var="x"),
            "A = ∫F(x)dx", forward_only=True),
    Formula("calc_int_current", "calculus", "Заряд", Variable.CHARGE,
            (Variable.CURRENT_FUNC, Variable.TIME_START, Variable.TIME_END),
            lambda d: math_engine.definite_integral(d[Variable.CURRENT_FUNC], d[Variable.TIME_START],
                                                   d[Variable.TIME_END]),
            "q = ∫i(t)dt", forward_only=True),
    Formula("calc_eval_force", "calculus", "Значение силы", Variable.FORCE,
            (Variable.F_FUNC, Variable.TIME),
            lambda d: math_engine.eval_ast(d[Variable.F_FUNC], {"t": d[Variable.TIME]}),
            "F = F(t)", forward_only=True),
    Formula("calc_int_v_from_zero", "calculus", "Перемещение от начала отсчёта",
            Variable.DISPLACEMENT, (Variable.V_FUNC, Variable.TIME),
            _integrate_velocity_from_zero, "S = ∫₀ᵗ v(τ)dτ", forward_only=True,
            condition=lambda ctx: Variable.TIME_START not in ctx.user_vars),
    Formula("kin_uniform", "kinematics", "Равномерное движение", Variable.DISPLACEMENT,
            (Variable.VELOCITY, Variable.TIME),
            lambda d: d[Variable.VELOCITY]*d[Variable.TIME], "S = v·t (v = const)",
            condition=_uniform),
    Formula("kin_s_final", "kinematics", "Перемещение через конечную скорость",
            Variable.DISPLACEMENT, (Variable.VELOCITY, Variable.TIME, Variable.ACCELERATION),
            lambda d: d[Variable.VELOCITY]*d[Variable.TIME] - .5*d[Variable.ACCELERATION]*d[Variable.TIME]**2,
            "S = v·t − a·t²/2", condition=_constant_acceleration),
    Formula("kin_a_final", "kinematics", "Ускорение через конечную скорость",
            Variable.ACCELERATION, (Variable.VELOCITY, Variable.TIME, Variable.DISPLACEMENT),
            lambda d: 2*(d[Variable.VELOCITY]*d[Variable.TIME] - d[Variable.DISPLACEMENT])/d[Variable.TIME]**2,
            "a = 2(v·t − S)/t²", forward_only=True, condition=_constant_acceleration),
    Formula("el_charge", "electrodynamics", "Заряд при постоянном токе", Variable.CHARGE,
            (Variable.CURRENT, Variable.TIME), lambda d: d[Variable.CURRENT]*d[Variable.TIME],
            "q = I·t", condition=lambda ctx: (Variable.CURRENT_FUNC not in ctx.user_vars
                and Variable.MAGNETIC_B not in ctx.user_vars)),
    Formula("el_power_resistor", "electrodynamics", "Мощность на сопротивлении", Variable.POWER_EL,
            (Variable.CURRENT, Variable.RESISTANCE), lambda d: d[Variable.CURRENT]**2*d[Variable.RESISTANCE],
            "P = I²·R"),
    Formula("el_power_voltage", "electrodynamics", "Мощность на сопротивлении", Variable.POWER_EL,
            (Variable.VOLTAGE, Variable.RESISTANCE), lambda d: d[Variable.VOLTAGE]**2/d[Variable.RESISTANCE],
            "P = U²/R"),
    Formula("el_heat_power", "electrodynamics", "Тепло резистора", Variable.Q_JOULE,
            (Variable.POWER_EL, Variable.TIME), lambda d: d[Variable.POWER_EL]*d[Variable.TIME],
            "Q_Дж = P·t"),
    Formula("calc_eval_v_end", "calculus", "Скорость в конце интервала", Variable.VELOCITY,
            (Variable.V_FUNC, Variable.TIME_END),
            lambda d: math_engine.eval_ast(d[Variable.V_FUNC], {"t": d[Variable.TIME_END]}),
            "v = v(t_end)", forward_only=True, condition=lambda ctx: Variable.TIME not in ctx.user_vars),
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
        condition=lambda ctx: Variable.A_FUNC in ctx.user_vars and Variable.V_FUNC not in ctx.user_vars,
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
        condition=lambda ctx: Variable.FORCE not in ctx.user_vars,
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
        condition=_constant_acceleration,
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
        condition=_constant_acceleration,
        pretty="S = v0·t + a·t² / 2",
    ),

    Formula(
        id="kin_s_avg_v",
        section="kinematics",
        name="Перемещение через среднюю скорость",
        result_variable=Variable.DISPLACEMENT,
        requires=(Variable.VELOCITY_0, Variable.VELOCITY, Variable.TIME),
        calc=lambda d: 0.5 * (d[Variable.VELOCITY_0] + d[Variable.VELOCITY]) * d[Variable.TIME],
        condition=_constant_acceleration,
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
        condition=_constant_acceleration,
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
            and (Variable.RADIUS in ctx.user_vars or ctx.target_var == Variable.RADIUS)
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
        id="kin_turn_angle",
        forward_only=True,
        section="kinematics",
        name="Предельный угол наклона мотоциклиста в повороте",
        result_variable=Variable.ANGLE,
        requires=(Variable.FRICTION_COEFF,),
        calc=lambda d: math.degrees(math.atan(d[Variable.FRICTION_COEFF])),
        pretty="α = arctg(μ)",
        condition=lambda ctx: (
            ctx.target_var == Variable.ANGLE
            and Variable.NORMAL_FORCE not in ctx.user_vars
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
        condition=lambda ctx: Variable.ANGLE not in ctx.user_vars and ctx.target_var != Variable.ANGLE,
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
            (Variable.ANGLE in ctx.user_vars or ctx.target_var == Variable.ANGLE)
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
        condition=lambda ctx: Variable.ANGLE in ctx.user_vars,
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
        id="dyn_hooke_pull",
        section="dynamics",
        name="Закон Гука (через силу тяги)",
        result_variable=Variable.FORCE_PULL,
        requires=(Variable.SPRING_K, Variable.SPRING_X),
        calc=lambda d: d[Variable.SPRING_K] * d[Variable.SPRING_X],
        pretty="F_тяги = k·x",
    ),
    Formula(
        id="dyn_hooke_force",
        section="dynamics",
        name="Закон Гука",
        result_variable=Variable.FORCE,
        requires=(Variable.SPRING_K, Variable.SPRING_X),
        calc=lambda d: d[Variable.SPRING_K] * d[Variable.SPRING_X],
        pretty="F = k·x",
        condition=lambda ctx: Variable.FORCE_PULL not in ctx.user_vars,
    ),
    Formula(
        id="dyn_weight_elevator",
        condition=lambda ctx: not ctx.user_vars & {Variable.RADIUS, Variable.OMEGA, Variable.ANGLE},
        section="dynamics",
        name="Вес тела при движении с вертикальным ускорением (a > 0 вверх, a < 0 вниз)",
        result_variable=Variable.WEIGHT,
        requires=(Variable.MASS, Variable.G_ACCEL, Variable.ACCELERATION),
        calc=lambda d: d[Variable.MASS] * (d[Variable.G_ACCEL] + d[Variable.ACCELERATION]),
        pretty="P = m·(g + a)",
    ),
    Formula(
        id="dyn_linked_blocks_tension",
        forward_only=True,
        section="dynamics",
        name="Система 2×2 для связанных грузов: натяжение нити T",
        result_variable=Variable.TENSION,
        requires=(
            Variable.MASS_1,
            Variable.MASS_2,
            Variable.FORCE,
            Variable.FRICTION_COEFF,
            Variable.G_ACCEL,
        ),
        calc=lambda d: math_engine.solve_linear_2x2(
            d[Variable.MASS_1],
            1.0,
            d[Variable.FORCE] - d[Variable.FRICTION_COEFF] * d[Variable.MASS_1] * d[Variable.G_ACCEL],
            d[Variable.MASS_2],
            -1.0,
            -d[Variable.FRICTION_COEFF] * d[Variable.MASS_2] * d[Variable.G_ACCEL],
        )[1],
        pretty="Система 2×2: {m1·a + T = F - μ·m1·g; m2·a - T = -μ·m2·g}",
    ),

    Formula(
        id="dyn_inelastic_collision",
        section="dynamics",
        name="Скорость после абсолютно неупругого соударения",
        result_variable=Variable.U_SPEED,
        requires=(Variable.MASS_1, Variable.MASS_2, Variable.VELOCITY_1, Variable.VELOCITY_2),
        calc=lambda d: _safe_div(
            d[Variable.MASS_1] * d[Variable.VELOCITY_1] + d[Variable.MASS_2] * d[Variable.VELOCITY_2],
            d[Variable.MASS_1] + d[Variable.MASS_2],
        ),
        pretty="u = (m1·v1 + m2·v2) / (m1 + m2)",
    ),
    Formula(
        id="dyn_momentum",
        section="dynamics",
        name="Механический импульс тела",
        result_variable=Variable.MOMENTUM,
        requires=(Variable.MASS, Variable.VELOCITY),
        calc=lambda d: d[Variable.MASS] * d[Variable.VELOCITY],
        pretty="p = m·v",
    ),
    Formula(
        id="dyn_density_mass",
        section="dynamics",
        name="Масса через плотность и объём",
        result_variable=Variable.MASS,
        requires=(Variable.DENSITY, Variable.VOLUME),
        calc=lambda d: d[Variable.DENSITY] * d[Variable.VOLUME],
        pretty="m = ρ·V",
    ),
    Formula(
        id="dyn_pressure_force",
        condition=lambda ctx: ctx.process is None,
        section="dynamics",
        name="Давление через силу и площадь",
        result_variable=Variable.PRESSURE,
        requires=(Variable.FORCE, Variable.AREA),
        calc=lambda d: _safe_div(d[Variable.FORCE], d[Variable.AREA]),
        pretty="p = F / S",
    ),
    Formula(
        id="dyn_archimedes",
        condition=lambda ctx: Variable.DENSITY in ctx.user_vars or Variable.ARCHIMEDES_FORCE in ctx.user_vars,
        section="dynamics",
        name="Сила Архимеда",
        result_variable=Variable.ARCHIMEDES_FORCE,
        requires=(Variable.DENSITY, Variable.G_ACCEL, Variable.VOLUME),
        calc=lambda d: d[Variable.DENSITY] * d[Variable.G_ACCEL] * d[Variable.VOLUME],
        pretty="F_A = ρ·g·V",
    ),

    # =========================================================================
    # 4. РАБОТА, ЭНЕРГИЯ, МОЩНОСТЬ И МОСТЫ СОХРАНЕНИЯ
    # =========================================================================
    Formula(
        id="en_kinetic",
        section="energy",
        name="Кинетическая энергия",
        result_variable=Variable.KINETIC_ENERGY,
        requires=(Variable.MASS, Variable.VELOCITY),
        calc=lambda d: 0.5 * d[Variable.MASS] * (d[Variable.VELOCITY] ** 2),
        pretty="E_k = m·v² / 2",
    ),
    Formula(
        id="en_kinetic_v0",
        section="energy",
        name="Начальная кинетическая энергия при торможении",
        result_variable=Variable.KINETIC_ENERGY,
        requires=(Variable.MASS, Variable.VELOCITY_0),
        calc=lambda d: 0.5 * d[Variable.MASS] * (d[Variable.VELOCITY_0] ** 2),
        pretty="E_k = m·v0² / 2",
        condition=lambda ctx: (ctx.target_var == Variable.KINETIC_ENERGY
            and ctx.user_vars <= {Variable.MASS, Variable.VELOCITY_0, Variable.G_ACCEL}),
        forward_only=True,
    ),
    Formula(
        id="en_potential",
        section="energy",
        name="Потенциальная энергия в поле тяжести",
        result_variable=Variable.POTENTIAL_ENERGY,
        requires=(Variable.MASS, Variable.G_ACCEL, Variable.HEIGHT),
        calc=lambda d: d[Variable.MASS] * d[Variable.G_ACCEL] * d[Variable.HEIGHT],
        pretty="E_p = m·g·h",
    ),
    Formula(
        id="en_mech_total",
        section="energy",
        name="Полная механическая энергия",
        result_variable=Variable.MECHANICAL_ENERGY,
        requires=(Variable.KINETIC_ENERGY, Variable.POTENTIAL_ENERGY),
        calc=lambda d: d[Variable.KINETIC_ENERGY] + d[Variable.POTENTIAL_ENERGY],
        pretty="E_mech = E_k + E_p",
    ),
    Formula("en_net_work", "energy", "Работа равнодействующей", Variable.WORK,
            (Variable.MASS, Variable.VELOCITY_0, Variable.VELOCITY),
            lambda d: .5*d[Variable.MASS]*(d[Variable.VELOCITY]-d[Variable.VELOCITY_0])
                       *(d[Variable.VELOCITY]+d[Variable.VELOCITY_0]),
            "A = m·(v² − v0²)/2", forward_only=True,
            condition=lambda ctx: ctx.process is None and Variable.FORCE_X not in ctx.user_vars),
    Formula("el_work", "electrodynamics", "Работа постоянного тока", Variable.WORK,
            (Variable.POWER_EL, Variable.TIME),
            lambda d: d[Variable.POWER_EL]*d[Variable.TIME], "A = P_el·t",
            condition=lambda ctx: (ctx.process is None and bool(ctx.user_vars & {
                Variable.CURRENT,Variable.VOLTAGE,Variable.RESISTANCE,Variable.POWER_EL})
                and not ctx.user_vars & {Variable.EFFICIENCY,Variable.FORCE,Variable.VELOCITY,
                                         Variable.POWER_MECH,Variable.FORCE_X})),
    Formula(
        id="en_work_fs",
        condition=lambda ctx: ctx.process is None and not ctx.user_vars & {
            Variable.FORCE_X, Variable.F_FUNC, Variable.X_FUNC, Variable.V_FUNC, Variable.A_FUNC,
            Variable.SPRING_X, Variable.RADIUS, Variable.OMEGA},
        section="energy",
        name="Механическая работа через силу и путь",
        result_variable=Variable.WORK,
        requires=(Variable.FORCE, Variable.DISPLACEMENT),
        calc=lambda d: d[Variable.FORCE] * d[Variable.DISPLACEMENT],
        pretty="A = F·S",
    ),
    Formula(
        id="en_power_mech",
        section="energy",
        name="Механическая мощность N = A / t",
        result_variable=Variable.POWER_MECH,
        requires=(Variable.WORK, Variable.TIME),
        calc=lambda d: _safe_div(d[Variable.WORK], d[Variable.TIME]),
        pretty="N = A / t",
    ),
    Formula(
        id="en_power_eta",
        condition=lambda ctx: (Variable.EFFICIENCY in ctx.user_vars or
            bool(ctx.user_vars & {Variable.POWER_MECH, Variable.WORK})),
        section="energy",
        name="Затраченная электрическая мощность через КПД",
        result_variable=Variable.POWER_EL,
        requires=(Variable.POWER_MECH, Variable.EFFICIENCY),
        calc=lambda d: _safe_div(d[Variable.POWER_MECH], d[Variable.EFFICIENCY]),
        pretty="P_el = N / η",
    ),

    # =========================================================================
    # 5. ОСНОВЫ МКТ И УРАВНЕНИЕ СОСТОЯНИЯ ИДЕАЛЬНОГО ГАЗА
    # =========================================================================
    Formula(
        id="mkt_mass_nu_molar",
        section="mkt",
        name="Масса вещества через количество вещества и молярную массу",
        result_variable=Variable.MASS,
        requires=(Variable.AMOUNT_SUBSTANCE, Variable.MOLAR_MASS),
        calc=lambda d: d[Variable.AMOUNT_SUBSTANCE] * d[Variable.MOLAR_MASS],
        pretty="m = ν·M",
    ),
    Formula(
        id="mkt_particles_nu",
        condition=_non_photon_count,
        section="mkt",
        name="Число молекул через количество вещества и число Авогадро",
        result_variable=Variable.PARTICLES_COUNT,
        requires=(Variable.AMOUNT_SUBSTANCE, Variable.AVOGADRO),
        calc=lambda d: d[Variable.AMOUNT_SUBSTANCE] * d[Variable.AVOGADRO],
        pretty="N = ν·N_A",
    ),
    Formula(
        id="mkt_molar_m0",
        section="mkt",
        name="Молярная масса через массу одной молекулы",
        result_variable=Variable.MOLAR_MASS,
        requires=(Variable.MOLECULE_MASS, Variable.AVOGADRO),
        calc=lambda d: d[Variable.MOLECULE_MASS] * d[Variable.AVOGADRO],
        pretty="M = m0·N_A",
    ),
    Formula(
        id="mkt_concentration",
        condition=_non_photon_count,
        section="mkt",
        name="Число молекул через концентрацию и объём",
        result_variable=Variable.PARTICLES_COUNT,
        requires=(Variable.CONCENTRATION, Variable.VOLUME),
        calc=lambda d: d[Variable.CONCENTRATION] * d[Variable.VOLUME],
        pretty="N = n·V",
    ),
    Formula(
        id="mkt_p_nkt",
        section="mkt",
        name="Связь давления, концентрации и температуры",
        result_variable=Variable.PRESSURE,
        requires=(Variable.CONCENTRATION, Variable.BOLTZMANN, Variable.TEMP),
        calc=lambda d: d[Variable.CONCENTRATION] * d[Variable.BOLTZMANN] * d[Variable.TEMP],
        pretty="p = n·k·T",
    ),
    Formula(
        id="mkt_ek_avg",
        section="mkt",
        name="Средняя кинетическая энергия поступательного движения молекулы",
        result_variable=Variable.E_K_AVG,
        requires=(Variable.BOLTZMANN, Variable.TEMP),
        calc=lambda d: 1.5 * d[Variable.BOLTZMANN] * d[Variable.TEMP],
        pretty="E_k_avg = (3/2)·k·T",
    ),
    Formula(
        id="mkt_p_n_ek",
        section="mkt",
        name="Основное уравнение МКТ (через среднюю кинетическую энергию)",
        result_variable=Variable.PRESSURE,
        requires=(Variable.CONCENTRATION, Variable.E_K_AVG),
        calc=lambda d: (2.0 / 3.0) * d[Variable.CONCENTRATION] * d[Variable.E_K_AVG],
        pretty="p = (2/3)·n·E_k_avg",
    ),
    Formula(
        id="mkt_main_n_m0_vrms",
        section="mkt",
        name="Основное уравнение МКТ (через массу молекулы и скорость)",
        result_variable=Variable.PRESSURE,
        requires=(Variable.CONCENTRATION, Variable.MOLECULE_MASS, Variable.V_RMS),
        calc=lambda d: (1.0 / 3.0)
        * d[Variable.CONCENTRATION]
        * d[Variable.MOLECULE_MASS]
        * (d[Variable.V_RMS] ** 2),
        pretty="p = (1/3)·n·m0·v_кв²",
    ),
    Formula(
        id="mkt_main_rho_vrms",
        section="mkt",
        name="Основное уравнение МКТ через плотность и среднеквадратичную скорость",
        result_variable=Variable.PRESSURE,
        requires=(Variable.DENSITY, Variable.V_RMS),
        calc=lambda d: (1.0 / 3.0) * d[Variable.DENSITY] * (d[Variable.V_RMS] ** 2),
        pretty="p = (1/3)·ρ·v_кв²",
    ),
    Formula(
        id="mkt_vrms_rtm",
        section="mkt",
        name="Среднеквадратичная скорость молекул (через молярную массу)",
        result_variable=Variable.V_RMS,
        requires=(Variable.GAS_CONSTANT, Variable.TEMP, Variable.MOLAR_MASS),
        calc=lambda d: _safe_sqrt(
            _safe_div(3.0 * d[Variable.GAS_CONSTANT] * d[Variable.TEMP], d[Variable.MOLAR_MASS])
        ),
        pretty="v_кв = √(3·R·T / M)",
    ),
    Formula(
        id="mkt_vrms_ktm0",
        section="mkt",
        name="Среднеквадратичная скорость молекул (через массу молекулы)",
        result_variable=Variable.V_RMS,
        requires=(Variable.BOLTZMANN, Variable.TEMP, Variable.MOLECULE_MASS),
        calc=lambda d: _safe_sqrt(
            _safe_div(3.0 * d[Variable.BOLTZMANN] * d[Variable.TEMP], d[Variable.MOLECULE_MASS])
        ),
        pretty="v_кв = √(3·k·T / m0)",
    ),
    Formula(
        id="mkt_mendeleev_p",
        section="mkt",
        name="Уравнение Менделеева–Клапейрона (давление)",
        result_variable=Variable.PRESSURE,
        requires=(Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT, Variable.TEMP, Variable.VOLUME),
        calc=lambda d: _safe_div(
            d[Variable.AMOUNT_SUBSTANCE] * d[Variable.GAS_CONSTANT] * d[Variable.TEMP],
            d[Variable.VOLUME],
        ),
        pretty="p = ν·R·T / V",
    ),
    Formula(
        id="mkt_mendeleev_v",
        section="mkt",
        name="Уравнение Менделеева–Клапейрона (объём)",
        result_variable=Variable.VOLUME,
        requires=(Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT, Variable.TEMP, Variable.PRESSURE),
        calc=lambda d: _safe_div(
            d[Variable.AMOUNT_SUBSTANCE] * d[Variable.GAS_CONSTANT] * d[Variable.TEMP],
            d[Variable.PRESSURE],
        ),
        pretty="V = ν·R·T / p",
    ),
    Formula(
        id="mkt_clapeyron_density",
        section="mkt",
        name="Уравнение состояния идеального газа через плотность",
        result_variable=Variable.PRESSURE,
        requires=(Variable.DENSITY, Variable.GAS_CONSTANT, Variable.TEMP, Variable.MOLAR_MASS),
        calc=lambda d: _safe_div(
            d[Variable.DENSITY] * d[Variable.GAS_CONSTANT] * d[Variable.TEMP],
            d[Variable.MOLAR_MASS],
        ),
        pretty="p = ρ·R·T / M",
    ),

    # =========================================================================
    # 6. ГАЗОВЫЕ ЗАКОНЫ (ПЕРЕХОДЫ 1 -> 2) И ТЕРМОДИНАМИКА
    # =========================================================================
    Formula(
        id="thermo_delta_t",
        section="thermodynamics",
        name="Изменение температуры ΔT = T2 - T1",
        result_variable=Variable.DELTA_TEMP,
        requires=(Variable.TEMP_1, Variable.TEMP_2),
        calc=lambda d: d[Variable.TEMP_2] - d[Variable.TEMP_1],
        pretty="ΔT = T2 - T1",
    ),
    Formula(
        id="thermo_delta_v",
        section="thermodynamics",
        name="Изменение объёма ΔV = V2 - V1",
        result_variable=Variable.DELTA_V,
        requires=(Variable.VOLUME_1, Variable.VOLUME_2),
        calc=lambda d: d[Variable.VOLUME_2] - d[Variable.VOLUME_1],
        pretty="ΔV = V2 - V1",
    ),
    Formula(
        id="thermo_combined_gas_law",
        section="thermodynamics",
        name="Объединённый газовый закон (закон Клапейрона)",
        result_variable=Variable.PRESSURE_2,
        requires=(
            Variable.PRESSURE_1,
            Variable.VOLUME_1,
            Variable.TEMP_1,
            Variable.VOLUME_2,
            Variable.TEMP_2,
        ),
        calc=lambda d: _safe_div(
            d[Variable.PRESSURE_1] * d[Variable.VOLUME_1] * d[Variable.TEMP_2],
            d[Variable.VOLUME_2] * d[Variable.TEMP_1],
        ),
        pretty="p2 = p1·V1·T2 / (V2·T1)",
    ),
    Formula(
        id="thermo_boyle_mariotte",
        section="thermodynamics",
        name="Закон Бойля–Мариотта (изотермический процесс)",
        result_variable=Variable.PRESSURE_2,
        requires=(Variable.PRESSURE_1, Variable.VOLUME_1, Variable.VOLUME_2),
        calc=lambda d: _safe_div(d[Variable.PRESSURE_1] * d[Variable.VOLUME_1], d[Variable.VOLUME_2]),
        pretty="p2 = p1·V1 / V2",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="thermo_charles",
        section="thermodynamics",
        name="Закон Шарля (изохорный процесс)",
        result_variable=Variable.PRESSURE_2,
        requires=(Variable.PRESSURE_1, Variable.TEMP_1, Variable.TEMP_2),
        calc=lambda d: _safe_div(d[Variable.PRESSURE_1] * d[Variable.TEMP_2], d[Variable.TEMP_1]),
        pretty="p2 = p1·T2 / T1",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOCHORIC,
    ),
    Formula(
        id="thermo_gay_lussac",
        section="thermodynamics",
        name="Закон Гей-Люссака (изобарный процесс)",
        result_variable=Variable.VOLUME_2,
        requires=(Variable.VOLUME_1, Variable.TEMP_1, Variable.TEMP_2),
        calc=lambda d: _safe_div(d[Variable.VOLUME_1] * d[Variable.TEMP_2], d[Variable.TEMP_1]),
        pretty="V2 = V1·T2 / T1",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    # Мосты постоянных параметров в изопроцессах (например, p = p1 при p = const)
    Formula(
        id="bridge_isobaric_p",
        section="thermodynamics",
        name="Постоянное давление в изобарном процессе p = p1",
        result_variable=Variable.PRESSURE,
        requires=(Variable.PRESSURE_1,),
        calc=lambda d: d[Variable.PRESSURE_1],
        pretty="p = p1",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="bridge_isothermal_t",
        section="thermodynamics",
        name="Постоянная температура в изотермическом процессе T = T1",
        result_variable=Variable.TEMP,
        requires=(Variable.TEMP_1,),
        calc=lambda d: d[Variable.TEMP_1],
        pretty="T = T1",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="bridge_isochoric_v",
        section="thermodynamics",
        name="Постоянный объём в изохорном процессе V = V1",
        result_variable=Variable.VOLUME,
        requires=(Variable.VOLUME_1,),
        calc=lambda d: d[Variable.VOLUME_1],
        pretty="V = V1",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOCHORIC,
    ),

    # --- Внутренняя энергия, теплоёмкости и показатель адиабаты ---
    Formula(
        id="thermo_u_int_nurt",
        section="thermodynamics",
        name="Внутренняя энергия идеального газа U = (i/2)·ν·R·T",
        result_variable=Variable.INTERNAL_ENERGY,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT, Variable.TEMP),
        calc=lambda d: 0.5
        * d[Variable.DEGREES_OF_FREEDOM]
        * d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT]
        * d[Variable.TEMP],
        pretty="U = (i/2)·ν·R·T",
    ),
    Formula(
        id="thermo_u_int_pv",
        section="thermodynamics",
        name="Внутренняя энергия идеального газа U = (i/2)·p·V",
        result_variable=Variable.INTERNAL_ENERGY,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.PRESSURE, Variable.VOLUME),
        calc=lambda d: 0.5 * d[Variable.DEGREES_OF_FREEDOM] * d[Variable.PRESSURE] * d[Variable.VOLUME],
        pretty="U = (i/2)·p·V",
    ),
    Formula(
        id="thermo_delta_u_nurt",
        section="thermodynamics",
        name="Изменение внутренней энергии идеального газа ΔU = (i/2)·ν·R·ΔT",
        result_variable=Variable.DELTA_U,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT, Variable.DELTA_TEMP),
        calc=lambda d: 0.5
        * d[Variable.DEGREES_OF_FREEDOM]
        * d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT]
        * d[Variable.DELTA_TEMP],
        pretty="ΔU = (i/2)·ν·R·ΔT",
    ),
    Formula(
        id="thermo_delta_u_cv",
        section="thermodynamics",
        name="Изменение внутренней энергии через изохорную теплоёмкость ΔU = C_V·ΔT",
        result_variable=Variable.DELTA_U,
        requires=(Variable.C_V, Variable.DELTA_TEMP),
        calc=lambda d: d[Variable.C_V] * d[Variable.DELTA_TEMP],
        pretty="ΔU = C_V·ΔT",
    ),
    Formula(
        id="thermo_cv_molar",
        section="thermodynamics",
        name="Молярная изохорная теплоёмкость идеального газа",
        result_variable=Variable.C_V_MOLAR,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.GAS_CONSTANT),
        calc=lambda d: 0.5 * d[Variable.DEGREES_OF_FREEDOM] * d[Variable.GAS_CONSTANT],
        pretty="C_Vμ = (i/2)·R",
    ),
    Formula(
        id="thermo_cp_molar",
        section="thermodynamics",
        name="Молярная изобарная теплоёмкость идеального газа",
        result_variable=Variable.C_P_MOLAR,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.GAS_CONSTANT),
        calc=lambda d: 0.5 * (d[Variable.DEGREES_OF_FREEDOM] + 2.0) * d[Variable.GAS_CONSTANT],
        pretty="C_pμ = ((i+2)/2)·R",
    ),
    Formula(
        id="thermo_cv",
        section="thermodynamics",
        name="Изохорная теплоёмкость газа C_V = (i/2)·ν·R",
        result_variable=Variable.C_V,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT),
        calc=lambda d: 0.5
        * d[Variable.DEGREES_OF_FREEDOM]
        * d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT],
        pretty="C_V = (i/2)·ν·R",
    ),
    Formula(
        id="thermo_cp",
        section="thermodynamics",
        name="Изобарная теплоёмкость газа C_p = ((i+2)/2)·ν·R",
        result_variable=Variable.C_P,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT),
        calc=lambda d: 0.5
        * (d[Variable.DEGREES_OF_FREEDOM] + 2.0)
        * d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT],
        pretty="C_p = ((i+2)/2)·ν·R",
    ),
    Formula(
        id="thermo_gamma_i",
        section="thermodynamics",
        name="Показатель адиабаты через число степеней свободы",
        result_variable=Variable.ADIABATIC_INDEX,
        requires=(Variable.DEGREES_OF_FREEDOM,),
        calc=lambda d: _safe_div(d[Variable.DEGREES_OF_FREEDOM] + 2.0, d[Variable.DEGREES_OF_FREEDOM]),
        pretty="γ = (i + 2) / i",
    ),
    Formula(
        id="thermo_gamma_cp_cv",
        section="thermodynamics",
        name="Показатель адиабаты γ = C_p / C_V",
        result_variable=Variable.ADIABATIC_INDEX,
        requires=(Variable.C_P, Variable.C_V),
        calc=lambda d: _safe_div(d[Variable.C_P], d[Variable.C_V]),
        pretty="γ = C_p / C_V",
    ),

    # --- Первое начало термодинамики и процессы ---
    Formula(
        id="thermo_first_law",
        condition=lambda ctx: (ctx.process is not None or Variable.DELTA_U in ctx.user_vars
              or ctx.target_var == Variable.DELTA_U or bool(ctx.user_vars & {
                  Variable.DEGREES_OF_FREEDOM, Variable.C_V, Variable.C_P})),
        section="thermodynamics",
        name="Первое начало термодинамики Q = ΔU + A",
        result_variable=Variable.HEAT,
        requires=(Variable.DELTA_U, Variable.WORK),
        calc=lambda d: d[Variable.DELTA_U] + d[Variable.WORK],
        pretty="Q = ΔU + A",
    ),
    # Изобарный процесс (p = const)
    Formula(
        id="thermo_work_isobaric_pv",
        section="thermodynamics",
        name="Работа газа при изобарном процессе A = p·ΔV",
        result_variable=Variable.WORK,
        requires=(Variable.PRESSURE, Variable.DELTA_V),
        calc=lambda d: d[Variable.PRESSURE] * d[Variable.DELTA_V],
        pretty="A = p·ΔV",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="thermo_work_isobaric_nurt",
        section="thermodynamics",
        name="Работа газа при изобарном процессе A = ν·R·ΔT",
        result_variable=Variable.WORK,
        requires=(Variable.AMOUNT_SUBSTANCE, Variable.GAS_CONSTANT, Variable.DELTA_TEMP),
        calc=lambda d: d[Variable.AMOUNT_SUBSTANCE] * d[Variable.GAS_CONSTANT] * d[Variable.DELTA_TEMP],
        pretty="A = ν·R·ΔT",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="thermo_du_isobaric_a",
        section="thermodynamics",
        name="Изменение внутренней энергии через работу в изобарном процессе",
        result_variable=Variable.DELTA_U,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.WORK),
        calc=lambda d: 0.5 * d[Variable.DEGREES_OF_FREEDOM] * d[Variable.WORK],
        pretty="ΔU = (i/2)·A",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="thermo_q_isobaric_a",
        section="thermodynamics",
        name="Количество теплоты через работу в изобарном процессе",
        result_variable=Variable.HEAT,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.WORK),
        calc=lambda d: 0.5 * (d[Variable.DEGREES_OF_FREEDOM] + 2.0) * d[Variable.WORK],
        pretty="Q = ((i+2)/2)·A",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="thermo_q_isobaric_du",
        section="thermodynamics",
        name="Количество теплоты через ΔU в изобарном процессе",
        result_variable=Variable.HEAT,
        requires=(Variable.DEGREES_OF_FREEDOM, Variable.DELTA_U),
        calc=lambda d: _safe_div(d[Variable.DEGREES_OF_FREEDOM] + 2.0, d[Variable.DEGREES_OF_FREEDOM])
        * d[Variable.DELTA_U],
        pretty="Q = ((i+2)/i)·ΔU",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    Formula(
        id="thermo_q_isobaric_cp",
        section="thermodynamics",
        name="Количество теплоты при изобарном процессе Q = C_p·ΔT",
        result_variable=Variable.HEAT,
        requires=(Variable.C_P, Variable.DELTA_TEMP),
        calc=lambda d: d[Variable.C_P] * d[Variable.DELTA_TEMP],
        pretty="Q = C_p·ΔT",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOBARIC,
    ),
    # Изохорный процесс (V = const)
    Formula(
        id="thermo_work_isochoric",
        section="thermodynamics",
        name="Работа газа в изохорном процессе (V = const)",
        result_variable=Variable.WORK,
        requires=(),
        calc=lambda d: 0.0,
        pretty="A = 0 (изохорный процесс)",
        forward_only=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOCHORIC,
    ),
    Formula(
        id="thermo_q_isochoric_du",
        section="thermodynamics",
        name="Изохорный процесс: Q = ΔU",
        result_variable=Variable.HEAT,
        requires=(Variable.DELTA_U,),
        calc=lambda d: d[Variable.DELTA_U],
        pretty="Q = ΔU",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOCHORIC,
    ),
    Formula(
        id="thermo_du_isochoric_q",
        section="thermodynamics",
        name="Изохорный процесс: ΔU = Q",
        result_variable=Variable.DELTA_U,
        requires=(Variable.HEAT,),
        calc=lambda d: d[Variable.HEAT],
        pretty="ΔU = Q",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOCHORIC,
    ),
    # Изотермический процесс (T = const)
    Formula(
        id="thermo_du_isothermal",
        section="thermodynamics",
        name="Изменение внутренней энергии в изотермическом процессе (T = const)",
        result_variable=Variable.DELTA_U,
        requires=(),
        calc=lambda d: 0.0,
        pretty="ΔU = 0 (изотермический процесс)",
        forward_only=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="thermo_work_isothermal_v",
        section="thermodynamics",
        name="Работа идеального газа в изотермическом процессе A = ν·R·T·ln(V2 / V1)",
        result_variable=Variable.WORK,
        requires=(
            Variable.AMOUNT_SUBSTANCE,
            Variable.GAS_CONSTANT,
            Variable.TEMP,
            Variable.VOLUME_1,
            Variable.VOLUME_2,
        ),
        calc=lambda d: d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT]
        * d[Variable.TEMP]
        * _safe_ln(_safe_div(d[Variable.VOLUME_2], d[Variable.VOLUME_1])),
        pretty="A = ν·R·T·ln(V2 / V1)",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="thermo_work_isothermal_p",
        section="thermodynamics",
        name="Работа идеального газа в изотермическом процессе A = ν·R·T·ln(p1 / p2)",
        result_variable=Variable.WORK,
        requires=(
            Variable.AMOUNT_SUBSTANCE,
            Variable.GAS_CONSTANT,
            Variable.TEMP,
            Variable.PRESSURE_1,
            Variable.PRESSURE_2,
        ),
        calc=lambda d: d[Variable.AMOUNT_SUBSTANCE]
        * d[Variable.GAS_CONSTANT]
        * d[Variable.TEMP]
        * _safe_ln(_safe_div(d[Variable.PRESSURE_1], d[Variable.PRESSURE_2])),
        pretty="A = ν·R·T·ln(p1 / p2)",
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="thermo_q_isothermal_a",
        section="thermodynamics",
        name="Изотермический процесс: Q = A",
        result_variable=Variable.HEAT,
        requires=(Variable.WORK,),
        calc=lambda d: d[Variable.WORK],
        pretty="Q = A",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    Formula(
        id="thermo_a_isothermal_q",
        section="thermodynamics",
        name="Изотермический процесс: A = Q",
        result_variable=Variable.WORK,
        requires=(Variable.HEAT,),
        calc=lambda d: d[Variable.HEAT],
        pretty="A = Q",
        is_bridge=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ISOTHERMAL,
    ),
    # Адиабатный процесс (Q = 0)
    Formula(
        id="thermo_q_adiabatic",
        section="thermodynamics",
        name="Теплообмен в адиабатном процессе (Q = 0)",
        result_variable=Variable.HEAT,
        requires=(),
        calc=lambda d: 0.0,
        pretty="Q = 0 (адиабатный процесс)",
        forward_only=True,
        condition=lambda ctx: ctx.process == ThermoProcess.ADIABATIC,
    ),
    Formula(
        id="thermo_a_adiabatic_du",
        section="thermodynamics",
        name="Работа газа в адиабатном процессе A = -ΔU",
        result_variable=Variable.WORK,
        requires=(Variable.DELTA_U,),
        calc=lambda d: -d[Variable.DELTA_U],
        pretty="A = -ΔU",
        condition=lambda ctx: ctx.process == ThermoProcess.ADIABATIC,
    ),
    Formula(
        id="thermo_du_adiabatic_a",
        section="thermodynamics",
        name="Изменение внутренней энергии в адиабатном процессе ΔU = -A",
        result_variable=Variable.DELTA_U,
        requires=(Variable.WORK,),
        calc=lambda d: -d[Variable.WORK],
        pretty="ΔU = -A",
        condition=lambda ctx: ctx.process == ThermoProcess.ADIABATIC,
    ),

    # --- Калориметрия, фазовые переходы и тепловые машины ---
    Formula(
        id="thermo_heat_cm_dt",
        section="thermodynamics",
        name="Количество теплоты при нагревании / охлаждении",
        result_variable=Variable.HEAT,
        requires=(Variable.SPECIFIC_HEAT, Variable.MASS, Variable.DELTA_TEMP),
        calc=lambda d: d[Variable.SPECIFIC_HEAT] * d[Variable.MASS] * d[Variable.DELTA_TEMP],
        pretty="Q = c·m·ΔT",
    ),
    Formula(
        id="thermo_melt",
        section="thermodynamics",
        name="Теплота плавления / кристаллизации",
        result_variable=Variable.HEAT,
        requires=(Variable.LATENT_MELT, Variable.MASS),
        calc=lambda d: d[Variable.LATENT_MELT] * d[Variable.MASS],
        pretty="Q = λ·m",
    ),
    Formula(
        id="thermo_vap",
        section="thermodynamics",
        name="Теплота парообразования / конденсации",
        result_variable=Variable.HEAT,
        requires=(Variable.LATENT_VAP, Variable.MASS),
        calc=lambda d: d[Variable.LATENT_VAP] * d[Variable.MASS],
        pretty="Q = L_vap·m",
    ),
    Formula(
        id="thermo_rod_dt",
        section="thermodynamics",
        name="Нагрев стержня ΔT = Q / (c·m_rod)",
        result_variable=Variable.DELTA_TEMP,
        requires=(Variable.HEAT, Variable.SPECIFIC_HEAT, Variable.MASS_ROD),
        calc=lambda d: _safe_div(
            d[Variable.HEAT], d[Variable.SPECIFIC_HEAT] * d[Variable.MASS_ROD]
        ),
        pretty="ΔT = Q / (c·m_rod)",
    ),

    Formula(
        id="bridge_q_joule",
        section="thermodynamics",
        name="Мост: Переход джоулева тепла в теплоту Q = Q_joule",
        result_variable=Variable.HEAT,
        requires=(Variable.Q_JOULE,),
        calc=lambda d: d[Variable.Q_JOULE],
        pretty="Q = Q_joule",
        condition=lambda ctx: (Variable.EFFICIENCY not in ctx.user_vars and ctx.process is None
                               and ctx.target_var != Variable.EFFICIENCY),
        is_bridge=True,
    ),
    Formula(
        id="thermo_heater_eta",
        condition=lambda ctx: (ctx.process is None and bool(ctx.user_vars & {
            Variable.HEAT, Variable.SPECIFIC_HEAT, Variable.EFFICIENCY, Variable.LATENT_MELT,
            Variable.LATENT_VAP, Variable.Q_JOULE})),
        section="thermodynamics",
        name="Полезное тепло с учётом КПД нагревателя",
        result_variable=Variable.HEAT,
        requires=(Variable.Q_JOULE, Variable.EFFICIENCY),
        calc=lambda d: d[Variable.Q_JOULE] * d[Variable.EFFICIENCY],
        pretty="Q = η·Q_joule",
    ),

    Formula(
        id="thermo_engine_eta",
        section="thermodynamics",
        name="КПД тепловой машины",
        result_variable=Variable.EFFICIENCY,
        requires=(Variable.HEAT_HOT, Variable.HEAT_COLD),
        calc=lambda d: _safe_div(
            d[Variable.HEAT_HOT] - d[Variable.HEAT_COLD], d[Variable.HEAT_HOT]
        ),
        pretty="η = (Q1 - Q2) / Q1",
    ),

    # =========================================================================
    # 7. ЭЛЕКТРОДИНАМИКА И МАГНЕТИЗМ
    # =========================================================================
    Formula(
        id="el_ohm_law",
        section="electrodynamics",
        name="Закон Ома для участка цепи",
        result_variable=Variable.VOLTAGE,
        requires=(Variable.CURRENT, Variable.RESISTANCE),
        calc=lambda d: d[Variable.CURRENT] * d[Variable.RESISTANCE],
        pretty="U = I·R",
    ),
    Formula(
        id="el_power_ui",
        section="electrodynamics",
        name="Электрическая мощность P = U·I",
        result_variable=Variable.POWER_EL,
        requires=(Variable.VOLTAGE, Variable.CURRENT),
        calc=lambda d: d[Variable.VOLTAGE] * d[Variable.CURRENT],
        pretty="P_el = U·I",
    ),
    Formula(
        id="el_joule_lenz",
        section="electrodynamics",
        name="Закон Джоуля–Ленца Q = I²·R·t",
        result_variable=Variable.Q_JOULE,
        requires=(Variable.CURRENT, Variable.RESISTANCE, Variable.TIME),
        calc=lambda d: (d[Variable.CURRENT] ** 2) * d[Variable.RESISTANCE] * d[Variable.TIME],
        pretty="Q_joule = I²·R·t",
    ),
    Formula(
        id="el_emf_rod",
        section="electrodynamics",
        name="ЭДС индукции в движущемся проводнике E_ind = B·v·l",
        result_variable=Variable.EMF_IND,
        requires=(Variable.MAGNETIC_B, Variable.VELOCITY, Variable.WIRE_LENGTH),
        calc=lambda d: d[Variable.MAGNETIC_B] * d[Variable.VELOCITY] * d[Variable.WIRE_LENGTH],
        pretty="E_ind = B·v·l",
    ),
    Formula(
        id="el_mag_flux",
        section="electrodynamics",
        name="Магнитный поток (перпендикулярное поле) Φ = B·S",
        result_variable=Variable.MAGNETIC_FLUX,
        requires=(Variable.MAGNETIC_B, Variable.AREA),
        calc=lambda d: d[Variable.MAGNETIC_B] * d[Variable.AREA],
        pretty="Φ = B·S",
    ),
    Formula(
        id="el_emf_frame",
        section="electrodynamics",
        name="Амплитуда ЭДС вращающейся рамки E_ind = Φ·ω",
        result_variable=Variable.EMF_IND,
        requires=(Variable.MAGNETIC_FLUX, Variable.OMEGA),
        calc=lambda d: d[Variable.MAGNETIC_FLUX] * d[Variable.OMEGA],
        pretty="E_ind = Φ·ω",
    ),

    Formula(
        id="el_cyclotron_v",
        condition=lambda ctx: Variable.MAGNETIC_B in ctx.user_vars or ctx.target_var == Variable.MAGNETIC_B,
        section="electrodynamics",
        name="Скорость частицы в магнитном поле v = |q|·B·R / m",
        result_variable=Variable.VELOCITY,
        requires=(Variable.CHARGE, Variable.MAGNETIC_B, Variable.RADIUS, Variable.MASS),
        calc=lambda d: _safe_div(
            abs(d[Variable.CHARGE]) * d[Variable.MAGNETIC_B] * d[Variable.RADIUS],
            d[Variable.MASS],
        ),
        pretty="v = |q|·B·R / m",
    ),
    Formula(
        id="el_thomson_period",
        section="electrodynamics",
        name="Формула Томсона T = 2π·√(L·C)",
        result_variable=Variable.THOMSON_PERIOD,
        requires=(Variable.INDUCTANCE, Variable.CAPACITANCE),
        calc=lambda d: 2.0 * math.pi * _safe_sqrt(d[Variable.INDUCTANCE] * d[Variable.CAPACITANCE]),
        pretty="T = 2π·√(L·C)",
    ),

    # =========================================================================
    # 8. КВАНТОВАЯ И ЯДЕРНАЯ ФИЗИКА
    # =========================================================================
    Formula(
        id="q_wave_c_lambda_nu",
        section="quantum",
        name="Связь длины волны и частоты света λ = c / ν",
        result_variable=Variable.WAVELENGTH,
        requires=(Variable.SPEED_OF_LIGHT, Variable.FREQ_LIGHT),
        calc=lambda d: _safe_div(d[Variable.SPEED_OF_LIGHT], d[Variable.FREQ_LIGHT]),
        pretty="λ = c / ν",
    ),
    Formula(
        id="q_photon_h_nu",
        section="quantum",
        name="Энергия фотона E_ph = h·ν",
        result_variable=Variable.PHOTON_ENERGY,
        requires=(Variable.PLANCK, Variable.FREQ_LIGHT),
        calc=lambda d: d[Variable.PLANCK] * d[Variable.FREQ_LIGHT],
        pretty="E_ph = h·ν",
    ),
    Formula(
        id="q_photon_hc_lambda",
        section="quantum",
        name="Энергия фотона через длину волны E_ph = h·c / λ",
        result_variable=Variable.PHOTON_ENERGY,
        requires=(Variable.PLANCK, Variable.SPEED_OF_LIGHT, Variable.WAVELENGTH),
        calc=lambda d: _safe_div(
            d[Variable.PLANCK] * d[Variable.SPEED_OF_LIGHT], d[Variable.WAVELENGTH]
        ),
        pretty="E_ph = h·c / λ",
    ),
    Formula(
        id="q_photoeffect",
        section="quantum",
        name="Уравнение Эйнштейна для фотоэффекта E_k = E_ph - A_вых",
        result_variable=Variable.KINETIC_ENERGY,
        requires=(Variable.PHOTON_ENERGY, Variable.WORK_FUNCTION),
        calc=_calc_photoeffect_ek,
        pretty="E_k = E_ph - A_вых",
    ),
    Formula(
        id="q_stopping_voltage",
        condition=lambda ctx: bool(ctx.user_vars & {Variable.KINETIC_ENERGY, Variable.WORK_FUNCTION,
                                                     Variable.STOPPING_VOLTAGE}),
        section="quantum",
        name="Запирающее напряжение U_stop = E_k / e",
        result_variable=Variable.STOPPING_VOLTAGE,
        requires=(Variable.KINETIC_ENERGY, Variable.ELEM_CHARGE),
        calc=lambda d: _safe_div(d[Variable.KINETIC_ENERGY], d[Variable.ELEM_CHARGE]),
        pretty="U_stop = E_k / e",
    ),

    Formula(
        id="q_photons_count",
        condition=lambda ctx: (ctx.process is None and bool(ctx.user_vars &
            {Variable.PHOTON_ENERGY, Variable.FREQ_LIGHT, Variable.WAVELENGTH, Variable.MOMENTUM_PHOTONS})),
        section="quantum",
        name="Число излучённых фотонов N = Q / E_ph",
        result_variable=Variable.PARTICLES_COUNT,
        requires=(Variable.HEAT, Variable.PHOTON_ENERGY),
        calc=lambda d: _safe_div(d[Variable.HEAT], d[Variable.PHOTON_ENERGY]),
        pretty="N = Q / E_ph",
    ),
    Formula(
        id="q_photons_momentum",
        section="quantum",
        name="Суммарный импульс фотонов p_photons = N·E_ph / c",
        result_variable=Variable.MOMENTUM_PHOTONS,
        requires=(Variable.PARTICLES_COUNT, Variable.PHOTON_ENERGY, Variable.SPEED_OF_LIGHT),
        calc=lambda d: _safe_div(
            d[Variable.PARTICLES_COUNT] * d[Variable.PHOTON_ENERGY], d[Variable.SPEED_OF_LIGHT]
        ),
        pretty="p_photons = N·E_ph / c",
    ),
    Formula(
        id="q_decay_activity",
        condition=_non_photon_count,
        section="quantum",
        name="Активность радиоактивного распада A = λ·N",
        result_variable=Variable.ACTIVITY,
        requires=(Variable.DECAY_CONSTANT, Variable.PARTICLES_COUNT),
        calc=lambda d: d[Variable.DECAY_CONSTANT] * d[Variable.PARTICLES_COUNT],
        pretty="A_act = λ·N",
    ),
]


# The fixed coordinate is identical in both states of an isoprocess.
for _process, _base, _start, _end, _delta in (
    (ThermoProcess.ISOCHORIC, Variable.VOLUME, Variable.VOLUME_1, Variable.VOLUME_2, Variable.DELTA_V),
    (ThermoProcess.ISOTHERMAL, Variable.TEMP, Variable.TEMP_1, Variable.TEMP_2, Variable.DELTA_TEMP),
    (ThermoProcess.ISOBARIC, Variable.PRESSURE, Variable.PRESSURE_1, Variable.PRESSURE_2, None),
):
    for _left, _right in ((_start, _end), (_base, _end)):
        FORMULAS_LIST.append(Formula(
            f"fixed_{_left.value}_{_right.value}", "thermodynamics", "Постоянный параметр",
            _right, (_left,), lambda d, key=_left: d[key],
            f"{_right.value} = {_left.value} (const)",
            condition=lambda ctx, process=_process: ctx.process == process,
        ))
    if _delta:
        FORMULAS_LIST.append(Formula(
            f"fixed_{_delta.value}", "thermodynamics", "Постоянный параметр",
            _delta, (), lambda d: 0., f"{_delta.value} = 0 (const)", forward_only=True,
            condition=lambda ctx, process=_process: ctx.process == process,
        ))
