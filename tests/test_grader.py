from evalgate.grader import grade_case


def test_passes_valid_answer():
    case = {"id": "qa-001", "must_include": ["14"], "max_tokens": 80}
    result = grade_case(case, "Refunds are allowed within 14 days.", 250)
    assert result["passed"] is True
    assert result["reasons"] == []


def test_fails_missing_phrase_and_slow_latency():
    case = {"id": "qa-001", "must_include": ["14"], "max_tokens": 80}
    result = grade_case(case, "Refunds are allowed.", 2500)
    assert result["passed"] is False
    assert "missing '14'" in result["reasons"]
    assert "too slow (2500ms)" in result["reasons"]