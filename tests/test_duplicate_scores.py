import pytest
from pydantic import ValidationError

from bench.judge import CriterionScore, JudgeVerdict


def test_duplicate_criteria():
    score = CriterionScore(id="accuracy", score=2, evidence="step 1")
    with pytest.raises(ValidationError, match="Duplicate criterion"):
        JudgeVerdict(scores=[score, score], summary="repeated")
    assert JudgeVerdict(scores=[score], summary="ok").normalized == 1
