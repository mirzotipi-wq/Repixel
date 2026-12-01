"""Conservative conflicts for repository-relative write scopes.

Scopes are declarations, not a filesystem sandbox. A path reserves itself and
its descendants. A glob reserves its literal directory prefix, which can reject
safe combinations but cannot accidentally treat overlapping globs as disjoint.
Callers must separately keep actual writes inside the repository and declared
scope; symlinks are not resolved by this lexical conflict detector.
"""

from collections.abc import Collection, Mapping


def _scope_paths(scope):
    if isinstance(scope, str):
        values = [scope]
    elif isinstance(scope, Collection) and not isinstance(scope, (bytes, Mapping)):
        values = list(scope)
    else:
        raise ValueError("scope must be a relative path or a collection of paths")
    for value in values:
        if not isinstance(value, str) or not value or "\x00" in value:
            raise ValueError("scope paths must be nonempty strings without NUL")
        if value.startswith("/") or "\\" in value:
            raise ValueError("scope paths must be repository-relative POSIX paths")
        parts = value.split("/")
        if ".." in parts:
            raise ValueError("scope paths must not contain parent traversal")
        cleaned = tuple(part for part in parts if part not in ("", "."))
        prefix = []
        for part in cleaned:
            if any(character in part for character in "*?["):
                break
            prefix.append(part)
        yield tuple(prefix)


def scopes_conflict(scope_a, scope_b):
    """Whether path(s) can overlap; reject absolute paths and ``..`` segments.

    Inputs may each be a path string or a collection of strings. Empty
    collections declare no write scope; ``.`` and ``**`` reserve the whole
    repository. Globs sharing a literal prefix deliberately conflict even if a
    more expensive pattern-intersection algorithm could prove them disjoint.
    All inputs are validated even when an early pair already conflicts.
    """
    paths_a = list(_scope_paths(scope_a))
    paths_b = list(_scope_paths(scope_b))
    return any(
        left[: min(len(left), len(right))] == right[: min(len(left), len(right))]
        for left in paths_a
        for right in paths_b
    )
