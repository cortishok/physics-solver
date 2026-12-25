# math_engine.py
from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict

from constants import ConstantMode, DEFAULT_MODE, get_constants
from variables import Variable

SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_ctg(x: float) -> float:
    t = math.tan(x)
    if abs(t) < 1e-15:
        raise ValueError("Математическая ошибка: котангенс не определён (деление на 0)")
    return 1.0 / t


SAFE_FUNCTIONS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "tg": math.tan,
    "ctg": _safe_ctg,
    "asin": math.asin,
    "arcsin": math.asin,
    "acos": math.acos,
    "arccos": math.acos,
    "atan": math.atan,
    "arctg": math.atan,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "abs": abs,
}

_NON_POLY_MARKERS = tuple(SAFE_FUNCTIONS.keys()) + ("/",)


def _insert_implicit_multiplication(s: str) -> str:
    """
    Препроцессор неявного умножения для школьной записи:
    '2t' -> '2*t', '2sin(t)' -> '2*sin(t)', '2(t+1)' -> '2*(t+1)',
    ')(x)' -> ')*(x)', 't(t+1)' -> 't*(t+1)' (не трогая вызовы функций sin(t)).
    """
    # 1. Между цифрой и буквой или открывающей скобкой (кроме экспоненты 1e-5, 2e10)
    s = re.sub(
        r"(\d(?<!e)(?<!E))\s*([a-zA-Z(])",
        lambda m: (
            m.group(0)
            if m.group(2) in ("e", "E") and re.match(r"^[eE][+-]?\d", s[m.start(2):])
            else f"{m.group(1)}*{m.group(2)}"
        ),
        s,
    )

    # 2. Между закрывающей скобкой и буквой, цифрой или открывающей скобкой: )( -> )*(
    s = re.sub(r"(\))\s*([a-zA-Z0-9(])", r"\1*\2", s)

    # 3. Между одиночной переменной (не именем функции!) и открывающей скобкой: t( -> t*(
    def _var_paren_repl(match: re.Match) -> str:
        word = match.group(1)
        if word in SAFE_FUNCTIONS:
            return f"{word}("
        return f"{word}*("

    s = re.sub(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", _var_paren_repl, s)
    return s


def normalize_expr(expr: str) -> str:
    """Приводит запись к синтаксису Python, расставляет неявное умножение и проверяет AST."""
    if not isinstance(expr, str):
        raise ValueError("Ошибка синтаксиса выражения")
    cleaned = (
        expr.strip()
        .replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("·", "*")
        .replace("×", "*")
        .replace("^", "**")
    )
    cleaned = re.sub(r"(?<=\d),(?=\d)", ".", cleaned)
    cleaned = _insert_implicit_multiplication(cleaned)
    try:
        ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Ошибка синтаксиса в формуле '{expr}': {exc}") from exc
    return cleaned


def _real_pow(left: float, right: float) -> float:
    """Возведение в степень с поддержкой нечётных корней из отрицательных чисел: (-8)^(1/3) = -2."""
    if left == 0.0 and right < 0.0:
        raise ZeroDivisionError("Математическая ошибка: 0 в отрицательной степени")
    if left < 0.0 and not float(right).is_integer():
        inv = round(1.0 / right) if abs(right) > 1e-9 else 0
        if inv != 0 and abs(right - 1.0 / inv) < 1e-7 and inv % 2 != 0:
            try:
                return -((-left) ** right)
            except OverflowError as exc:
                raise ValueError("Математическая ошибка: переполнение при возведении в степень") from exc
        raise ValueError("Математическая ошибка: корень чётной степени из отрицательного числа")
    try:
        res = float(left ** right)
    except OverflowError as exc:
        raise ValueError("Математическая ошибка: переполнение при возведении в степень") from exc
    if not math.isfinite(res):
        raise ValueError("Математическая ошибка: бесконечный или неопределённый результат")
    return res


def eval_ast(
    expr: str,
    env: dict | None = None,
    mode: ConstantMode = DEFAULT_MODE,
) -> float:
    """Безопасное вычисление математического выражения через AST с поддержкой констант и ОДЗ."""
    cleaned = normalize_expr(expr)
    tree = ast.parse(cleaned, mode="eval")

    variables = get_constants(mode)
    if env:
        variables.update(env)

    def _eval(node) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in variables:
                return float(variables[node.id])
            raise ValueError(f"Неизвестная переменная '{node.id}' в выражении")
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPERATORS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Div):
                if abs(right) == 0.0:
                    raise ZeroDivisionError("Математическая ошибка: деление на 0")
                res = float(left / right)
            elif isinstance(node.op, ast.Pow):
                res = _real_pow(left, right)
            else:
                res = float(SAFE_OPERATORS[type(node.op)](left, right))
            if not math.isfinite(res):
                raise ValueError("Математическая ошибка: переполнение вычислений")
            return res
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPERATORS:
            return float(SAFE_OPERATORS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name not in SAFE_FUNCTIONS:
                raise ValueError(f"Неизвестная функция '{func_name}'")
            if len(node.args) != 1:
                raise ValueError(f"Функция '{func_name}' принимает ровно 1 аргумент")
            arg_val = _eval(node.args[0])

            # Явная проверка области определения (ОДЗ) функций
            if func_name == "sqrt" and arg_val < 0:
                raise ValueError(f"Математическая ошибка: корень из отрицательного числа ({arg_val})")
            if func_name in ("asin", "arcsin", "acos", "arccos") and (arg_val < -1.0 or arg_val > 1.0):
                raise ValueError(
                    f"Математическая ошибка: аргумент {func_name}({arg_val}) вне диапазона [-1; 1]"
                )
            if func_name in ("log", "ln", "log10", "log2") and arg_val <= 0:
                raise ValueError(
                    f"Математическая ошибка: логарифм неположительного числа ({arg_val})"
                )

            try:
                res = float(SAFE_FUNCTIONS[func_name](arg_val))
            except (ValueError, OverflowError) as exc:
                raise ValueError(
                    f"Математическая ошибка: недопустимый аргумент для функции '{func_name}'"
                ) from exc
            if not math.isfinite(res):
                raise ValueError(f"Математическая ошибка: переполнение в функции '{func_name}'")
            return res
        raise ValueError("Недопустимая конструкция синтаксиса AST")

    return _eval(tree)


# --- СИМВОЛЬНОЕ ДИФФЕРЕНЦИРОВАНИЕ ---

def _const_value(node: ast.AST) -> float | None:
    """Извлекает числовую константу, включая унарный минус/плюс (например, -2 в t^(-2))."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant):
        if isinstance(node.operand.value, (int, float)):
            if isinstance(node.op, ast.USub):
                return -float(node.operand.value)
            if isinstance(node.op, ast.UAdd):
                return float(node.operand.value)
    return None


def _call_node(func_name: str, arg: ast.expr) -> ast.Call:
    return ast.Call(func=ast.Name(id=func_name, ctx=ast.Load()), args=[arg], keywords=[])


def symbolic_derivative_str(expr: str, var: str = "t") -> str:
    """
    Аналитическое дифференцирование полиномов, тригонометрии, обратных и гиперболических
    функций, корней, экспонент и логарифмов по переменной var.
    """
    cleaned = normalize_expr(expr)
    tree = ast.parse(cleaned, mode="eval")

    def _diff(node):
        if isinstance(node, ast.Constant):
            return ast.Constant(value=0.0)
        if isinstance(node, ast.Name):
            return ast.Constant(value=1.0 if node.id == var else 0.0)
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return ast.UnaryOp(op=ast.USub(), operand=_diff(node.operand))
            if isinstance(node.op, ast.UAdd):
                return _diff(node.operand)
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, (ast.Add, ast.Sub)):
                return ast.BinOp(left=_diff(node.left), op=node.op, right=_diff(node.right))
            if isinstance(node.op, ast.Mult):
                term1 = ast.BinOp(left=_diff(node.left), op=ast.Mult(), right=node.right)
                term2 = ast.BinOp(left=node.left, op=ast.Mult(), right=_diff(node.right))
                return ast.BinOp(left=term1, op=ast.Add(), right=term2)
            if isinstance(node.op, ast.Div):
                u_d = _diff(node.left)
                v_d = _diff(node.right)
                num = ast.BinOp(
                    left=ast.BinOp(left=u_d, op=ast.Mult(), right=node.right),
                    op=ast.Sub(),
                    right=ast.BinOp(left=node.left, op=ast.Mult(), right=v_d),
                )
                den = ast.BinOp(left=node.right, op=ast.Pow(), right=ast.Constant(value=2.0))
                return ast.BinOp(left=num, op=ast.Div(), right=den)
            if isinstance(node.op, ast.Pow):
                # Случай u(t)^n (степенная функция с константным показателем, включая отрицательный)
                n = _const_value(node.right)
                if n is not None:
                    if n == 0.0:
                        return ast.Constant(value=0.0)
                    if n == 1.0:
                        return _diff(node.left)
                    exp_val = int(n - 1) if float(n - 1).is_integer() else (n - 1)
                    n_clean = int(n) if float(n).is_integer() else n
                    base_pow = (
                        node.left
                        if n == 2.0
                        else ast.BinOp(left=node.left, op=ast.Pow(), right=ast.Constant(value=exp_val))
                    )
                    coeff = ast.BinOp(left=ast.Constant(value=n_clean), op=ast.Mult(), right=base_pow)
                    return ast.BinOp(left=coeff, op=ast.Mult(), right=_diff(node.left))
                # Случай a^u(t) (показательная функция с константным основанием)
                a_val = _const_value(node.left)
                if a_val is not None and a_val > 0.0:
                    ln_a = ast.Constant(value=round(math.log(a_val), 6))
                    pow_term = ast.BinOp(left=node, op=ast.Mult(), right=ln_a)
                    return ast.BinOp(left=pow_term, op=ast.Mult(), right=_diff(node.right))

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            arg = node.args[0]
            arg_d = _diff(arg)

            if fn == "sin":
                return ast.BinOp(left=_call_node("cos", arg), op=ast.Mult(), right=arg_d)
            if fn == "cos":
                neg_sin = ast.UnaryOp(op=ast.USub(), operand=_call_node("sin", arg))
                return ast.BinOp(left=neg_sin, op=ast.Mult(), right=arg_d)
            if fn in ("tan", "tg"):
                cos_sq = ast.BinOp(left=_call_node("cos", arg), op=ast.Pow(), right=ast.Constant(value=2))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=cos_sq)
            if fn == "ctg":
                sin_sq = ast.BinOp(left=_call_node("sin", arg), op=ast.Pow(), right=ast.Constant(value=2))
                return ast.UnaryOp(op=ast.USub(), operand=ast.BinOp(left=arg_d, op=ast.Div(), right=sin_sq))
            if fn in ("asin", "arcsin"):
                arg_sq = ast.BinOp(left=arg, op=ast.Pow(), right=ast.Constant(value=2))
                denom = _call_node("sqrt", ast.BinOp(left=ast.Constant(value=1), op=ast.Sub(), right=arg_sq))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=denom)
            if fn in ("acos", "arccos"):
                arg_sq = ast.BinOp(left=arg, op=ast.Pow(), right=ast.Constant(value=2))
                denom = _call_node("sqrt", ast.BinOp(left=ast.Constant(value=1), op=ast.Sub(), right=arg_sq))
                return ast.UnaryOp(op=ast.USub(), operand=ast.BinOp(left=arg_d, op=ast.Div(), right=denom))
            if fn in ("atan", "arctg"):
                arg_sq = ast.BinOp(left=arg, op=ast.Pow(), right=ast.Constant(value=2))
                denom = ast.BinOp(left=ast.Constant(value=1), op=ast.Add(), right=arg_sq)
                return ast.BinOp(left=arg_d, op=ast.Div(), right=denom)
            if fn == "sqrt":
                denom = ast.BinOp(left=ast.Constant(value=2), op=ast.Mult(), right=_call_node("sqrt", arg))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=denom)
            if fn == "exp":
                return ast.BinOp(left=_call_node("exp", arg), op=ast.Mult(), right=arg_d)
            if fn in ("log", "ln"):
                return ast.BinOp(left=arg_d, op=ast.Div(), right=arg)
            if fn == "log10":
                denom = ast.BinOp(left=arg, op=ast.Mult(), right=ast.Constant(value=round(math.log(10.0), 6)))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=denom)
            if fn == "log2":
                denom = ast.BinOp(left=arg, op=ast.Mult(), right=ast.Constant(value=round(math.log(2.0), 6)))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=denom)
            if fn == "sinh":
                return ast.BinOp(left=_call_node("cosh", arg), op=ast.Mult(), right=arg_d)
            if fn == "cosh":
                return ast.BinOp(left=_call_node("sinh", arg), op=ast.Mult(), right=arg_d)
            if fn == "tanh":
                cosh_sq = ast.BinOp(left=_call_node("cosh", arg), op=ast.Pow(), right=ast.Constant(value=2))
                return ast.BinOp(left=arg_d, op=ast.Div(), right=cosh_sq)
            if fn == "abs":
                num = ast.BinOp(left=arg, op=ast.Mult(), right=arg_d)
                return ast.BinOp(left=num, op=ast.Div(), right=_call_node("abs", arg))

        raise ValueError(f"Не удалось продифференцировать выражение '{expr}'")

    diff_tree = ast.Expression(body=_simplify_ast(_diff(tree.body)))
    raw = ast.unparse(diff_tree).replace("**", "^")
    return simplify_polynomial_str(raw, var)


def _simplify_ast(node):
    """Безопасное сворачивание констант, нулей и единиц в AST-дереве."""
    if isinstance(node, ast.BinOp):
        left = _simplify_ast(node.left)
        right = _simplify_ast(node.right)
        if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
            try:
                if isinstance(node.op, ast.Pow) and abs(right.value) > 100:
                    return ast.BinOp(left=left, op=node.op, right=right)
                val = SAFE_OPERATORS[type(node.op)](left.value, right.value)
                if isinstance(val, complex) or not math.isfinite(float(val)):
                    return ast.BinOp(left=left, op=node.op, right=right)
                return ast.Constant(value=int(val) if float(val).is_integer() else val)
            except Exception:
                return ast.BinOp(left=left, op=node.op, right=right)
        if isinstance(node.op, ast.Mult):
            if (isinstance(left, ast.Constant) and left.value == 0) or (
                isinstance(right, ast.Constant) and right.value == 0
            ):
                return ast.Constant(value=0)
            if isinstance(left, ast.Constant) and left.value == 1:
                return right
            if isinstance(right, ast.Constant) and right.value == 1:
                return left
        if isinstance(node.op, ast.Div):
            if isinstance(left, ast.Constant) and left.value == 0:
                return ast.Constant(value=0)
            if isinstance(right, ast.Constant) and right.value == 1:
                return left
        if isinstance(node.op, ast.Pow):
            if isinstance(right, ast.Constant) and right.value == 1:
                return left
            if isinstance(right, ast.Constant) and right.value == 0:
                return ast.Constant(value=1)
        if isinstance(node.op, ast.Add):
            if isinstance(left, ast.Constant) and left.value == 0:
                return right
            if isinstance(right, ast.Constant) and right.value == 0:
                return left
        if isinstance(node.op, ast.Sub):
            if isinstance(right, ast.Constant) and right.value == 0:
                return left
            if isinstance(left, ast.Constant) and left.value == 0:
                return _simplify_ast(ast.UnaryOp(op=ast.USub(), operand=right))
        return ast.BinOp(left=left, op=node.op, right=right)
    if isinstance(node, ast.UnaryOp):
        op_node = _simplify_ast(node.operand)
        if isinstance(op_node, ast.Constant):
            if isinstance(node.op, ast.USub):
                return ast.Constant(value=-op_node.value)
            if isinstance(node.op, ast.UAdd):
                return op_node
        if isinstance(node.op, ast.USub) and isinstance(op_node, ast.UnaryOp) and isinstance(op_node.op, ast.USub):
            return op_node.operand
        return ast.UnaryOp(op=node.op, operand=op_node)
    return node


def simplify_polynomial_str(
    expr: str,
    var: str = "t",
    mode: ConstantMode = DEFAULT_MODE,
) -> str:
    """
    Приводит полиномиальные выражения до 4-й степени вида '20 + 2*2*t + 3*3*t^2' к '20 + 4*t + 9*t^2'.
    Для тригонометрических, показательных или дробных функций возвращает аккуратное AST-выражение.
    """
    if any(marker in expr for marker in _NON_POLY_MARKERS):
        return expr
    try:
        pts = [0.0, 1.0, 2.0, 3.0, 4.0]
        vals = [eval_ast(expr, {var: p}, mode=mode) for p in pts]
        coeffs = [
            vals[0],
            (-25 * vals[0] + 48 * vals[1] - 36 * vals[2] + 16 * vals[3] - 3 * vals[4]) / 12.0,
            (35 * vals[0] - 104 * vals[1] + 114 * vals[2] - 56 * vals[3] + 11 * vals[4]) / 24.0,
            (-5 * vals[0] + 18 * vals[1] - 24 * vals[2] + 14 * vals[3] - 3 * vals[4]) / 12.0,
            (vals[0] - 4 * vals[1] + 6 * vals[2] - 4 * vals[3] + vals[4]) / 24.0,
        ]
        test_v = 1.5
        poly_val = sum(coeffs[i] * (test_v ** i) for i in range(5))
        if abs(poly_val - eval_ast(expr, {var: test_v}, mode=mode)) > 1e-6:
            return expr

        terms = []
        for deg, c in enumerate(coeffs):
            if abs(c) < 1e-9:
                continue
            c_clean = int(round(c)) if abs(c - round(c)) < 1e-7 else round(c, 6)
            if deg == 0:
                terms.append(f"{c_clean}")
            elif deg == 1:
                if c_clean == 1:
                    terms.append(f"{var}")
                elif c_clean == -1:
                    terms.append(f"-{var}")
                else:
                    terms.append(f"{c_clean}*{var}")
            else:
                if c_clean == 1:
                    terms.append(f"{var}^{deg}")
                elif c_clean == -1:
                    terms.append(f"-{var}^{deg}")
                else:
                    terms.append(f"{c_clean}*{var}^{deg}")
        if not terms:
            return "0"
        res = terms[0]
        for term in terms[1:]:
            if term.startswith("-"):
                res += f" - {term[1:]}"
            else:
                res += f" + {term}"
        return res
    except Exception:
        return expr


def scale_function_str(
    expr: str,
    factor: float,
    var: str = "t",
    mode: ConstantMode = DEFAULT_MODE,
) -> str:
    """Умножает аналитическую функцию на скаляр (например, F(t) = m * a(t))."""
    f_clean = int(round(factor)) if abs(factor - round(factor)) < 1e-7 else factor
    scaled_raw = f"({f_clean}) * ({expr})"
    return simplify_polynomial_str(scaled_raw, var, mode=mode)


def definite_integral(
    expr: str,
    t_start: float,
    t_end: float,
    steps: int = 200,
    var: str = "t",
    mode: ConstantMode = DEFAULT_MODE,
) -> float:
    """Численное интегрирование методом Симпсона по произвольной переменной var (по умолчанию 't')."""
    normalize_expr(expr)
    if math.isclose(t_start, t_end):
        return 0.0
    if steps < 2:
        steps = 2
    if steps % 2 != 0:
        steps += 1
    h = (t_end - t_start) / steps
    total = eval_ast(expr, {var: t_start}, mode=mode) + eval_ast(expr, {var: t_end}, mode=mode)
    for i in range(1, steps):
        x_val = t_start + i * h
        weight = 4.0 if i % 2 == 1 else 2.0
        total += weight * eval_ast(expr, {var: x_val}, mode=mode)
    result = total * h / 3.0
    if not math.isfinite(result):
        raise ValueError(f"Математическая ошибка: интеграл выражения '{expr}' расходится")
    return result


# --- РЕШАТЕЛЬ ЛИНЕЙНЫХ СИСТЕМ 2x2 И НЕЯВНЫХ УРАВНЕНИЙ ---

def solve_linear_2x2(
    a1: float, b1: float, c1: float,
    a2: float, b2: float, c2: float,
) -> tuple[float, float]:
    """
    Решает систему линейных уравнений методом Крамера с относительным порогом:
    a1*x + b1*y = c1
    a2*x + b2*y = c2
    """
    det = a1 * b2 - a2 * b1
    scale = max(abs(a1), abs(b1), abs(a2), abs(b2), 1.0)
    if abs(det) < 1e-12 * (scale ** 2):
        raise ValueError("Система уравнений вырождена (определитель равен 0)")
    x = (c1 * b2 - c2 * b1) / det
    y = (a1 * c2 - a2 * c1) / det
    return x, y


# Величины, которые физически строго больше 0
STRICTLY_POSITIVE_VARS: set[Variable] = {
    Variable.MASS,
    Variable.MASS_1,
    Variable.MASS_2,
    Variable.MASS_ROD,
    Variable.RADIUS,
    Variable.WIRE_LENGTH,
    Variable.PERIOD,
    Variable.THOMSON_PERIOD,
    Variable.SPRING_K,
    Variable.DENSITY,
    Variable.VOLUME,
    Variable.AREA,
    Variable.SPECIFIC_HEAT,
    Variable.TEMP,
    Variable.LATENT_MELT,
    Variable.LATENT_VAP,
    Variable.MOLAR_MASS,
    Variable.RESISTANCE,
    Variable.CAPACITANCE,
    Variable.INDUCTANCE,
    Variable.WAVELENGTH,
    Variable.FREQ_LIGHT,
    Variable.PHOTON_ENERGY,
    # МКТ и термодинамика (новые величины)
    Variable.CONCENTRATION,
    Variable.MOLECULE_MASS,
    Variable.V_RMS,
    Variable.E_K_AVG,
    Variable.DEGREES_OF_FREEDOM,
    Variable.ADIABATIC_INDEX,
    Variable.C_V,
    Variable.C_P,
    Variable.C_V_MOLAR,
    Variable.C_P_MOLAR,
    Variable.PRESSURE_1,
    Variable.PRESSURE_2,
    Variable.VOLUME_1,
    Variable.VOLUME_2,
    Variable.TEMP_1,
    Variable.TEMP_2,
}

# Величины, которые физически >= 0
# (проекции v, v0, a, S, F, работа, теплота, заряд и delta_T могут быть < 0)
NON_NEGATIVE_VARS: set[Variable] = STRICTLY_POSITIVE_VARS | {
    Variable.TIME,
    Variable.TIME_START,
    Variable.TIME_END,
    Variable.HEIGHT,
    Variable.VELOCITY_MAX,
    Variable.OMEGA,
    Variable.FREQUENCY_ROT,
    Variable.FRICTION_COEFF,
    Variable.PRESSURE,
    Variable.KINETIC_ENERGY,
    Variable.EFFICIENCY,
    Variable.AMOUNT_SUBSTANCE,
    Variable.WORK_FUNCTION,
    Variable.PARTICLES_COUNT,
    Variable.DECAY_CONSTANT,
    Variable.ACTIVITY,
}


@dataclass(frozen=True)
class ImplicitSolveResult:
    value: float
    all_roots: tuple[float, ...]
    warning: str | None = None


def solve_implicit_detailed(
    calc_func: Callable[[Dict[Variable, Any]], float],
    known_vars: Dict[Variable, Any],
    target_var: Variable,
    expected_result: float,
) -> ImplicitSolveResult:
    """
    Выражает неизвестную переменную target_var из формулы calc_func.
    Сначала пробует аналитическое решение (линейное / квадратное уравнение),
    при двух положительных корнях возвращает предупреждение, затем подключает метод Ньютона.
    """
    must_be_strictly_positive = target_var in STRICTLY_POSITIVE_VARS
    must_be_non_negative = target_var in NON_NEGATIVE_VARS

    def f(x: float) -> float:
        test_env = dict(known_vars)
        test_env[target_var] = x
        return float(calc_func(test_env)) - expected_result

    # Масштаб допуска с учётом микро- и квантовых порядков (10^-34 .. 10^15)
    res_tol = 1e-11 * abs(expected_result) if abs(expected_result) > 0.0 else 1e-12
    verify_tol = max(1e-8 * abs(expected_result), 1e-26) if abs(expected_result) > 0.0 else 1e-9

    # 1. Проверка на чистый ноль (только если величина может равняться нулю)
    if not must_be_strictly_positive:
        try:
            val_at_zero = f(0.0)
            if math.isfinite(val_at_zero) and abs(val_at_zero) <= res_tol:
                return ImplicitSolveResult(value=0.0, all_roots=(0.0,))
        except Exception:
            pass

    # 2. Аналитический решатель для линейных и квадратных уравнений: A*x^2 + B*x + C = 0
    try:
        y0 = f(0.0)
        y1 = f(1.0)
        y2 = f(2.0)
        y3 = f(3.0)
        if all(math.isfinite(v) for v in (y0, y1, y2, y3)):
            d3 = y3 - 3.0 * y2 + 3.0 * y1 - y0
            scale_poly = max(abs(y0), abs(y1), abs(y2), abs(y3), abs(expected_result), 1e-30)
            if abs(d3) <= 1e-9 * scale_poly:
                c_coeff = y0
                a_coeff = 0.5 * (y2 - 2.0 * y1 + y0)
                b_coeff = y1 - y0 - a_coeff

                # Проверка в дробной точке x = 0.5 (отсекает корни, синусы и гиперболы)
                y_half_expected = a_coeff * 0.25 + b_coeff * 0.5 + c_coeff
                if abs(f(0.5) - y_half_expected) <= 1e-8 * scale_poly:
                    if abs(a_coeff) <= 1e-12 * scale_poly and abs(b_coeff) > 1e-12 * scale_poly:
                        # Линейное уравнение B*x + C = 0
                        root = -c_coeff / b_coeff
                        if math.isfinite(root) and abs(f(root)) <= verify_tol:
                            if must_be_strictly_positive:
                                if root > 0.0:
                                    return ImplicitSolveResult(value=root, all_roots=(root,))
                            elif must_be_non_negative:
                                if root >= -1e-11:
                                    chosen = 0.0 if abs(root) < 1e-11 and abs(f(0.0)) <= verify_tol else max(0.0, root)
                                    return ImplicitSolveResult(value=chosen, all_roots=(chosen,))
                            else:
                                chosen = 0.0 if abs(root) < 1e-11 and abs(f(0.0)) <= verify_tol else root
                                return ImplicitSolveResult(value=chosen, all_roots=(chosen,))

                    elif abs(a_coeff) > 1e-12 * scale_poly:
                        # Квадратное уравнение A*x^2 + B*x + C = 0
                        disc = b_coeff * b_coeff - 4.0 * a_coeff * c_coeff
                        if disc >= -1e-11 * (scale_poly ** 2):
                            sqrt_d = math.sqrt(max(0.0, disc))
                            r1 = (-b_coeff - sqrt_d) / (2.0 * a_coeff)
                            r2 = (-b_coeff + sqrt_d) / (2.0 * a_coeff)
                            roots = sorted([r1, r2])

                            # Отбираем корни, реально удовлетворяющие f(r) ≈ 0
                            valid_roots = [r for r in roots if math.isfinite(r) and abs(f(r)) <= verify_tol]
                            if valid_roots:
                                if must_be_strictly_positive:
                                    candidates = [r for r in valid_roots if r > 0.0]
                                elif must_be_non_negative:
                                    candidates = [r for r in valid_roots if r >= -1e-11]
                                else:
                                    candidates = valid_roots

                                if candidates:
                                    strict_pos = [
                                        r for r in candidates
                                        if r > 1e-12 * max(1.0, abs(candidates[-1]))
                                    ]
                                    warning = None

                                    if len(strict_pos) == 2 and (
                                        abs(strict_pos[1] - strict_pos[0])
                                        > 1e-7 * max(abs(strict_pos[0]), abs(strict_pos[1]))
                                    ):
                                        chosen = strict_pos[0]
                                        warning = (
                                            f"Уравнение для {target_var.value} имеет два положительных корня "
                                            f"({strict_pos[0]:.6g} и {strict_pos[1]:.6g}); выбран {chosen:.6g}"
                                        )
                                    elif must_be_non_negative:
                                        chosen = strict_pos[0] if strict_pos else max(0.0, candidates[-1])
                                    else:
                                        # Для E_k = m*v^2/2 (корни -v и +v) берём положительный модуль
                                        chosen = strict_pos[-1] if strict_pos else candidates[0]

                                    if not must_be_strictly_positive and abs(chosen) < 1e-11 and abs(f(0.0)) <= verify_tol:
                                        chosen = 0.0
                                    return ImplicitSolveResult(
                                        value=chosen,
                                        all_roots=tuple(valid_roots),
                                        warning=warning,
                                    )
    except Exception:
        pass

    # 3. Запасной численный метод Ньютона (для дробных, тригонометрических, корневых и микромасштабных формул)
    if must_be_non_negative:
        guesses = [1.0, 10.0, 0.1, 100.0, 1e-5, 1e5, 1e-12, 1e12, 1e-20, 1e-30]
    else:
        guesses = [1.0, 10.0, 0.1, -1.0, -10.0, 100.0, 1e-5, 1e5, 1e-15, 1e15]

    for start_x in guesses:
        x = start_x
        for _ in range(80):
            if not math.isfinite(x):
                break
            try:
                y = f(x)
            except Exception:
                break
            if not math.isfinite(y):
                break

            tol = max(1e-12 * abs(expected_result), 1e-35) if abs(expected_result) > 0.0 else 1e-12
            if abs(y) <= tol:
                if must_be_strictly_positive and x <= 0.0:
                    try:
                        if x != 0.0 and abs(f(abs(x))) <= tol:
                            return ImplicitSolveResult(value=abs(x), all_roots=(abs(x),))
                    except Exception:
                        pass
                    break
                if must_be_non_negative and x < 0.0:
                    try:
                        if abs(f(abs(x))) <= tol:
                            return ImplicitSolveResult(value=abs(x), all_roots=(abs(x),))
                    except Exception:
                        pass
                    break
                if not must_be_strictly_positive and abs(x) < 1e-11 and abs(expected_result) >= 1.0:
                    try:
                        if abs(f(0.0)) <= verify_tol:
                            return ImplicitSolveResult(value=0.0, all_roots=(0.0,))
                    except Exception:
                        pass
                return ImplicitSolveResult(value=x, all_roots=(x,))

            h = max(abs(x) * 1e-7, 1e-18)
            try:
                y_plus = f(x + h)
                df = (y_plus - y) / h
            except Exception:
                break

            if not math.isfinite(df) or abs(df) == 0.0:
                break

            x_next = x - y / df
            if not math.isfinite(x_next):
                break

            if must_be_strictly_positive and x_next <= 0.0:
                x_next = abs(x) * 0.5 if x > 0.0 else 1e-6
            elif must_be_non_negative and x_next < 0.0:
                x_next = abs(x) * 0.5 if x > 0.0 else 0.1

            if abs(x_next - x) <= max(1e-12 * abs(x), 1e-35):
                try:
                    if abs(f(x_next)) <= verify_tol:
                        if must_be_strictly_positive and x_next <= 0.0:
                            break
                        final_x = max(0.0, x_next) if must_be_non_negative else x_next
                        return ImplicitSolveResult(value=final_x, all_roots=(final_x,))
                except Exception:
                    pass
                break
            x = x_next

    raise ValueError(f"Не удалось численно выразить {target_var.value} (возможно, нет физического корня)")


def solve_implicit_for_var(
    calc_func: Callable[[Dict[Variable, Any]], float],
    known_vars: Dict[Variable, Any],
    target_var: Variable,
    expected_result: float,
) -> float:
    """Совместимая обёртка: возвращает только итоговое число (float)."""
    return solve_implicit_detailed(
        calc_func=calc_func,
        known_vars=known_vars,
        target_var=target_var,
        expected_result=expected_result,
    ).value
