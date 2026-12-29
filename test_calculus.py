"""Analytical references for calculus and the end-to-end solver."""
import math
import unittest
from math_engine import eval_ast, definite_integral, symbolic_derivative_str, solve_linear_2x2
from solver import solve_and_calculate


class Calculus(unittest.TestCase):
    def test_power_rule(self):
        v = symbolic_derivative_str("3*t^2 - 5*t + 2")
        a = symbolic_derivative_str(v)
        for t in (0, 2, 3, 10):
            self.assertEqual(eval_ast(v, {"t":t}), 6*t-5)
            self.assertEqual(eval_ast(a, {"t":t}), 6)

    def test_chain_rule(self):
        for expr, t, ref in [
            ("sin(2t)", 0, 2), ("2log2(t)", 2, 1/math.log(2)),
            ("exp(-t)", 1, -1/math.e), ("t^-2", 2, -.25),
            ("1.00000001^t", 0, math.log(1.00000001)),
            ("t/(t+1)", 2, 1/9), ("sqrt(t)", 4, .25),
            ("1e-20*t^7", 10, 7e-14), ("sin(t)^2", .5, math.sin(1)),
        ]:
            with self.subTest(expr=expr):
                actual = eval_ast(symbolic_derivative_str(expr), {"t":t})
                self.assertTrue(math.isclose(actual, ref, rel_tol=1e-12), (actual,ref))

    def test_integrals(self):
        for expr, start, end, var, expected in [
            ("4*x+1",0,2,"x",10), ("200*x",0,.1,"x",1),
            ("3*t^2+2*t",1,3,"t",34), ("3*t^2+2*t",3,1,"t",-34),
            ("sin(t)",0,math.pi,"t",2), ("1e-16*t",0,2,"t",2e-16),
            ("cos(400*pi*t)",0,1,"t",0),
        ]:
            with self.subTest(expr=expr):
                value = definite_integral(expr, start, end, var=var)
                self.assertTrue(math.isclose(value, expected, rel_tol=1e-8,
                                             abs_tol=1e-12 if expected == 0 else 0), value)

    def test_end_to_end(self):
        for given, target, expected in [
            ({"x(t)":"3*t^2-5*t+2 м","t":3,"m":2},"p",26),
            ({"F(x)":"4*x+1 Н","x1":"0 м","x2":"2 м"},"A",10),
            ({"i(t)":"3*t^2+2*t А","t1":"1 с","t2":"3 с"},"q",34),
            ({"v(t)":"2*t см/с","t":4},"v",.08),
            ({"x(t)":"t^3","t":2,"m":2},"F",24),
            ({"a(t)":"2*t","t_start":1,"t_end":3,"v0":5},"v",13),
            ({"x(t)":"3*t^2","t_start":1,"t_end":3},"v",18),
            ({"F(t)":"3*t Н","t":2},"F",6),
        ]:
            with self.subTest(given=given):
                response=solve_and_calculate(given,target)
                self.assertIsNone(response["error"])
                self.assertTrue(math.isclose(response["result"],expected,rel_tol=1e-9))

    def test_undefined(self):
        for expr, t in [("log(t)",0),("ln(t-3)",2),("1/t",0),("abs(t)",0),
                        ("tan(t)", math.pi/2),("sqrt(t)",0),("unknown*t",2)]:
            with self.subTest(expr=expr):
                self.assertTrue(solve_and_calculate({"x(t)":expr,"t":t},"v")["error"])

    def test_linear_scales(self):
        x,y = solve_linear_2x2(1e-24,0,3e-24,0,1e-24,4e-24)
        self.assertAlmostEqual(x,3)
        self.assertAlmostEqual(y,4)
        with self.assertRaises(ValueError):
            solve_linear_2x2(1,2,3,2,4,5)


if __name__ == "__main__":
    unittest.main()
