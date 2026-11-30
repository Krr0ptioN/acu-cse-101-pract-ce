"""Student identity validation rules."""

from __future__ import annotations

import re


class StudentIdentity:
    """Validate student logins before using them in branch or API paths."""

    _pattern = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
    _reserved = frozenset({"main", "workspace", "gh-pages"})

    @classmethod
    def validate(cls, login: str) -> str:
        if not cls._pattern.fullmatch(login):
            raise ValueError("Invalid student GitHub username.")
        if login.lower() in cls._reserved:
            raise ValueError(f"Username {login} conflicts with a reserved course branch.")
        return login
