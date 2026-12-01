"""Fail-closed comparison of explicitly compatible numeric benchmark cases."""

from performance_evaluator import finite_nonnegative


def compare_cases(baseline, candidate):
    """Tolerance is max(absolute_tolerance, abs(baseline) * relative_tolerance).

    Both sides must declare identical protocol, unit, direction and tolerances.
    Missing cases/metadata block passing; nonfinite or boolean numbers are errors.
    Protocol identifiers attest compatibility; this function cannot verify the experiment.
    """

    def index(cases):
        if not isinstance(cases, list) or len(cases) > 1000:
            raise ValueError("Expected at most 1000 benchmark cases")
        result = {}
        for case in cases:
            if (
                not isinstance(case, dict)
                or not isinstance(case.get("name"), str)
                or not case["name"]
            ):
                raise ValueError("Each case needs a name")
            if case["name"] in result:
                raise ValueError("Duplicate benchmark case")
            for key in ("value", "absolute_tolerance", "relative_tolerance"):
                if key in case:
                    if type(case[key]) not in (int, float):
                        raise ValueError("Nonnumeric benchmark value")
                    finite_nonnegative(abs(case[key]) if key == "value" else case[key])
            result[case["name"]] = case
        return result

    old, new = index(baseline), index(candidate)
    results = []
    required = (
        "value",
        "protocol",
        "unit",
        "direction",
        "absolute_tolerance",
        "relative_tolerance",
    )
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        row = {"name": name, "status": "missing_data", "passed": False}
        if a is not None and b is not None and all(k in a and k in b for k in required):
            metadata = ("protocol", "unit", "direction", "absolute_tolerance", "relative_tolerance")
            tolerance = max(
                finite_nonnegative(a["absolute_tolerance"]),
                abs(a["value"]) * finite_nonnegative(a["relative_tolerance"]),
            )
            for key in ("absolute_tolerance", "relative_tolerance"):
                finite_nonnegative(b[key])
            compatible = all(a[k] == b[k] for k in metadata) and a["direction"] in (
                "higher",
                "lower",
            )
            compatible &= all(
                isinstance(a[k], str) and bool(a[k].strip()) for k in ("protocol", "unit")
            )
            if compatible:
                deterioration = (a["value"] - b["value"]) * (
                    1 if a["direction"] == "higher" else -1
                )
                threshold = a["value"] + tolerance * (1 if a["direction"] == "lower" else -1)
                for number in (tolerance, deterioration, threshold):
                    finite_nonnegative(abs(number))
                passed = (
                    b["value"] >= threshold
                    if a["direction"] == "higher"
                    else b["value"] <= threshold
                )
                row.update(
                    passed=passed,
                    deterioration=deterioration,
                    allowed_deterioration=tolerance,
                    status="passed" if passed else "regressed",
                )
            else:
                row["status"] = "incompatible_protocol_or_definition"
        results.append(row)
    return {"passed": bool(results) and all(row["passed"] for row in results), "cases": results}
