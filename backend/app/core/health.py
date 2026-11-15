from dataclasses import dataclass

@dataclass(frozen=True)
class HealthScore:
    raw: int
    display: int

def health_score(critical: int, medium: int, low: int) -> HealthScore:
    """Raw contractual arithmetic; display alone is clamped to 0..100."""
    if any(type(n) is not int or n < 0 for n in (critical, medium, low)):
        raise ValueError("counts must be nonnegative integers (not bool)")
    raw = 100 - (critical * 15 + medium * 5 + low)
    return HealthScore(raw, max(0, min(100, raw)))
