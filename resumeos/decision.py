"""Preference-based V25 review for assessed roles. All amounts use one currency and period."""
from fractions import Fraction
from .model import fields, require


def number(value):
    require(type(value) in (float, int), "Expected a number.")
    return Fraction(str(value))


def bounds(value, maximum=100):
    pair = value if isinstance(value, list) else [value, value]
    require(len(pair) == 2, "Expected two endpoints.")
    low, high = map(number, pair)
    require(0 <= low <= high and (maximum is None or high <= maximum), "Invalid bounds.")
    return low, high


def decide(item):
    fields(item, "A B C conditions gates pay policy", "Assessment")
    policy = item.get("policy")
    fields(policy, "fit salary offset scale", "Policy")
    floor, main = bounds(policy.get("fit"))
    reserve, standard = bounds(policy.get("salary"), None)
    offset, scale = map(number, (policy.get("offset"), policy.get("scale")))
    require(floor < main and 0 <= offset < reserve < standard and scale > 0, "Invalid policy.")
    gates = item.get("gates")
    names = "employer posting location employment qualifications"
    fields(gates, names, "Gates")
    require(set(gates) == set(names.split()) and all(
        v in ("PASS", "CONDITIONAL", "FAIL") for v in gates.values()), "Incomplete gates.")
    pay = item.get("pay", {})
    fields(pay, "confirmed offer estimate", "Pay")
    amount = pay.get("offer")
    if amount is not None:
        number(amount)
    else:
        amount = pay.get("confirmed")
    salary = bounds(amount, None) if amount is not None else None
    output = {k: [] for k in ("fit", "D", "value", "priority")}
    scores = [bounds(item.get(k)) for k in "ABC"]
    conditions = bounds(item.get("conditions", [0, 100]))
    for i in range(2):
        a, b, c = (s[i] for s in scores)
        s = 100 * i if salary is None else (
            max(0, 100 - scale / (salary[i] - offset)) if salary[i] >= reserve else 0)
        d = (7 * s + 3 * conditions[i]) / Fraction(10)
        fit = (35*a + 25*b) / 60
        value = (15*c + 25*d) / 40
        priority = (35*a + 25*b + 15*c + 25*d) / 100
        require(5*priority == 3*fit + 2*value, "Priority mismatch.")
        for key, result in zip(output, (fit, d, value, priority)):
            output[key].append(result)
    lo, hi = output["fit"]
    if "FAIL" in gates.values() or hi < floor or (salary and salary[1] < reserve):
        decision = "DECLINE"
    elif ("CONDITIONAL" in gates.values() or salary is None or
          any(lo < t <= hi for t in (floor, main)) or
          any(salary[0] < t <= salary[1] for t in (reserve, standard))):
        decision = "CHECK"
    elif lo >= main and salary[0] >= standard:
        decision = "MAIN"
    else:
        decision = "RESERVE"
    return dict(decision=decision, gates=gates,
                **{k: list(map(float, v)) for k, v in output.items()})
