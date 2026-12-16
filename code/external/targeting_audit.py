#!/usr/bin/env python3
"""Audit fixed, equal-sized customer lists for ONE population, cutoff and time split.

Python 3.8+, standard library. Use UTF-8 CSVs with headers:
  customers.csv  customer_id,train_revenue,next_revenue
                 One row per eligible customer, including unselected and zero sales.
                 Give nonnegative sales under ONE fixed definition per period.
                 train_revenue must use only information available at selection.
  lists.csv      method,cancellation,non_product,cap,duplicates,customer_id
                 One row per selected ID in each of 24 scenarios per method.
                 Keep IDs as text. Use consistent labels across all methods.

python targeting_audit.py --customers customers.csv --lists lists.csv --out audit
python targeting_audit.py --self-test

pairs.csv compares lists A and B differing on exactly one rule. For reproducibility,
A's label sorts before B's (case-sensitive strings), regardless of reference choice.
delta_pp = capture(B) - capture(A). Replacements count entrants, not both sides.
gross_next_pp (G) is the next-period revenue share of all entrants AND leavers.
max_share_of_g and offset_fraction are max individual contribution / G and
1 - |delta_pp| / G. Both are blank at G=0. All *_pp and *_pct are on a 0-100
scale (signed for delta). *_fraction, *_of_g and *_recall are fractions.
transition_id groups identical entrant/leaver sets regardless of direction and
unchanged members. It is arbitrary within a run, not a customer ID. A value of
0 means no replacements. transition_count counts all repetitions in this run.

budgets.csv ranks the 60 pairs per method and, if multiple methods, all pairs
together. Each 10% or 20% budget gives uniform fractional credit for boundary
ties. Events have |delta_pp| strictly above 1.0. Undefined ratios are blank.
unique_budgets.csv repeats the check after dropping unchanged lists and
retaining just one copy of each distinct, direction-free membership change
within each scope. Ranking credits can be fractional even without ties if the
budget is not an integer. Empty scopes are omitted. Summed absolute shifts
are descriptive weights over comparisons, not additional money or revenue.
The only ranking inputs are replacements and training-period revenue shares.
These are descriptive checks on dependent comparisons. No fitting, inference,
or intervention effect is implied. Repeat in separate output folders per split.
"""
import argparse
import csv
import itertools
import tempfile
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

RULES = ("cancellation", "non_product", "cap", "duplicates")
CUSTOMERS = ("customer_id", "train_revenue", "next_revenue")
LISTS = ("method", *RULES, "customer_id")
SCORES = ("replacements", "gross_train_pp", "max_train_pp")


def rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        header = reader.fieldnames or []
        if len(header) != len(set(header)) or not set(fields).issubset(header):
            raise ValueError(f"{path}: need unique headers including {', '.join(fields)}")
        for row in reader:
            if None in row or any(not (row[k] or "").strip() for k in fields):
                raise ValueError(f"{path}:{reader.line_num}: missing field or extra columns")
            yield reader.line_num, tuple(row[k].strip() for k in fields)


def money(value):
    try:
        n = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid revenue {value!r}") from exc
    if not n.is_finite() or n < 0:
        raise ValueError(f"Revenue must be finite and nonnegative, got {value!r}")
    return Fraction(n)  # exact arithmetic for ties and the 1 pp threshold


def load(customers, lists):
    train, future = {}, {}
    for line, (uid, h, y) in rows(customers, CUSTOMERS):
        if uid in train:
            raise ValueError(f"{customers}:{line}: duplicate eligible ID {uid!r}")
        try:
            train[uid], future[uid] = money(h), money(y)
        except ValueError as exc:
            raise ValueError(f"{customers}:{line}: {exc}") from exc
    if not any(train.values()) or not any(future.values()):
        raise ValueError("Each period must have a positive population total.")

    groups = defaultdict(lambda: defaultdict(set))
    levels = [set() for _ in RULES]
    for line, (method, *scenario, uid) in rows(lists, LISTS):
        selected = groups[method][tuple(scenario)]
        if uid not in train or uid in selected:
            raise ValueError(f"{lists}:{line}: unknown or repeated selected ID {uid!r}")
        selected.add(uid)
        for level, label in zip(levels, scenario):
            level.add(label)
    if tuple(map(len, levels)) != (3, 2, 2, 2):
        raise ValueError("Expected 3 cancellation levels and 2 levels of each other rule.")
    expected = set(itertools.product(*levels))
    sizes = set()
    for method, scenarios in groups.items():
        if set(scenarios) != expected:
            raise ValueError(f"{method}: missing scenarios {sorted(expected - set(scenarios))}")
        sizes.update(map(len, scenarios.values()))
    if len(sizes) != 1:
        raise ValueError(f"All selected lists must have one size, found {sorted(sizes)}")
    return train, future, groups


def compare(train, future, groups):
    h_total, y_total = sum(train.values()), sum(future.values())
    transitions = {}
    for method in sorted(groups):
        sets = groups[method]
        capture = {s: 100 * sum(future[u] for u in ids) / y_total
                   for s, ids in sets.items()}
        for a, b in itertools.combinations(sorted(sets), 2):
            changed = [k for k, x, y in zip(RULES, a, b) if x != y]
            if len(changed) != 1:
                continue
            enter, leave = sets[b] - sets[a], sets[a] - sets[b]
            moved = enter | leave
            key = frozenset((frozenset(enter), frozenset(leave)))
            tid = transitions.setdefault(key, len(transitions) + 1) if moved else 0
            delta = capture[b] - capture[a]
            gross = sum(future[u] for u in moved)
            peak = max((future[u] for u in moved), default=0)
            yield dict(
                method=method, changed_rule=changed[0],
                **{f"{k}_{tag}": val for tag, scenario in (("a", a), ("b", b))
                   for k, val in zip(RULES, scenario)},
                population=len(train), k=len(sets[a]), replacements=len(enter),
                transition_id=tid, jaccard=Fraction(len(sets[a] & sets[b]), len(sets[a] | sets[b])),
                replaced_pct=Fraction(100 * len(enter), len(sets[a])),
                capture_a_pct=capture[a], capture_b_pct=capture[b],
                delta_pp=delta, abs_delta_pp=abs(delta), event_gt_1pp=int(abs(delta) > 1),
                entrants_next_pp=100 * sum(future[u] for u in enter) / y_total,
                leavers_next_pp=100 * sum(future[u] for u in leave) / y_total,
                gross_next_pp=100 * gross / y_total,
                max_share_of_g=peak / gross if gross else None,
                offset_fraction=1 - abs(delta) * y_total / (100 * gross) if gross else None,
                gross_train_pp=100 * sum(train[u] for u in moved) / h_total,
                max_train_pp=100 * max((train[u] for u in moved), default=0) / h_total,
            )


def budget(data, score, pct):
    slots = Fraction(len(data) * pct, 100)
    scores = [r[score] for r in data]
    cut = sorted(scores, reverse=True)[(slots.numerator - 1) // slots.denominator]
    tied = scores.count(cut)
    weight = Fraction(slots - sum(x > cut for x in scores), tied)
    weights = [weight if x == cut else int(x > cut) for x in scores]
    events = sum(r["event_gt_1pp"] for r in data)
    total = sum(r["abs_delta_pp"] for r in data)
    found = sum(w * r["event_gt_1pp"] for w, r in zip(weights, data))
    covered = sum(w * r["abs_delta_pp"] for w, r in zip(weights, data))
    return dict(score=score, budget_pct=pct, pairs=len(data), slots=slots,
                cutoff_score=cut, cutoff_ties=tied, cutoff_fraction=weight,
                events_gt_1pp=events, credited_events=found,
                event_recall=found / events if events else None,
                sum_abs_delta_pp=total, credited_abs_delta_pp=covered,
                abs_delta_covered_fraction=covered / total if total else None)


def audits(data, unique=False):
    methods = sorted({r["method"] for r in data})
    for method in ([None] if len(methods) > 1 else []) + methods:
        subset = data if method is None else [r for r in data if r["method"] == method]
        if unique:
            subset = list({r["transition_id"]: r for r in subset if r["transition_id"]}.values())
        if not subset:
            continue
        for pct in (10, 20):
            for score in SCORES:
                yield dict(scope="all" if method is None else "method", method=method,
                           **budget(subset, score, pct))


def write(path, data, fields=None):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(data[0]))
        writer.writeheader()
        for row in data:
            writer.writerow({k: format(float(v), ".15g") if isinstance(v, Fraction) else v
                             for k, v in row.items()})


def run(customers, lists, out):
    train, future, groups = load(customers, lists)
    data = list(compare(train, future, groups))
    counts = Counter(r["transition_id"] for r in data)
    for row in data:
        row["transition_count"] = counts[row["transition_id"]]
    summary = list(audits(data))
    unique_summary = list(audits(data, unique=True))
    out.mkdir(parents=True, exist_ok=True)
    files = (out / "pairs.csv", out / "budgets.csv", out / "unique_budgets.csv")
    if any(p.exists() for p in files):
        raise FileExistsError("Use a fresh output directory to preserve previous results.")
    write(files[0], data)
    write(files[1], summary)
    write(files[2], unique_summary, fields=list(summary[0]))
    return data, summary


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        c, s = root / "customers.csv", root / "lists.csv"
        write(c, [dict(zip(CUSTOMERS, r)) for r in
                  [("01", 1, 10), ("1", 3, 30), ("x", 6, 60)]])
        roster = []
        for method, *scenario in itertools.product("ABCDE", "abc", "01", "01", "01"):
            for uid in ("x", "01" if scenario[2] == "0" else "1"):
                roster.append(dict(zip(LISTS, [method, *scenario, uid])))
        write(s, roster)
        pairs, scores = run(c, s, root / "audit")
        assert len(pairs) == 300 and len(scores) == 36
        moved = [r for r in pairs if r["replacements"]]
        assert len(moved) == 60 and all(r["changed_rule"] == "cap" for r in moved)
        r = moved[0]
        assert (r["delta_pp"], r["gross_next_pp"], r["max_train_pp"]) == (20, 40, 30)
        assert r["max_share_of_g"] == Fraction(3, 4) and r["offset_fraction"] == Fraction(1, 2)
        assert all(r["max_share_of_g"] is None for r in pairs if not r["replacements"])
        assert r["transition_count"] == 60 and r["jaccard"] == Fraction(1, 3)
        unique = list(audits(pairs, unique=True))
        assert unique[0]["pairs"] == 1 and unique[0]["event_recall"] == Fraction(1, 10)
        assert scores[0]["event_recall"] == Fraction(1, 2)
        assert scores[3]["abs_delta_covered_fraction"] == 1
        assert all((root / "audit" / name).stat().st_size for name in ("pairs.csv", "budgets.csv", "unique_budgets.csv"))
        incomplete = root / "incomplete.csv"
        write(incomplete, roster[:-2])
        try:
            load(c, incomplete)
        except ValueError as exc:
            assert "missing scenarios" in str(exc)
        else:
            raise AssertionError("Missing scenario was not caught")
    print("Self-test passed using only synthetic transactions and temporary files.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--customers", type=Path)
    p.add_argument("--lists", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not all((args.customers, args.lists, args.out)):
        p.error("--customers, --lists and --out are required")
    try:
        pairs, _ = run(args.customers, args.lists, args.out)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    print(f"Wrote {len(pairs)} one-rule comparisons and audit budgets to {args.out}")


if __name__ == "__main__":
    main()
