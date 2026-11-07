"""Oracle — the behaviour-preservation proof machinery (FR-03/05).

Zone 3. Two pieces:
  - api_surface.py: AST-level public-API extraction and diff (target 0 changes)
  - differential.py: deterministic Hypothesis corpus + sandbox batch comparison
"""

from seance.oracle.api_surface import api_diff, public_surface
from seance.oracle.differential import capture_oracle, score_candidate

__all__ = [
    "api_diff",
    "public_surface",
    "capture_oracle",
    "score_candidate",
]
