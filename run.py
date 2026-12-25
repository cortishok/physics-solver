# run.py
from solver import solve_and_calculate


def print_solution(response: dict) -> None:
    """Выводит результат решения, перевод в СИ и предупреждения в консоль."""
    if response.get("error"):
        print(f"\nОШИБКА:\n{response['error']}\n")
        return

    print("\n" + "=" * 60)
    print(f"ЦЕЛЬ: Найти '{response['target']}' (режим: {response.get('mode', 'ege')})")
    if response.get("process"):
        print(f"ПРОЦЕСС: {response['process']}")
    print("=" * 60)

    if response.get("si_conversions"):
        print("ПЕРЕВОД В СИ:")
        for line in response["si_conversions"]:
            print(f"  {line}")
        print("-" * 60)

    print("ПОШАГОВЫЙ ХОД РЕШЕНИЯ:")
    for step in response["steps"]:
        print(f"  {step}")

    if response.get("warnings"):
        print("-" * 60)
        print("ПРЕДУПРЕЖДЕНИЯ:")
        for warn in response["warnings"]:
            print(f"  ! {warn}")

    print("=" * 60)
    print(f"ОТВЕТ: {response['target']} = {response['final_answer_str']}\n")


if __name__ == "__main__":
    # 1. Матанализ
    print_solution(
        solve_and_calculate(
            {"x(t)": "3*t^2 - 5*t + 2 м", "t": "3 с", "m": "2 кг"},
            "p",
        )
    )

    # 2. МКТ (задача №2 с твоего листка: азот 28 г, 30 л, v_кв = 600 м/с -> p)
    print_solution(
        solve_and_calculate(
            {"m": "28 г", "V": "30 л", "v_rms": "600 м/с"},
            "p",
        )
    )

    # 3. Изотермическая работа с доски: A = nu * R * T * ln(V2 / V1)
    print_solution(
        solve_and_calculate(
            {
                "process": "изотермический",
                "nu": "2 моль",
                "T": "27 °C",
                "V1": "10 л",
                "V2": "20 л",
            },
            "A",
        )
    )
