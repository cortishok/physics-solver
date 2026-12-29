"""Independent references. None means the problem needs clarification."""
import math
import unittest

from solver import solve_and_calculate

CASES = [
    ("velocity", dict(v0=2,a=3,t=4), "v", 14, "м/с"),
    ("uniform", dict(v="72 км/ч",t="2 мин"), "S", 2400, "м"),
    ("uniform_inverse", dict(S="1 км", t=50), "v", 20, "м/с"),
    ("accelerated", dict(v0=4,a=-2,t=3), "S", 3, "м"),
    ("final_velocity", dict(v=8,a=2,t=3), "S", 15, "м"),
    ("accel_given_v", dict(S=15,v=8,t=3), "a", 2, "м/с²"),
    ("initial_velocity", dict(S=15,v=8,t=3), "v0", 2, "м/с"),
    ("time", dict(S=32,v0=0,a=4), "t", 4, "с"),
    ("time_ambiguous", dict(S=15,v0=10,a=-2), "t", None),
    ("time_zero_and_return", dict(S=0,v0=10,a=-2), "t", None),
    ("no_time", dict(S=30,v0=3,a=-2), "t", None),
    ("no_v0", dict(S=9,t=3), "a", None),
    ("no_rest", dict(**{"a(t)":"2"}, t_start=0,t_end=3), "v", None),
    ("newton", dict(m="500 г",a=-4), "F", -2, "Н"),
    ("momentum", dict(m=2,v=-4), "p", -8, "кг·м/с"),
    ("energy", dict(m=2,v=3,h=4), "E_mech", 89, "Дж"),
    ("no_equivalence", dict(m=2,h=4), "E_k", None),
    ("no_work", dict(m=2,v=3), "A", None),
    ("no_heat", dict(A=20), "Q", None),
    ("no_full_energy", dict(m=2,h=4), "E_mech", None),
    ("no_speed", dict(mu=0.4,R_radius=10), "v", None),
    ("speed_limit", dict(mu=0.4,R_radius=10), "v_max", math.sqrt(40), "м/с"),
    ("gravity", dict(m=2,E_p=60,h=3), "g", 10, "м/с²"),
    ("pressure", dict(F="100 Н",S="5 см²"), "P", 200000, "Па"),
    ("area", dict(F=50,P="2 кПа"), "S", .025, "м²"),
    ("rotation", dict(freq_rot="120 об/мин"), "T", .5, "с"),
    ("radius", dict(omega=2,v=10), "R", 5, "м"),
    ("omega", dict(omega="60 об/мин",R_radius=2), "v", 4*math.pi, "м/с"),
    ("incline", dict(m=2,a=1,mu=.2,alpha=30), "F_pull", 12+2*math.sqrt(3), "Н"),
    ("net_force", dict(m=2,a=1,mu=.2,alpha=30), "F", 2, "Н"),
    ("collision", dict(m1=2,m2=3,v1=4,v2=-1), "u", 1, "м/с"),
    ("neutral", dict(I=0,U=0), "R", None),
    ("ohm", dict(R="2 кОм",U="12 В"), "I", .006, "А"),
    ("ohm_pico", dict(R="1 МОм",U="1 мкВ"), "I", 1e-12, "А"),
    ("joule", dict(U=220,R=50,t="10 мин"), "Q", 580800, "Дж"),
    ("heater", dict(U=220,R=50,t="10 мин",eta="80%"), "Q", 464640, "Дж"),
    ("capacitor", dict(C="1 мкФ",L="4 мГн"), "T", 2*math.pi*math.sqrt(4e-9), "с"),
    ("wrong_mass", dict(m="2 с",a=3), "F", None),
    ("wrong_acceleration", dict(m=2,a="3 м/с"), "F", None),
    ("wrong_func", {"v(t)":"2*t кг","t":3}, "v", None),
    ("wrong_constant", dict(g="10 кг",m=1,h=3), "E_p", None),
    ("duplicate", dict(v0=1,v_0=2,t=3,a=2), "v", None),
    ("contradiction", dict(v0=0,v=20,t=3,a=2), "S", None),
    ("bad_ohm", dict(I=2,U=3,R=5), "P_el", None),
    ("negative_energy", dict(E_k="-1 эВ",m=1), "v", None),
    ("celsius", dict(m=2,c=4200,delta_T="3 °C"), "Q", 25200, "Дж"),
    ("n2", dict(m="28 г",V="30 л",v_rms=600), "p", 112000, "Па"),
    ("gas", dict(nu="2 моль",T="27 °C",V="30 л"), "p", 166283.1, "Па"),
    ("internal", dict(i=3,p="1 атм",V="3 л"), "U", 450, "Дж"),
    ("particle_mass", dict(M="O2"), "m0", .032/6e23, "кг"),
    ("micro", dict(E_k_avg=6.21e-21), "T", 300, "К"),
    ("isoT", dict(process="изотерма",nu=2,T=300,V1=10,V2=20), "A", 4986*math.log(2), "Дж"),
    ("isoV", dict(process="изохора",Q=30), "delta_U", 30, "Дж"),
    ("isoP", dict(process="изобара",p1="100 кПа",V1="1 л",V2="4 л"), "A", 300, "Дж"),
    ("adiabatic", dict(process="адиабатный",delta_U=-42), "A", 42, "Дж"),
    ("bad_process", dict(process="изохора",V1=2,V2=3), "A", None),
    ("bad_isoT", dict(process="изотерма",T1=300,T2=320), "delta_U", None),
    ("bad_adiabatic", dict(process="адиабатный",Q=7,A=2), "delta_U", None),
    ("photon", dict(lambda_wave="400 нм",A_vyh="2 эВ"), "U_stop", 1.09375, "В"),
    ("no_photo", dict(lambda_wave="800 нм",A_vyh="2 эВ"), "U_stop", None),
    ("threshold", dict(E_ph="2 эВ",A_vyh="2 эВ"), "U_stop", 0, "В"),
    ("photon_inverse", dict(E_ph="2 эВ"), "nu_freq", 3.2e-19/6.6e-34, "Гц"),
    ("photo_inverse", dict(U_stop="1 В",A_vyh="2 эВ"), "E_ph", 4.8e-19, "Дж"),
    ("planck", dict(E_ph=3.3e-19,nu_freq=5e14), "h_planck", 6.6e-34, "Дж·с"),
    ("decay", dict(N_particles=1e12,lambda_decay=1e-8), "A_act", 10000, "Бк"),
    ("derivative", {"x(t)":"3*t^2-5*t+2 м","t":3,"m":2}, "p", 26, "кг·м/с"),
    ("micro_derivative", {"x(t)":"1e-12*t^2 м","t":3}, "v", 6e-12, "м/с"),
    ("log", {"x(t)":"log10(t)","t":2}, "v", 1/(2*math.log(10)), "м/с"),
    ("exact", {"x(t)":"g*t^2/2","t":2}, "v", 19.62, "м/с", "exact"),
    ("custom", {"x(t)":"g*t^2/2","g":1.62,"t":2}, "v", 3.24, "м/с"),
    ("typo", {"x(t)":"z*t+8","t":2}, "a", None),
    ("integral", {"v(t)":"3*t^2+2*t","t_start":1,"t_end":3}, "S", 34, "м"),
    ("long_time", {"v(t)":"3","t_start":1e10,"t_end":1e10+1}, "S", 3, "м"),
    ("nonuniform", {"v(t)":"t^2","t":3,"v0":0}, "S", 9, "м"),
    ("function_speed", {"x(t)":"t^3","t":2,"v0":0}, "v", 12, "м/с"),
]


def evaluate(name, given, target, expected, unit="", mode="ege"):
    result = solve_and_calculate(given, target, mode=mode)
    if result.get("error"):
        return ("rejected" if expected is None else "missing"), result["error"].splitlines()[0]
    if expected is None:
        return "unsafe", result["final_answer_str"]
    if result["unit"] != unit or not math.isclose(result["result"], expected, rel_tol=1e-9):
        return "wrong", result["final_answer_str"]
    return "correct", result["final_answer_str"]


class ReferenceCases(unittest.TestCase):
    pass


def check(case):
    def test(self):
        status, detail = evaluate(*case)
        self.assertIn(status, ("correct", "rejected"), (case, detail))
    return test


for case in CASES:
    setattr(ReferenceCases, "test_" + case[0], check(case))

if __name__ == "__main__":
    unittest.main()
