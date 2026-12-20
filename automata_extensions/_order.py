"""Deterministic ordering of arbitrary hashable objects (states, symbols, edges).

``repr`` of a ``frozenset`` depends on the hash order of its elements, which
changes from one Python run to the next (string hashing is randomised). Sorting
with ``key=repr`` would therefore give outputs (DOT files, numbering of
states, order of rules) that differ between runs. ``canon_repr`` prints sets
sorted, so the order is the same every time.
"""


def canon_repr(value) -> str:
    """Text of ``value`` in which every (frozen)set is written with its elements sorted."""
    if isinstance(value, (set, frozenset)):
        return "{" + ", ".join(sorted(canon_repr(item) for item in value)) + "}"
    if isinstance(value, tuple):
        return "(" + ", ".join(canon_repr(item) for item in value) + ")"
    return repr(value)
