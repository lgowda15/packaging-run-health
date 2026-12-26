"""What every check returns, and how findings decide a run's outcome."""
from dataclasses import dataclass, field

ERROR = "ERROR"   # input/diagnosis: stop before solving. output: hold the report.
WARN = "WARN"     # the run goes ahead; a person should look.
INFO = "INFO"     # context only.


@dataclass
class Finding:
    stage: str            # input | diagnosis | output | drift
    check: str            # short name, used in the runbook
    severity: str         # ERROR | WARN | INFO
    message: str          # one line a person can act on
    action: str = ""      # what to do next (from the runbook)
    evidence: list = field(default_factory=list)   # rows or numbers behind the message

    def as_dict(self):
        return self.__dict__.copy()


def has_error(findings) -> bool:
    return any(f.severity == ERROR for f in findings)


def outcome(findings, solved: bool) -> str:
    """STOPPED: never solved. HELD: solved, but the answer can't be trusted yet.
    PUBLISHED_WITH_WARNINGS / PUBLISHED: the report can go out."""
    if not solved:
        return "STOPPED"
    if has_error(findings):
        return "HELD"
    if any(f.severity == WARN for f in findings):
        return "PUBLISHED_WITH_WARNINGS"
    return "PUBLISHED"
