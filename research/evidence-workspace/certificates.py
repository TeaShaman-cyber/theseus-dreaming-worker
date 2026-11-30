"""Finite conditional decision certificates; not source truth or authority."""
import itertools
from collections.abc import Mapping

import duckdb

STATES = ("T", "F", "U")
MAX_ATOMS = 6
MAX_TERMS = 64
SQL = """
WITH terms AS (
    SELECT v.valuation, m.term,
        CASE WHEN bool_or(v.state='F') THEN 'F'
             WHEN bool_and(v.state='T') THEN 'T' ELSE 'U' END AS state
    FROM values_table v JOIN membership m USING(atom)
    GROUP BY v.valuation,m.term
), decisions AS (
    SELECT valuation,
        CASE WHEN bool_or(state='T') THEN 'ALLOW'
             WHEN bool_and(state='F') THEN 'DENIED' ELSE 'DEFER' END AS decision
    FROM terms GROUP BY valuation
)
SELECT p.partial, list(DISTINCT d.decision ORDER BY d.decision)
FROM projections p JOIN decisions d USING(valuation)
GROUP BY p.partial
"""


def normalize(terms):
    if not isinstance(terms, (list, tuple)) or not 1 <= len(terms) <= MAX_TERMS:
        raise ValueError("term bound")
    for group in terms:
        if not isinstance(group, (list, tuple)) or not group:
            raise ValueError("empty or invalid term")
        if any(type(a) is not str or len(a) != 1 or a not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
               for a in group) or len(set(group)) != len(group):
            raise ValueError("atom identity")
    atoms = tuple(sorted({a for term in terms for a in term}))
    if len(atoms) > MAX_ATOMS:
        raise ValueError("atom bound")
    return tuple(tuple(sorted(term)) for term in terms), atoms


def state_key(atoms, known):
    if not isinstance(known, Mapping) or any(
        a not in atoms or type(s) is not str or s not in STATES for a,s in known.items()
    ):
        raise ValueError("invalid known state")
    return "".join(known.get(a, "-") for a in atoms)


def minimal(candidates):
    result = []
    for group in sorted(set(candidates), key=lambda s:(len(s),tuple(sorted(s)))):
        if not any(set(previous) <= group for previous in result):
            result.append(tuple(sorted(group)))
    return result


def hitting(groups):
    """Enumerate minimal hitting sets of nonempty candidate groups."""
    result = {frozenset()}
    for group in groups:
        result = {frozenset(s) for s in minimal(
            {old | {a} for old in result for a in group}
        )}
    return result


def analytical(terms, known):
    """Independent DNF certificate construction, not completion enumeration."""
    terms, atoms = normalize(terms)
    state_key(atoms, known)
    if set(known) != set(atoms):
        raise ValueError("full valuation required")
    groups = [frozenset(term) for term in terms]
    true_terms = [term for term in groups if all(known[a] == "T" for a in term)]
    if true_terms:
        return minimal(true_terms)
    false_atoms = [{a for a in term if known[a] == "F"} for term in groups]
    if all(false_atoms):
        return minimal(hitting(false_atoms))
    # DEFER requires both ruling out ALLOW and witnessing a nonfalse term.
    nontrue = [{a for a in term if known[a] != "T"} for term in groups]
    live = [term for term, false in zip(groups,false_atoms,strict=True) if not false]
    return minimal({term | cut for term in live for cut in hitting(nontrue)})


class Policy:
    def __init__(self, terms):
        self.terms, self.atoms = normalize(terms)
        if duckdb.__version__ != "1.4.3":
            raise ValueError("engine identity")
        n = len(self.atoms)
        with duckdb.connect(":memory:",config={"enable_external_access":"false","threads":1}) as db:
            db.execute("""CREATE TABLE membership(term INTEGER,atom VARCHAR);
                CREATE TABLE values_table(valuation VARCHAR,atom VARCHAR,state VARCHAR);
                CREATE TABLE projections(valuation VARCHAR,partial VARCHAR)""")
            db.executemany("INSERT INTO membership VALUES (?,?)",[
                (i,a) for i,term in enumerate(self.terms) for a in term])
            full = list(itertools.product(STATES,repeat=n))
            db.executemany("INSERT INTO values_table VALUES (?,?,?)",[
                ("".join(v),a,s) for v in full for a,s in zip(self.atoms,v,strict=True)])
            db.executemany("INSERT INTO projections VALUES (?,?)",[
                ("".join(v),"".join(s if mask & (1<<i) else "-" for i,s in enumerate(v)))
                for v in full for mask in range(1<<n)])
            self._possible = {key:frozenset(v) for key,v in db.execute(SQL).fetchall()}
        if len(self._possible) != 4**n:
            raise ValueError("incomplete projection table")

    def __enter__(self):
        return self

    def __exit__(self,*_):
        pass

    def possible(self, known):
        return self._possible[state_key(self.atoms,known)]

    def certificates(self, known):
        key = state_key(self.atoms,known)
        if "-" in key:
            raise ValueError("full valuation required")
        sufficient = []
        for mask in range(1<<len(self.atoms)):
            partial = "".join(s if mask & (1<<i) else "-" for i,s in enumerate(key))
            if len(self._possible[partial]) == 1:
                sufficient.append(frozenset(a for a,s in zip(self.atoms,partial,strict=True) if s!="-"))
        return minimal(sufficient)
