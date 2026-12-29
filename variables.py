# variables.py
from __future__ import annotations

from enum import Enum
from typing import Iterable


class ThermoProcess(Enum):
    ISOCHORIC = "isochoric"    # V = const
    ISOBARIC = "isobaric"      # p = const
    ISOTHERMAL = "isothermal"  # T = const
    ADIABATIC = "adiabatic"    # Q = 0


STRING_TO_PROCESS: dict[str, ThermoProcess] = {
    "isochoric": ThermoProcess.ISOCHORIC,
    "изохорный": ThermoProcess.ISOCHORIC,
    "изохора": ThermoProcess.ISOCHORIC,
    "v=const": ThermoProcess.ISOCHORIC,
    "isobaric": ThermoProcess.ISOBARIC,
    "изобарный": ThermoProcess.ISOBARIC,
    "изобара": ThermoProcess.ISOBARIC,
    "p=const": ThermoProcess.ISOBARIC,
    "isothermal": ThermoProcess.ISOTHERMAL,
    "изотермический": ThermoProcess.ISOTHERMAL,
    "изотерма": ThermoProcess.ISOTHERMAL,
    "t=const": ThermoProcess.ISOTHERMAL,
    "adiabatic": ThermoProcess.ADIABATIC,
    "адиабатный": ThermoProcess.ADIABATIC,
    "адиабатический": ThermoProcess.ADIABATIC,
    "адиабата": ThermoProcess.ADIABATIC,
    "q=0": ThermoProcess.ADIABATIC,
}


class Variable(Enum):
    # --- Кинематика и Механика ---
    MASS = "m"
    MASS_1 = "m1"
    MASS_2 = "m2"
    MASS_ROD = "m_rod"
    VELOCITY = "v"
    VELOCITY_0 = "v0"
    VELOCITY_1 = "v1"
    VELOCITY_2 = "v2"
    VELOCITY_MAX = "v_max"
    U_SPEED = "u_speed"
    ACCELERATION = "a"
    TIME = "t"
    TIME_START = "t_start"
    TIME_END = "t_end"
    DISPLACEMENT = "S"
    HEIGHT = "h"
    RADIUS = "R_radius"
    ANGLE = "alpha"
    OMEGA = "omega"
    FREQUENCY_ROT = "freq_rot"
    PERIOD = "T_period"

    # --- Динамика и Векторные силы ---
    FORCE = "F"
    FORCE_PULL = "F_pull"
    FORCE_FRICTION = "F_tr"
    NORMAL_FORCE = "N_norm"
    TENSION = "T_tension"
    WEIGHT = "P_weight"
    FRICTION_COEFF = "mu"
    SPRING_K = "k"
    SPRING_X = "x_spring"
    MOMENTUM = "p"
    MOMENTUM_PHOTONS = "p_photons"
    PRESSURE = "P_press"
    DENSITY = "rho"
    VOLUME = "V"
    AREA = "S_area"
    ARCHIMEDES_FORCE = "F_arch"

    # --- Энергия, Работа, Мощность ---
    KINETIC_ENERGY = "E_k"
    POTENTIAL_ENERGY = "E_p"
    MECHANICAL_ENERGY = "E_mech"
    WORK = "A"
    POWER_MECH = "N_power"
    EFFICIENCY = "eta"

    # --- Функции матанализа ---
    FORCE_X = "F(x)"
    CURRENT_FUNC = "i(t)"
    COORD_START = "x1"
    COORD_END = "x2"
    X_FUNC = "x_func"
    V_FUNC = "v_func"
    A_FUNC = "a_func"
    F_FUNC = "F_func"

    # --- Термодинамика и МКТ ---
    HEAT = "Q"
    HEAT_HOT = "Q1_hot"
    HEAT_COLD = "Q2_cold"
    SPECIFIC_HEAT = "c"
    TEMP = "T"
    DELTA_TEMP = "delta_T"
    LATENT_MELT = "lambda_melt"
    LATENT_VAP = "L_vap"
    MOLAR_MASS = "M_mol"
    AMOUNT_SUBSTANCE = "nu_mol"
    CONCENTRATION = "n_conc"
    MOLECULE_MASS = "m0"
    V_RMS = "v_rms"
    E_K_AVG = "E_k_avg"
    INTERNAL_ENERGY = "U_int"
    DELTA_U = "delta_U"
    DEGREES_OF_FREEDOM = "i_deg"
    ADIABATIC_INDEX = "gamma_ad"
    C_V = "C_V"
    C_P = "C_p"
    C_V_MOLAR = "C_V_mol"
    C_P_MOLAR = "C_p_mol"
    PRESSURE_1 = "p1"
    PRESSURE_2 = "p2"
    VOLUME_1 = "V1"
    VOLUME_2 = "V2"
    TEMP_1 = "T1"
    TEMP_2 = "T2"
    DELTA_V = "delta_V"

    # --- Электродинамика и Магнетизм ---
    CHARGE = "q"
    CURRENT = "I"
    VOLTAGE = "U"
    RESISTANCE = "R"
    POWER_EL = "P_el"
    Q_JOULE = "Q_joule"
    MAGNETIC_B = "B"
    WIRE_LENGTH = "l"
    MAGNETIC_FLUX = "Phi"
    EMF_IND = "E_ind"
    EMF_SOURCE = "E_emf"
    CAPACITANCE = "C"
    INDUCTANCE = "L_ind"
    THOMSON_PERIOD = "T_thomson"

    # --- Квантовая и Ядерная физика ---
    FREQ_LIGHT = "nu_freq"
    WAVELENGTH = "lambda_wave"
    WORK_FUNCTION = "A_vyh"
    STOPPING_VOLTAGE = "U_stop"
    PHOTON_ENERGY = "E_ph"
    PARTICLES_COUNT = "N_particles"
    DECAY_CONSTANT = "lambda_decay"
    ACTIVITY = "A_act"

    # --- Константы ---
    G_ACCEL = "g"
    SPEED_OF_LIGHT = "c_light"
    PLANCK = "h_planck"
    ELEM_CHARGE = "e_charge"
    GAS_CONSTANT = "R_gas"
    BOLTZMANN = "k_boltzmann"
    AVOGADRO = "N_A"


# Канонические отображаемые имена
VARIABLE_DISPLAY_NAMES = {var: var.value for var in Variable}
VARIABLE_DISPLAY_NAMES.update({
    Variable.X_FUNC: "x(t)",
    Variable.V_FUNC: "v(t)",
    Variable.A_FUNC: "a(t)",
    Variable.F_FUNC: "F(t)",
    Variable.AREA: "S",
    Variable.PRESSURE: "p",
    Variable.CONCENTRATION: "n",
    Variable.INTERNAL_ENERGY: "U",
    Variable.DELTA_U: "ΔU",
    Variable.DELTA_TEMP: "ΔT",
    Variable.DELTA_V: "ΔV",
    Variable.DEGREES_OF_FREEDOM: "i",
    Variable.ADIABATIC_INDEX: "γ",
    Variable.AMOUNT_SUBSTANCE: "ν",
    Variable.MOLAR_MASS: "M",
})

# Единицы измерения СИ для вывода ответа
VARIABLE_UNITS = {
    Variable.FORCE_X: "Н",
    Variable.CURRENT_FUNC: "А",
    Variable.COORD_START: "м",
    Variable.COORD_END: "м",
    Variable.X_FUNC: "м",
    Variable.V_FUNC: "м/с",
    Variable.A_FUNC: "м/с²",
    Variable.F_FUNC: "Н",
    Variable.G_ACCEL: "м/с²",
    Variable.SPEED_OF_LIGHT: "м/с",
    Variable.PLANCK: "Дж·с",
    Variable.ELEM_CHARGE: "Кл",
    Variable.GAS_CONSTANT: "Дж/(моль·К)",
    Variable.BOLTZMANN: "Дж/К",
    Variable.AVOGADRO: "моль⁻¹",
    Variable.MASS: "кг",
    Variable.MASS_1: "кг",
    Variable.MASS_2: "кг",
    Variable.MASS_ROD: "кг",
    Variable.VELOCITY: "м/с",
    Variable.VELOCITY_0: "м/с",
    Variable.VELOCITY_1: "м/с",
    Variable.VELOCITY_2: "м/с",
    Variable.VELOCITY_MAX: "м/с",
    Variable.U_SPEED: "м/с",
    Variable.ACCELERATION: "м/с²",
    Variable.TIME: "с",
    Variable.TIME_START: "с",
    Variable.TIME_END: "с",
    Variable.DISPLACEMENT: "м",
    Variable.HEIGHT: "м",
    Variable.RADIUS: "м",
    Variable.ANGLE: "°",
    Variable.OMEGA: "рад/с",
    Variable.FREQUENCY_ROT: "Гц",
    Variable.PERIOD: "с",
    Variable.FORCE: "Н",
    Variable.FORCE_PULL: "Н",
    Variable.FORCE_FRICTION: "Н",
    Variable.NORMAL_FORCE: "Н",
    Variable.TENSION: "Н",
    Variable.WEIGHT: "Н",
    Variable.FRICTION_COEFF: "",
    Variable.SPRING_K: "Н/м",
    Variable.SPRING_X: "м",
    Variable.MOMENTUM: "кг·м/с",
    Variable.MOMENTUM_PHOTONS: "кг·м/с",
    Variable.PRESSURE: "Па",
    Variable.DENSITY: "кг/м³",
    Variable.VOLUME: "м³",
    Variable.AREA: "м²",
    Variable.ARCHIMEDES_FORCE: "Н",
    Variable.KINETIC_ENERGY: "Дж",
    Variable.POTENTIAL_ENERGY: "Дж",
    Variable.MECHANICAL_ENERGY: "Дж",
    Variable.WORK: "Дж",
    Variable.POWER_MECH: "Вт",
    Variable.EFFICIENCY: "",
    Variable.HEAT: "Дж",
    Variable.HEAT_HOT: "Дж",
    Variable.HEAT_COLD: "Дж",
    Variable.SPECIFIC_HEAT: "Дж/(кг·К)",
    Variable.TEMP: "К",
    Variable.DELTA_TEMP: "К",
    Variable.LATENT_MELT: "Дж/кг",
    Variable.LATENT_VAP: "Дж/кг",
    Variable.MOLAR_MASS: "кг/моль",
    Variable.AMOUNT_SUBSTANCE: "моль",
    Variable.CONCENTRATION: "м⁻³",
    Variable.MOLECULE_MASS: "кг",
    Variable.V_RMS: "м/с",
    Variable.E_K_AVG: "Дж",
    Variable.INTERNAL_ENERGY: "Дж",
    Variable.DELTA_U: "Дж",
    Variable.DEGREES_OF_FREEDOM: "",
    Variable.ADIABATIC_INDEX: "",
    Variable.C_V: "Дж/К",
    Variable.C_P: "Дж/К",
    Variable.C_V_MOLAR: "Дж/(моль·К)",
    Variable.C_P_MOLAR: "Дж/(моль·К)",
    Variable.PRESSURE_1: "Па",
    Variable.PRESSURE_2: "Па",
    Variable.VOLUME_1: "м³",
    Variable.VOLUME_2: "м³",
    Variable.TEMP_1: "К",
    Variable.TEMP_2: "К",
    Variable.DELTA_V: "м³",
    Variable.CHARGE: "Кл",
    Variable.CURRENT: "А",
    Variable.VOLTAGE: "В",
    Variable.RESISTANCE: "Ом",
    Variable.POWER_EL: "Вт",
    Variable.Q_JOULE: "Дж",
    Variable.MAGNETIC_B: "Тл",
    Variable.WIRE_LENGTH: "м",
    Variable.MAGNETIC_FLUX: "Вб",
    Variable.EMF_IND: "В",
    Variable.EMF_SOURCE: "В",
    Variable.CAPACITANCE: "Ф",
    Variable.INDUCTANCE: "Гн",
    Variable.THOMSON_PERIOD: "с",
    Variable.FREQ_LIGHT: "Гц",
    Variable.WAVELENGTH: "м",
    Variable.WORK_FUNCTION: "Дж",
    Variable.STOPPING_VOLTAGE: "В",
    Variable.PHOTON_ENERGY: "Дж",
    Variable.PARTICLES_COUNT: "",
    Variable.DECAY_CONSTANT: "с⁻¹",
    Variable.ACTIVITY: "Бк",
}

# Словарь синонимов и алиасов для ввода пользователя
STRING_TO_VARIABLE: dict[str, Variable] = {}
for _v in Variable:
    STRING_TO_VARIABLE[_v.value] = _v
    STRING_TO_VARIABLE[_v.name] = _v

STRING_TO_VARIABLE.update({
    # Функции
    "s": Variable.DISPLACEMENT,
    "t1": Variable.TIME_START,
    "t2": Variable.TIME_END,
    "R_rad": Variable.RADIUS,
    "r": Variable.RADIUS,
    "x(t)": Variable.X_FUNC,
    "v(t)": Variable.V_FUNC,
    "a(t)": Variable.A_FUNC,
    "F(t)": Variable.F_FUNC,
    # Индексы и синонимы механики
    "m_1": Variable.MASS_1,
    "m_2": Variable.MASS_2,
    "m_vapor": Variable.MASS,
    "mass_rod": Variable.MASS_ROD,
    "v_0": Variable.VELOCITY_0,
    "v_1": Variable.VELOCITY_1,
    "v_2": Variable.VELOCITY_2,
    "u": Variable.U_SPEED,
    "delta_x": Variable.SPRING_X,
    "x": Variable.SPRING_X,
    "F_tp": Variable.FORCE_FRICTION,
    "F_fr": Variable.FORCE_FRICTION,
    "N": Variable.NORMAL_FORCE,
    "T_nit": Variable.TENSION,
    "t_tension": Variable.TENSION,
    "P": Variable.WEIGHT,
    "p_ph": Variable.MOMENTUM_PHOTONS,
    "S_pl": Variable.AREA,
    "Area": Variable.AREA,
    "area": Variable.AREA,
    # МКТ и термодинамика
    "c_heat": Variable.SPECIFIC_HEAT,
    "L": Variable.LATENT_VAP,
    "M": Variable.MOLAR_MASS,
    "n": Variable.CONCENTRATION,
    "m_0": Variable.MOLECULE_MASS,
    "v_kv": Variable.V_RMS,
    "v_кв": Variable.V_RMS,
    "Ek_avg": Variable.E_K_AVG,
    "E_avg": Variable.E_K_AVG,
    "dU": Variable.DELTA_U,
    "ΔU": Variable.DELTA_U,
    "dT": Variable.DELTA_TEMP,
    "ΔT": Variable.DELTA_TEMP,
    "dV": Variable.DELTA_V,
    "ΔV": Variable.DELTA_V,
    "i": Variable.DEGREES_OF_FREEDOM,
    "gamma": Variable.ADIABATIC_INDEX,
    "γ": Variable.ADIABATIC_INDEX,
    "Cv": Variable.C_V,
    "Cp": Variable.C_P,
    "Cv_mol": Variable.C_V_MOLAR,
    "Cp_mol": Variable.C_P_MOLAR,
    "p_1": Variable.PRESSURE_1,
    "p_2": Variable.PRESSURE_2,
    "V_1": Variable.VOLUME_1,
    "V_2": Variable.VOLUME_2,
    "T_1": Variable.TEMP_1,
    "T_2": Variable.TEMP_2,
    # Электродинамика и Кванты
    "q_charge": Variable.CHARGE,
    "U_volt": Variable.VOLTAGE,
    "R_ohm": Variable.RESISTANCE,
    "L_ind": Variable.INDUCTANCE,
    "nu": Variable.FREQ_LIGHT,
    "nu_freq": Variable.FREQ_LIGHT,
    "ν": Variable.AMOUNT_SUBSTANCE,
})


# =====================================================================
# КОНТЕКСТНОЕ РАЗРЕШЕНИЕ КОЛЛИЗИЙ ПЕРЕМЕННЫХ ЕГЭ (R, S, L, T, p/P, nu, N, U)
# =====================================================================

_THERMO_CONTEXT_KEYS = {
    "T", "T1", "T2", "delta_T", "dT", "V", "V1", "V2", "delta_V", "dV",
    "P_press", "p1", "p2", "nu_mol", "M", "M_mol", "n_conc", "n",
    "v_rms", "v_kv", "E_k_avg", "U_int", "delta_U", "dU", "Q", "i", "i_deg",
    "C_V", "C_p", "gamma", "gamma_ad", "process",
}
_ELECTRIC_CONTEXT_KEYS = {
    "I", "U", "U_volt", "R", "R_ohm", "P_el", "Q_joule", "q", "q_charge",
    "B", "Phi", "E_ind", "E_emf", "C", "L_ind", "T_thomson",
}
_ROTATION_CONTEXT_KEYS = {
    "omega", "freq_rot", "T_period", "R_radius", "r",
}
_QUANTUM_CONTEXT_KEYS = {
    "lambda_wave", "A_vyh", "E_ph", "U_stop", "p_photons", "lambda_decay", "A_act",
}


def resolve_variable_name(
    raw_name: str,
    raw_value_str: str = "",
    context_keys: Iterable[str] | None = None,
) -> Variable | None:
    """
    Разрешает имя переменной с учётом единиц измерения в значении и контекста остальных величин.
    Закрывает основные коллизии ЕГЭ: R, S, L, T, p/P, nu, N, U.
    """
    name = raw_name.strip()
    val = str(raw_value_str).strip()
    ctx = {str(k).strip() for k in (context_keys or ())} - {name}

    if name == "R":
        if any(u in val for u in ("Ом", "кОм", "МОм", "мОм")):
            return Variable.RESISTANCE
        if any(u in val for u in ("м", "см", "мм", "км")):
            return Variable.RADIUS
        if ctx & (_ROTATION_CONTEXT_KEYS | {"v", "a", "v_max", "mu"}) and not (ctx & _ELECTRIC_CONTEXT_KEYS):
            return Variable.RADIUS
        return Variable.RESISTANCE

    if name == "S":
        if any(u in val for u in ("м2", "м^2", "м²", "см2", "см^2", "см²", "мм2", "мм^2", "мм²")):
            return Variable.AREA
        if val and val.endswith(("м", "nm", "um")):
            return Variable.DISPLACEMENT
        if ctx & {"B", "Phi", "P_press", "F_arch", "p", "P"} and not (ctx & {"v", "v0", "a", "t"}):
            return Variable.AREA
        return Variable.DISPLACEMENT

    if name == "L":
        if any(u in val for u in ("Гн", "мГн", "мкГн")):
            return Variable.INDUCTANCE
        if any(u in val for u in ("Дж/кг", "кДж/кг", "МДж/кг")):
            return Variable.LATENT_VAP
        if ctx & _ELECTRIC_CONTEXT_KEYS:
            return Variable.INDUCTANCE
        return Variable.LATENT_VAP

    if name == "T":
        if any(u in val for u in ("К", "K", "°C", "°С", "℃")):
            return Variable.TEMP
        if any(u in val for u in ("Н", "кН", "мН")):
            return Variable.TENSION
        if any(u in val for u in ("с", "мс", "мин", "ч")):
            return Variable.THOMSON_PERIOD if (ctx & {"L_ind", "C"}) else Variable.PERIOD
        if ctx & {"m1","m2"} and "F" in ctx:
            return Variable.TENSION
        if ctx & _THERMO_CONTEXT_KEYS:
            return Variable.TEMP
        if ctx & {"L_ind", "C"}:
            return Variable.THOMSON_PERIOD
        if ctx & _ROTATION_CONTEXT_KEYS:
            return Variable.PERIOD
        return Variable.TEMP

    if name in ("p", "P"):
        if any(u in val for u in ("Па", "кПа", "МПа", "гПа", "атм", "atm", "мм.рт.ст.")):
            return Variable.PRESSURE
        if any(u in val for u in ("Вт", "кВт", "МВт", "мВт")):
            return Variable.POWER_EL if (ctx & _ELECTRIC_CONTEXT_KEYS) else Variable.POWER_MECH
        if any(u in val for u in ("кг·м/с", "кг*м/с")):
            return Variable.MOMENTUM
        if any(u in val for u in ("Н", "кН", "мН")):
            return Variable.WEIGHT
        if ctx & {"S_area", "Area", "area", "S_pl"} or ("F" in ctx and "S" in ctx and not val):
            return Variable.PRESSURE
        if name == "P" and (ctx & {"I", "U_volt", "R_ohm", "Q_joule"}):
            return Variable.POWER_EL
        if ctx & _THERMO_CONTEXT_KEYS:
            return Variable.PRESSURE
        if name == "P" and "A" in ctx and "t" in ctx:
            return Variable.POWER_MECH
        if name == "P" and (ctx & _ELECTRIC_CONTEXT_KEYS):
            return Variable.POWER_EL
        return Variable.MOMENTUM if name == "p" else Variable.WEIGHT

    if name in ("nu", "ν"):
        if "об/" in val or (ctx & _ROTATION_CONTEXT_KEYS and not ctx & _QUANTUM_CONTEXT_KEYS):
            return Variable.FREQUENCY_ROT
        if any(u in val for u in ("моль", "ммоль", "кмоль")):
            return Variable.AMOUNT_SUBSTANCE
        if any(u in val for u in ("Гц", "кГц", "МГц", "ГГц", "ТГц", "с^-1", "с⁻¹", "1/с")):
            return Variable.FREQ_LIGHT
        if ctx & _THERMO_CONTEXT_KEYS:
            return Variable.AMOUNT_SUBSTANCE
        if ctx & _QUANTUM_CONTEXT_KEYS:
            return Variable.FREQ_LIGHT
        return Variable.AMOUNT_SUBSTANCE if name == "ν" else Variable.FREQ_LIGHT

    if name == "N":
        if any(u in val for u in ("Вт", "кВт", "МВт", "мВт")):
            return Variable.POWER_MECH
        if any(u in val for u in ("Н", "кН", "мН")):
            return Variable.NORMAL_FORCE
        if ctx & (_THERMO_CONTEXT_KEYS | _QUANTUM_CONTEXT_KEYS):
            return Variable.PARTICLES_COUNT
        if ctx & {"A", "t", "eta"} and not (ctx & {"mu", "F_tr", "alpha"}):
            return Variable.POWER_MECH
        return Variable.NORMAL_FORCE

    if name == "U":
        if any(u in val for u in ("Дж", "кДж", "МДж", "мДж")):
            return Variable.INTERNAL_ENERGY
        if any(u in val for u in ("В", "мВ", "кВ", "МВ")):
            return Variable.VOLTAGE
        if ctx & (_THERMO_CONTEXT_KEYS - {"Q"}) and not (ctx & _ELECTRIC_CONTEXT_KEYS):
            return Variable.INTERNAL_ENERGY
        return Variable.VOLTAGE

    return STRING_TO_VARIABLE.get(name)


# =====================================================================
# СЛОВАРЬ ДЛЯ УМНОГО ПОИСКА И АВТОКОМПЛИТА В ИНТЕРФЕЙСЕ (UI)
# =====================================================================
UI_SUGGESTIONS = {
    # Механика и Кинематика
    "m": "Масса тела (m)",
    "m1": "Масса первого тела (m1)",
    "m2": "Масса второго тела (m2)",
    "v": "Скорость конечная (v)",
    "v0": "Скорость начальная (v0)",
    "t": "Время движения / процесса (t)",
    "t_start": "Начальный момент времени (t_start)",
    "t_end": "Конечный момент времени (t_end)",
    "S": "Путь / Перемещение (S)",
    "a": "Ускорение (a)",
    "h": "Высота (h)",
    "R_radius": "Радиус кривизны / траектории (R_radius)",
    "alpha": "Угол наклона в градусах (alpha)",
    "omega": "Угловая скорость (omega)",
    "freq_rot": "Частота вращения (freq_rot)",
    "T_period": "Период вращения / колебаний (T_period)",
    "mu": "Коэффициент трения (mu)",

    # Силы и Энергия
    "F": "Сила равнодействующая (F)",
    "F_pull": "Сила тяги (F_pull)",
    "F_tr": "Сила трения (F_tr)",
    "N_norm": "Сила нормальной реакции (N_norm)",
    "T_tension": "Сила натяжения нити (T_tension)",
    "P_weight": "Вес тела (P_weight)",
    "k": "Жесткость пружины (k)",
    "x_spring": "Деформация пружины (x_spring)",
    "p": "Импульс тела (p)",
    "rho": "Плотность вещества / газа (rho)",
    "V": "Объем (V)",
    "E_k": "Кинетическая энергия (E_k)",
    "E_p": "Потенциальная энергия (E_p)",
    "E_mech": "Полная механическая энергия (E_mech)",
    "A": "Работа механическая / газа (A)",
    "N_power": "Механическая мощность (N_power)",
    "eta": "КПД в долях или % (eta)",

    # МКТ и Термодинамика
    "P_press": "Давление газа (P_press / p)",
    "T": "Абсолютная температура (T)",
    "delta_T": "Изменение температуры (delta_T)",
    "nu_mol": "Количество вещества (nu_mol)",
    "M_mol": "Молярная масса (M_mol / M)",
    "n_conc": "Концентрация молекул (n_conc / n)",
    "m0": "Масса одной молекулы (m0)",
    "v_rms": "Среднеквадратичная скорость молекул (v_rms)",
    "E_k_avg": "Средняя кинетическая энергия молекулы (E_k_avg)",
    "U_int": "Внутренняя энергия газа (U_int)",
    "delta_U": "Изменение внутренней энергии (delta_U)",
    "Q": "Количество теплоты (Q)",
    "c": "Удельная теплоемкость (c)",
    "L_vap": "Удельная теплота парообразования (L_vap)",
    "lambda_melt": "Удельная теплота плавления (lambda_melt)",
    "m_rod": "Масса нагреваемого стержня (m_rod)",
    "i_deg": "Число степеней свободы газа (i_deg: 3 или 5)",
    "gamma_ad": "Показатель адиабаты (gamma_ad)",
    "C_V": "Изохорная теплоемкость газа (C_V)",
    "C_p": "Изобарная теплоемкость газа (C_p)",
    "C_V_mol": "Молярная изохорная теплоемкость (C_V_mol)",
    "C_p_mol": "Молярная изобарная теплоемкость (C_p_mol)",
    "p1": "Начальное давление (p1)",
    "p2": "Конечное давление (p2)",
    "V1": "Начальный объем (V1)",
    "V2": "Конечный объем (V2)",
    "T1": "Начальная температура (T1)",
    "T2": "Конечная температура (T2)",
    "delta_V": "Изменение объема (delta_V)",
    "process": "Тип процесса (изохорный / изобарный / изотермический / адиабатный)",

    # Электричество и Магнетизм
    "I": "Сила тока (I)",
    "U": "Напряжение (U)",
    "R": "Электрическое сопротивление (R)",
    "P_el": "Электрическая мощность (P_el)",
    "Q_joule": "Теплота Джоуля-Ленца (Q_joule)",
    "q_charge": "Электрический заряд (q_charge)",
    "B": "Магнитная индукция (B)",
    "l": "Длина проводника в магнитном поле (l)",
    "S_area": "Площадь контура / сечения (S_area)",
    "Phi": "Магнитный поток (Phi)",
    "E_ind": "ЭДС индукции (E_ind)",
    "E_emf": "ЭДС источника тока (E_emf)",
    "L_ind": "Индуктивность катушки (L_ind)",
    "C": "Электроемкость конденсатора (C)",
    "T_thomson": "Период колебаний контура (T_thomson)",

    # Матанализ (Функции)
    "x(t)": "Уравнение координаты от времени x(t)",
    "v(t)": "Уравнение скорости от времени v(t)",
    "a(t)": "Уравнение ускорения от времени a(t)",
    "F(t)": "Уравнение силы от времени F(t)",

    # Кванты и Микромир
    "nu_freq": "Частота излучения (nu_freq)",
    "lambda_wave": "Длина волны (lambda_wave)",
    "A_vyh": "Работа выхода электронов (A_vyh)",
    "E_ph": "Энергия фотона (E_ph)",
    "U_stop": "Запирающее напряжение (U_stop)",
    "p_photons": "Импульс фотонов (p_photons)",
    "N_particles": "Число частиц / молекул / фотонов (N_particles)",
    "lambda_decay": "Постоянная радиоактивного распада (lambda_decay)",
    "A_act": "Активность радиоактивного источника (A_act)",
}
