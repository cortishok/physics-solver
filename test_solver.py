"""End-to-end families plus isolated inverse consistency checks."""
import itertools
import math
import random
import unittest

from math_engine import solve_implicit_detailed
from physics_formulas import FORMULAS_LIST
from solver import solve_and_calculate
from variables import Variable as V, VARIABLE_UNITS


class Solver(unittest.TestCase):
    def verify(self, data, required, targets):
        given = {key: data[key] for key in required}
        for target in sorted(targets):
            with self.subTest(given=given, target=target):
                response = solve_and_calculate(given, target)
                self.assertIsNone(response["error"])
                self.assertTrue(math.isclose(response["result"], data[target],rel_tol=1e-7),response)

    def test_mechanics(self):
        rng = random.Random(450)
        for _ in range(8):
            m,a,v0,t = [rng.uniform(1,10) for _ in range(4)]
            v = v0+a*t
            d = dict(m=m,v0=v0,v=v,t=t,a=a,S=(v+v0)*t/2,F=m*a,p=m*v,
                     E_k=.5*m*v*v,A=.5*m*(v*v-v0*v0))
            for combo in itertools.combinations(["v0","v","t","a","S"],3):
                targets = set(d) - {"m",*combo}
                if combo == ("v","a","S"):
                    # Either sign of the initial velocity fits these measurements.
                    targets.remove("t")
                    targets.remove("v0")
                    for target in ("t","v0"):
                        res = solve_and_calculate({k:d[k] for k in combo},target)
                        self.assertTrue(res.get("error") or res.get("warnings"), res)
                self.verify(d,("m",*combo),targets)

    def test_electric(self):
        rng = random.Random(817)
        for _ in range(8):
            U,R,t = [rng.uniform(1,100) for _ in range(3)]
            d = dict(U=U,I=U/R,R=R,P_el=U**2/R,t=t,Q_joule=t*U**2/R,q=U*t/R)
            for combo in itertools.combinations(["U","I","R","P_el"],2):
                targets = set(d) - {*combo,"t"}
                if combo == ("R","P_el"):
                    targets.remove("q")
                    self.assertTrue(solve_and_calculate({"R":R,"P_el":U**2/R,"t":t},"q")["error"])
                self.verify(d,(*combo,"t"),targets)

    def test_gas(self):
        rng = random.Random(83)
        for _ in range(15):
            n,T,volume = rng.uniform(.1,10),rng.uniform(150,550),rng.uniform(.001,1)
            data = dict(nu_mol=n,T=T,V=volume,P_press=n*8.31*T/volume)
            for target in data:
                self.verify(data,set(data)-{target},[target])

    def test_contract(self):
        self.assertEqual(len(FORMULAS_LIST), len({f.id for f in FORMULAS_LIST}))
        self.assertEqual(set(VARIABLE_UNITS), set(V))
        for f in FORMULAS_LIST:
            self.assertNotIn(f.result_variable, f.requires)
            self.assertEqual(len(f.requires),len(set(f.requires)))

    def test_inverses(self):
        # Checks algebra only. The forward law here is NOT an independent oracle.
        rng = random.Random(339)
        for f in FORMULAS_LIST:
            if f.section == "calculus" or f.forward_only or f.is_bridge:
                continue
            for _ in range(3):
                data = {x:rng.uniform(1,6) for x in f.requires}
                special = {V.EFFICIENCY:.23,V.FRICTION_COEFF:.23,V.ANGLE:42,
                           V.WORK_FUNCTION:.5,V.HEAT_HOT:20}
                data.update({x:special[x] for x in data if x in special})
                y = f.calc(data)
                for x in f.requires:
                    with self.subTest(formula=f.id, unknown=x):
                        rest = {k:v for k,v in data.items() if k != x}
                        actual = solve_implicit_detailed(f.calc,rest,x,y)
                        self.assertTrue(math.isclose(actual.value,data[x],rel_tol=1e-7),actual)

    def test_underdetermined_or_invalid(self):
        for given,target in [
            ({"m":1,"V":2},"F_arch"), ({"m":1,"v":1},"U_stop"),
            ({"Q":1,"E_ph":1e-19},"nu_mol"), ({"m":1,"v":1},"h"),
            ({"m":1,"a":2,"t":3},"v"), ({"P_press":1,"delta_V":2},"A"),
            ({"m":1,"a":"1e309"},"F"), ({"F":0,"a":0},"m"),
            ({"m":1,"a":2,"F":3},"F"), ({"t":1,"v":-3e9},"S"),
            ({"v":"3 м/с","t":"4 кг"},"S"), ({"m":1,"v":2,"E_k":3},"p"),
            ({"V":1,"T":300,"nu_mol":2,"P_press":10},"U"),
        ]:
            with self.subTest(given=given,target=target):
                self.assertTrue(solve_and_calculate(given,target)["error"])

    def test_follow_up(self):
        for given,target,expected in [
            ({"m":2,"v0":2,"a":1,"t":4},"E_k",36),
            ({"m":2,"h":10,"E_p":32.4},"g",1.62),
            ({"U":10,"t":2,"R":5},"A",40),
            ({"m":2,"v0":3,"v":1},"A",-8),
            ({"N_norm":10,"m":2},"alpha",60),
            ({"process":"изохора","T1":300,"T2":400,"V1":1},"V2",1),
            ({"process":"изотерма","T1":300},"delta_T",0),
            ({"process":"изобара","p2":"3 атм"},"p1",300000),
            ({"v0":10,"v":6,"a":-2,"S":16},"t",2),
            ({"E_ph":"2 эВ","E_k":"0.75 эВ"},"A_vyh",2e-19),
        ]:
            with self.subTest(given=given,target=target):
                r=solve_and_calculate(given,target)
                self.assertIsNone(r["error"])
                self.assertTrue(math.isclose(r["result"],expected,rel_tol=1e-9),r)
        self.assertTrue(solve_and_calculate({"U":10,"t":2,"R":5},"eta")["error"])
        self.assertTrue(solve_and_calculate({"E_k":6,"m":3},"v")["warnings"])
        self.assertTrue(solve_and_calculate({"process":"изохора"},"A",process="изобара")["error"])

    def test_long_chain(self):
        data = {"U":"200 В","R":"100 Ом","t":"5 мин","eta":"70%","m":"500 г",
                "c":"4.2 кДж/(кг·К)","T1":"20 °C"}
        res = solve_and_calculate(data,"T2")
        self.assertIsNone(res["error"])
        self.assertAlmostEqual(res["result"],333.15)
        self.assertEqual(res["final_answer_str"], "333.2 К")
        self.assertGreaterEqual(len(res["steps"]),5)


if __name__ == "__main__":
    unittest.main()
