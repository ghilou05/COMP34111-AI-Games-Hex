"""Group 018 student network (optional at runtime).

Train with ``python -m agents.Group018.ml.train`` without eagerly importing
``student`` (which pulls game ``src/``). Tests and inference may use
``from agents.Group018.ml import load, policy_prior`` (lazy re-exports).
"""


def __getattr__(name: str):
    if name in ("load", "policy_prior"):
        from . import student

        return getattr(student, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["load", "policy_prior"]