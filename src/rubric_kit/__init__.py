"""Write LLM-evaluation rubrics in YAML, score model outputs and measure reviewer agreement."""

from .rubric import Rubric, RubricError, RubricItem, load_rubric
from .scoring import ScoreResult, score
from .agreement import AgreementReport, agreement, cohen_kappa, percent_agreement

__all__ = [
    "Rubric", "RubricError", "RubricItem", "load_rubric",
    "ScoreResult", "score",
    "AgreementReport", "agreement", "cohen_kappa", "percent_agreement",
]
__version__ = "0.1.0"
