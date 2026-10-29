"""Model output against independently derived reference values (see validation/)."""

import pytest
from validation.reference_cases import CASES
from validation.report import compare, sanity_checks


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_reference_case(case):
    row = compare(case)
    assert row.ok, (
        f"{case.id}: model {row.model!r} vs reference {case.reference!r} "
        f"(rel. error {row.rel_error:.2e}, tolerance {case.rel_tol:.0e}, "
        f"agreement expected: {case.expect_agreement})"
    )


@pytest.mark.parametrize("check", sanity_checks(), ids=lambda s: s.id)
def test_sanity_check(check):
    assert check.passed, f"{check.id} {check.check}: {check.measured}"
