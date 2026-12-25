# constants.py
import math
from typing import Literal

ConstantMode = Literal["ege", "exact"]
DEFAULT_MODE: ConstantMode = "ege"

# Значения из официальных справочных данных КИМ ЕГЭ по физике (ФИПИ)
EGE_CONSTANTS: dict[str, float] = {
    # Механика и гравитация
    "g": 10.0,                       # Ускорение свободного падения (м/с²)
    "G_grav": 6.7e-11,               # Гравитационная постоянная (Н·м²/кг²)
    "M_earth": 6.0e24,               # Масса Земли (кг)
    "R_earth": 6.4e6,                # Радиус Земли (м)

    # Термодинамика и МКТ
    "R_univ": 8.31,                  # Универсальная газовая постоянная (Дж/(моль·К))
    "R_gas": 8.31,                   # Алиас под Variable.GAS_CONSTANT
    "k_boltzmann": 1.38e-23,         # Постоянная Больцмана (Дж/К)
    "N_A": 6.0e23,                   # Число Авогадро (1/моль)
    "sigma": 5.67e-8,                # Постоянная Стефана-Больцмана (Вт/(м²·К⁴))
    "u_amu": 1.66e-27,               # Атомная единица массы (кг)
    "p_atm": 1.0e5,                  # Нормальное атмосферное давление (Па)

    # Электродинамика и оптика
    "c_light": 3.0e8,                # Скорость света в вакууме (м/с)
    "q_e": 1.6e-19,                  # Элементарный заряд (Кл)
    "e_charge": 1.6e-19,             # Алиас под Variable.ELEM_CHARGE
    "m_e": 9.1e-31,                  # Масса электрона (кг)
    "m_p": 1.673e-27,                # Масса протона (кг)
    "m_n": 1.675e-27,                # Масса нейтрона (кг)
    "k_coulomb": 9.0e9,              # Коэффициент закона Кулона (Н·м²/Кл²)
    "eps0": 8.85e-12,                # Электрическая постоянная (Ф/м)
    "mu0": 4.0 * math.pi * 1e-7,     # Магнитная постоянная (Гн/м)

    # Квантовая физика
    "h": 6.6e-34,                    # Постоянная Планка (Дж·с)
    "h_planck": 6.6e-34,             # Алиас под Variable.PLANCK
    "h_bar": 6.6e-34 / (2.0 * math.pi),  # Приведённая постоянная Планка (Дж·с)
    "R_inf": 1.097e7,                # Постоянная Ридберга (1/м)

    # Математика ('e' зарезервирована строго за числом Эйлера)
    "pi": math.pi,
    "e": math.e,
}

# Точные физические константы (СИ / CODATA)
EXACT_CONSTANTS: dict[str, float] = {
    # Механика и гравитация
    "g": 9.81,                       # Ускорение свободного падения (м/с²)
    "G_grav": 6.67430e-11,           # Гравитационная постоянная (Н·м²/кг²)
    "M_earth": 5.9722e24,            # Масса Земли (кг)
    "R_earth": 6.371e6,              # Радиус Земли (м)

    # Термодинамика и МКТ
    "R_univ": 8.314462618,           # Универсальная газовая постоянная (Дж/(моль·К))
    "R_gas": 8.314462618,            # Алиас под Variable.GAS_CONSTANT
    "k_boltzmann": 1.380649e-23,     # Постоянная Больцмана (Дж/К)
    "N_A": 6.02214076e23,            # Число Авогадро (1/моль)
    "sigma": 5.670374419e-8,         # Постоянная Стефана-Больцмана (Вт/(м²·К⁴))
    "u_amu": 1.66053906660e-27,      # Атомная единица массы (кг)
    "p_atm": 101325.0,               # Нормальное атмосферное давление (Па)

    # Электродинамика и оптика
    "c_light": 299792458.0,          # Скорость света в вакууме (м/с)
    "q_e": 1.602176634e-19,          # Элементарный заряд (Кл)
    "e_charge": 1.602176634e-19,     # Алиас под Variable.ELEM_CHARGE
    "m_e": 9.1093837015e-31,         # Масса покоя электрона (кг)
    "m_p": 1.67262192369e-27,        # Масса покоя протона (кг)
    "m_n": 1.67492749804e-27,        # Масса покоя нейтрона (кг)
    "k_coulomb": 8.9875517923e9,     # Коэффициент закона Кулона (Н·м²/Кл²)
    "eps0": 8.8541878128e-12,        # Электрическая постоянная (Ф/м)
    "mu0": 1.25663706212e-6,         # Магнитная постоянная (Гн/м)

    # Квантовая физика
    "h": 6.62607015e-34,             # Постоянная Планка (Дж·с)
    "h_planck": 6.62607015e-34,      # Алиас под Variable.PLANCK
    "h_bar": 1.054571817e-34,        # Приведённая постоянная Планка (Дж·с)
    "R_inf": 1.0973731568e7,         # Постоянная Ридберга (1/м)

    # Математика ('e' зарезервирована строго за числом Эйлера)
    "pi": math.pi,
    "e": math.e,
}

CONSTANT_PROFILES: dict[ConstantMode, dict[str, float]] = {
    "ege": EGE_CONSTANTS,
    "exact": EXACT_CONSTANTS,
}


def get_constants(mode: ConstantMode = DEFAULT_MODE) -> dict[str, float]:
    """Возвращает копию словаря констант для режима 'ege' или 'exact'."""
    if mode not in CONSTANT_PROFILES:
        allowed = ", ".join(CONSTANT_PROFILES.keys())
        raise ValueError(f"Неизвестный режим констант '{mode}'. Доступны: {allowed}")
    return dict(CONSTANT_PROFILES[mode])


def get_constant(name: str, mode: ConstantMode = DEFAULT_MODE) -> float:
    """Возвращает значение одной константы по ключу для выбранного режима."""
    profile = CONSTANT_PROFILES.get(mode)
    if profile is None:
        allowed = ", ".join(CONSTANT_PROFILES.keys())
        raise ValueError(f"Неизвестный режим констант '{mode}'. Доступны: {allowed}")
    if name not in profile:
        raise KeyError(f"Неизвестная константа '{name}'")
    return profile[name]


def get_unit_factors(mode: ConstantMode = DEFAULT_MODE) -> dict[str, float]:
    """Коэффициенты внесистемных единиц, завязанных на константы (эВ, а.е.м. и др.)."""
    c = get_constants(mode)
    q_e = c["q_e"]
    u_amu = c["u_amu"]
    return {
        "эв": q_e,
        "ev": q_e,
        "кэв": q_e * 1e3,
        "kev": q_e * 1e3,
        "мэв": q_e * 1e6,
        "mev": q_e * 1e6,
        "нм": 1e-9,
        "nm": 1e-9,
        "мкм": 1e-6,
        "um": 1e-6,
        "аем": u_amu,
        "а.е.м.": u_amu,
        "amu": u_amu,
    }


# Обратная совместимость со старыми импортами (math_engine.py и др.)
CONSTANTS: dict[str, float] = get_constants(DEFAULT_MODE)
UNIT_FACTORS: dict[str, float] = get_unit_factors(DEFAULT_MODE)
