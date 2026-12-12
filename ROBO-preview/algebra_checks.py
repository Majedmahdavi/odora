"""Exact symbolic checks of three identities used by the reference model."""

import json
from pathlib import Path

import sympy as s


u = s.Matrix([s.Symbol("u1", real=True), s.Symbol("u2", real=True)])
v = s.Matrix([s.Symbol("v1", real=True), s.Symbol("v2", real=True)])
c = s.Symbol("c", positive=True)
# Squared cosine is invariant under any positive global intensity multiplier.
cosine_squared = u.dot(v)**2 / (u.dot(u) * v.dot(v))
scaled = (c*u).dot(v)**2 / ((c*u).dot(c*u) * v.dot(v))
assert s.simplify(scaled - cosine_squared) == 0
# An observed biological subspace cannot identify additions annihilating it.
H = s.Matrix([[1,0],[0,1],[0,0]])
a,b = s.symbols("a b", real=True)
delta_M = s.Matrix([[0,0,a],[0,0,b]])
assert delta_M * H == s.zeros(2,2)
# Convex combinations of simplex rows retain sum one.
x = s.Symbol("x", nonnegative=True)
p,q = s.symbols("p q", nonnegative=True)
P = s.Matrix([[p,1-p],[q,1-q]])
mixture = s.Matrix([[x,1-x]]) * P
assert s.simplify(sum(mixture) - 1) == 0
checks = [
    {"identity":"positive global scaling preserves squared cosine", "assumptions":"Nonzero real vectors, c > 0"},
    {"identity":"Delta M times H = 0 for an unobserved third biological direction",
     "assumptions":"Explicit rank-two observation subspace in R^3, arbitrary a and b"},
    {"identity":"convex mixtures preserve simplex normalization",
     "assumptions":"0 <= x,p,q <= 1; nonnegativity follows directly from products"},
]
Path(__file__).with_name("algebra-results.json").write_text(json.dumps(
    {"verification":"Exact SymPy identities", "checks":checks,
     "scope":"Symbolic identities and a nonidentifiability witness. Lean compilation remains pending."},indent=2),
     encoding="utf-8")
print("PASS: three exact symbolic checks")
