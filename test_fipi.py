# test_fipi.py
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import math_engine
from solver import solve_and_calculate


@dataclass(frozen=True)
class TestCase:
    id: str
    section: str
    title: str
    given: dict[str, Any]
    target: str
    mode: str = "ege"
    process: str | None = None
    expected: float | None = None
    rel_tol: float = 1e-3
    abs_tol: float = 1e-6
    symbolic_probe_t: float | None = None
    expect_error: bool = False
    error_substring: str | None = None


TEST_CASES: tuple[TestCase, ...] = (
    # =========================================================================
    # 1. МАТАНАЛИЗ (ПРОИЗВОДНЫЕ И ИНТЕГРАЛЫ)
    # =========================================================================
    TestCase(
        id="CALC-01",
        section="Матанализ",
        title="Импульс из x(t) = 3t^2 - 5t + 2 в момент t = 3 с",
        given={"x(t)": "3*t^2 - 5*t + 2 м", "t": "3 с", "m": "2 кг"},
        target="p",
        expected=26.0,
    ),
    TestCase(
        id="CALC-02",
        section="Матанализ",
        title="Аналитическая функция силы F(t) = m·x''(t)",
        given={"x(t)": "2*t^3 + t^2", "m": "3 кг"},
        target="F",
        expected=78.0,  # F(t) = 36*t + 6; при t = 2 -> 78
        symbolic_probe_t=2.0,
    ),
    TestCase(
        id="CALC-03",
        section="Матанализ",
        title="Конечная скорость через интеграл ускорения v = v0 + ∫a(t)dt",
        given={"a(t)": "4*t", "v0": "2 м/с", "t_start": "0 с", "t_end": "3 с"},
        target="v",
        expected=20.0,
    ),
    # =========================================================================
    # 2. КИНЕМАТИКА И ДВИЖЕНИЕ ПО ОКРУЖНОСТИ
    # =========================================================================
    TestCase(
        id="KIN-01",
        section="Кинематика",
        title="Путь без времени с переводом км/ч -> м/с",
        given={"v0": "36 км/ч", "v": "72 км/ч", "a": "2 м/с²"},
        target="S",
        expected=75.0,
    ),
    TestCase(
        id="KIN-02",
        section="Кинематика",
        title="Линейная скорость по окружности (коллизия R в см)",
        given={"freq_rot": "5 Гц", "R": "20 см"},
        target="v",
        expected=2.0 * math.pi,
    ),
    TestCase(
        id="KIN-03",
        section="Кинематика",
        title="Максимальная скорость в повороте по трению",
        given={"mu": "0.4", "R": "100 м"},
        target="v_max",
        expected=20.0,
    ),
    # =========================================================================
    # 3. ДИНАМИКА, ЭНЕРГИЯ И ПРОФИЛИ КОНСТАНТ
    # =========================================================================
    TestCase(
        id="DYN-01",
        section="Динамика",
        title="Сила тяги вверх по наклонной плоскости с трением",
        given={"m": "2 кг", "a": "1 м/с²", "alpha": "30 °", "mu": "0.2"},
        target="F_pull",
        expected=2.0 * (1.0 + 10.0 * 0.5 + 0.2 * 10.0 * math.sqrt(3.0) / 2.0),
    ),
    TestCase(
        id="DYN-02",
        section="Динамика",
        title="Связанные грузы (система 2x2): натяжение нити T",
        given={"m1": "2 кг", "m2": "3 кг", "F": "25 Н", "mu": "0.1"},
        target="T_tension",
        expected=15.0,
    ),
    TestCase(
        id="DYN-03",
        section="Динамика",
        title="Режим ЕГЭ (g = 10): потенциальная энергия",
        given={"m": "5 кг", "h": "10 м"},
        target="E_p",
        mode="ege",
        expected=500.0,
    ),
    TestCase(
        id="DYN-04",
        section="Динамика",
        title="Точный режим (g = 9.81): потенциальная энергия",
        given={"m": "5 кг", "h": "10 м"},
        target="E_p",
        mode="exact",
        expected=490.5,
    ),
    TestCase(
        id="EN-01",
        section="Энергия",
        title="ЗСЭ без трения (обратный шаг): скорость падения с 20 м",
        given={"h": "20 м", "m": "2 кг"},
        target="v",
        expected=20.0,
    ),
    TestCase(
        id="EN-02",
        section="Энергия",
        title="Электрическая мощность через механическую работу и КПД в %",
        given={"F": "500 Н", "S": "20 м", "t": "10 с", "eta": "80 %"},
        target="P_el",
        expected=1250.0,
    ),
    # =========================================================================
    # 4. МКТ И ГАЗОВЫЕ ЗАКОНЫ (В ТОМ ЧИСЛЕ ЗАДАЧИ С ФОТО)
    # =========================================================================
    TestCase(
        id="MKT-01",
        section="МКТ",
        title="Кислород: температура по давлению и плотности (фото, №1)",
        given={"p": "124 кПа", "rho": "1.62 кг/м³", "M": "32 г/моль"},
        target="T",
        expected=(124000.0 * 0.032) / (1.62 * 8.31),
    ),
    TestCase(
        id="MKT-02",
        section="МКТ",
        title="Азот 28 г, 30 л, v_кв = 600 м/с -> давление (фото, №2)",
        given={"m": "28 г", "V": "30 л", "v_rms": "600 м/с"},
        target="p",
        expected=112000.0,
    ),
    TestCase(
        id="MKT-03",
        section="МКТ",
        title="Число атомов в 79 г золота Au-197 (фото, №6; коллизия N)",
        given={"m": "79 г", "M": "197 г/моль"},
        target="N",
        expected=(0.079 / 0.197) * 6.0e23,
    ),
    TestCase(
        id="MKT-04",
        section="МКТ",
        title="Изохорный нагрев с 27 °C до 87 °C: закон Шарля (фото, №7)",
        given={"p1": "100 кПа", "T1": "27 °C", "T2": "87 °C"},
        target="p2",
        process="изохорный",
        expected=100000.0 * (87.0 + 273.15) / (27.0 + 273.15),
    ),
    TestCase(
        id="MKT-05",
        section="МКТ",
        title="Давление через концентрацию p = n·k·T (научная запись 2*10^25)",
        given={"n": "2*10^25 м⁻³", "T": "300 К"},
        target="p",
        expected=2e25 * 1.38e-23 * 300.0,
    ),
    # =========================================================================
    # 5. ТЕРМОДИНАМИКА (ДОСКА И ТАБЛИЦА ПРОЦЕССОВ ИЗ ТЕТРАДИ)
    # =========================================================================
    TestCase(
        id="TH-01",
        section="Термодинамика",
        title="Изотермическая работа A = ν·R·T·ln(V2/V1) (с доски)",
        given={"nu": "2 моль", "T": "27 °C", "V1": "10 л", "V2": "20 л"},
        target="A",
        process="изотермический",
        expected=2.0 * 8.31 * (27.0 + 273.15) * math.log(2.0),
    ),
    TestCase(
        id="TH-02",
        section="Термодинамика",
        title="Изобарный процесс (i = 5): Q = ((i+2)/2)·p·ΔV",
        given={"i": "5", "p": "100 кПа", "V1": "2 л", "V2": "5 л"},
        target="Q",
        process="изобарный",
        expected=1050.0,
    ),
    TestCase(
        id="TH-03",
        section="Термодинамика",
        title="Изохорный процесс + проверка бага delta_T в °C (без +273.15)",
        given={"i": "3", "nu": "2 моль", "delta_T": "50 °C"},
        target="Q",
        process="изохорный",
        expected=1.5 * 2.0 * 8.31 * 50.0,
    ),
    TestCase(
        id="TH-04",
        section="Термодинамика",
        title="Адиабатный процесс: A = -ΔU",
        given={"delta_U": "-500 Дж"},
        target="A",
        process="адиабатный",
        expected=500.0,
    ),
    TestCase(
        id="TH-05",
        section="Термодинамика",
        title="Показатель адиабаты γ = (i+2)/i для двухатомного газа",
        given={"i": "5"},
        target="gamma",
        expected=1.4,
    ),
    TestCase(
        id="TH-06",
        section="Термодинамика",
        title="Внутренняя энергия U (коллизия U: энергия vs напряжение)",
        given={"i": "3", "nu": "2 моль", "T": "300 К"},
        target="U",
        expected=1.5 * 2.0 * 8.31 * 300.0,
    ),
    # =========================================================================
    # 6. ЭЛЕКТРОДИНАМИКА И КВАНТЫ
    # =========================================================================
    TestCase(
        id="EL-01",
        section="Электродинамика",
        title="Закон Ома + Джоуля-Ленца (перевод мин -> с)",
        given={"U": "12 В", "R": "4 Ом", "t": "1 мин"},
        target="Q_joule",
        expected=2160.0,
    ),
    TestCase(
        id="EL-02",
        section="Электродинамика",
        title="Формула Томсона (коллизии L в мГн и T как период контура)",
        given={"L": "4 мГн", "C": "10 мкФ"},
        target="T",
        expected=2.0 * math.pi * math.sqrt(4e-3 * 10e-6),
    ),
    TestCase(
        id="EL-03",
        section="Электродинамика",
        title="ЭДС вращающейся рамки (коллизия S в см²)",
        given={"B": "0.5 Тл", "S": "200 см²", "freq_rot": "10 Гц"},
        target="E_ind",
        expected=0.5 * 0.02 * 2.0 * math.pi * 10.0,
    ),
    TestCase(
        id="QM-01",
        section="Кванты",
        title="Фотоэффект: нм и эВ -> запирающее напряжение U_stop",
        given={"lambda_wave": "400 нм", "A_vyh": "2 эВ"},
        target="U_stop",
        expected=((6.6e-34 * 3.0e8 / 400e-9) - 2.0 * 1.6e-19) / 1.6e-19,
    ),
    # =========================================================================
    # 7. ПРОВЕРКА ОДЗ И ДИАГНОСТИКИ ОШИБОК
    # =========================================================================
    TestCase(
        id="ODZ-01",
        section="ОДЗ и защита",
        title="Отклонение отрицательной массы",
        given={"m": "-2 кг", "a": "3 м/с²"},
        target="F",
        expect_error=True,
        error_substring="строго больше нуля",
    ),
    TestCase(
        id="ODZ-02",
        section="ОДЗ и защита",
        title="Отклонение температуры ниже абсолютного нуля (-300 °C)",
        given={"T": "-300 °C", "V": "10 л", "nu": "1 моль"},
        target="p",
        expect_error=True,
        error_substring="строго больше нуля",
    ),
    TestCase(
        id="ODZ-03",
        section="ОДЗ и защита",
        title="Отклонение скорости выше скорости света",
        given={"v": "4*10^8 м/с", "m": "1 кг"},
        target="E_k",
        expect_error=True,
        error_substring="скорость света",
    ),
    TestCase(
        id="ODZ-04",
        section="ОДЗ и защита",
        title="Отклонение КПД выше 100%",
        given={"eta": "120 %", "N_power": "100 Вт"},
        target="P_el",
        expect_error=True,
        error_substring="КПД",
    ),
    TestCase(
        id="ODZ-05",
        section="ОДЗ и защита",
        title="Невозможный фотоэффект (E_ph < A_вых)",
        given={"lambda_wave": "800 нм", "A_vyh": "5 эВ"},
        target="U_stop",
        expect_error=True,
        error_substring="Фотоэффект невозможен",
    ),
    TestCase(
        id="ODZ-06",
        section="ОДЗ и защита",
        title="Диагностика нехватки данных при незамкнутой цепочке",
        given={"m": "2 кг"},
        target="E_k",
        expect_error=True,
        error_substring="не хватает",
    ),
)


def run_case(tc: TestCase) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = solve_and_calculate(
        tc.given,
        tc.target,
        mode=tc.mode,
        process=tc.process,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    err = res.get("error")
    passed = False
    reason = ""
    actual_val: Any = res.get("result")

    if tc.expect_error:
        if err is None:
            reason = f"Ожидалась ошибка, но получен ответ: {res.get('final_answer_str')}"
        elif tc.error_substring and tc.error_substring.lower() not in err.lower():
            reason = f"Ошибка не содержит '{tc.error_substring}': {err}"
        else:
            passed = True
            reason = f"Корректно отклонено: {err.splitlines()[0]}"
    else:
        if err is not None:
            reason = f"Неожиданная ошибка: {err}"
        elif tc.symbolic_probe_t is not None:
            if not isinstance(actual_val, str):
                reason = f"Ожидалась символьная функция, получено: {actual_val!r}"
            else:
                try:
                    probed = math_engine.eval_ast(actual_val, {"t": tc.symbolic_probe_t})
                    if math.isclose(probed, tc.expected or 0.0, rel_tol=tc.rel_tol, abs_tol=tc.abs_tol):
                        passed = True
                        reason = f"F(t) = {actual_val} (при t={tc.symbolic_probe_t} -> {probed:.4g})"
                    else:
                        reason = f"F(t) = {actual_val}: при t={tc.symbolic_probe_t} получено {probed}, ожидалось {tc.expected}"
                except Exception as exc:
                    reason = f"Не удалось вычислить символьный ответ '{actual_val}': {exc}"
        else:
            if not isinstance(actual_val, (int, float)):
                reason = f"Ожидалось число, получено: {actual_val!r}"
            elif math.isclose(float(actual_val), float(tc.expected), rel_tol=tc.rel_tol, abs_tol=tc.abs_tol):
                passed = True
                reason = f"{res.get('final_answer_str')} (шагов: {len(res.get('steps', []))})"
            else:
                reason = f"Получено {actual_val:.6g}, ожидалось {tc.expected:.6g}"

    return {
        "id": tc.id,
        "section": tc.section,
        "title": tc.title,
        "mode": tc.mode,
        "process": tc.process,
        "given": tc.given,
        "target": tc.target,
        "expected": tc.expected if not tc.expect_error else "ERROR",
        "actual": actual_val if err is None else f"ERROR: {err}",
        "final_answer_str": res.get("final_answer_str"),
        "si_conversions": res.get("si_conversions", []),
        "steps": res.get("steps", []),
        "warnings": res.get("warnings", []),
        "passed": passed,
        "reason": reason,
        "elapsed_ms": round(elapsed_ms, 2),
    }


def main() -> int:
    results = [run_case(tc) for tc in TEST_CASES]
    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)

    print("=" * 76)
    print(f"ТЕСТОВЫЙ ПОЛИГОН PHYSICS-SOLVER (ФИПИ + МКТ/ТЕРМОДИНАМИКА + ОДЗ)")
    print("=" * 76)

    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"[{status}] {r['id']:<7} | {r['section']:<15} | {r['title']}")
        if not r["passed"]:
            print(f"       -> {r['reason']}")

    # Сводка по разделам
    sections: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        sections.setdefault(r["section"], []).append(r)

    print("\n" + "-" * 76)
    print(f"{'Раздел':<20} | {'Пройдено':<10} | {'Точность':<10} | {'Среднее время'}")
    print("-" * 76)
    for sec, items in sections.items():
        ok = sum(1 for x in items if x["passed"])
        pct = 100.0 * ok / len(items)
        avg_ms = sum(x["elapsed_ms"] for x in items) / len(items)
        print(f"{sec:<20} | {ok:>2}/{len(items):<7} | {pct:6.1f}%    | {avg_ms:6.2f} мс")

    total_pct = 100.0 * passed_count / total_count
    print("-" * 76)
    print(f"ИТОГО: {passed_count}/{total_count} ({total_pct:.1f}%)")
    print("=" * 76)

    report_path = Path(__file__).with_name("fipi_report.json")
    report_payload = {
        "total": total_count,
        "passed": passed_count,
        "accuracy_percent": round(total_pct, 2),
        "by_section": {
            sec: {
                "passed": sum(1 for x in items if x["passed"]),
                "total": len(items),
                "accuracy_percent": round(100.0 * sum(1 for x in items if x["passed"]) / len(items), 2),
            }
            for sec, items in sections.items()
        },
        "cases": results,
    }
    report_path.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Отчёт сохранён в: {report_path}")

    return 0 if passed_count == total_count else 1


if __name__ == "__main__":
    sys.exit(main())
