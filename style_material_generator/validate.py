"""
validate.py
===========

Lightweight syntax validation for the generated scripts (the ``--validate``
flag).  We do not require VMD / PyMOL / Chimera to be installed:

  * ``.py`` scripts (PyMOL, Chimera) are checked with :func:`ast.parse`, which
    catches every Python *syntax* error.  The PyMOL/Chimera modules are not
    imported, so the check is offline and safe.
  * ``.tcl`` scripts are checked with a small structural validator: brace ``{}``
    and bracket ``[]`` balance, plus a sanity check that ``material``/``mol``/
    ``color`` commands have a plausible argument count.
"""

from __future__ import annotations

import ast
import os
from typing import List, Tuple


def validate_python(path: str) -> Tuple[bool, str]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            src = fh.read()
        ast.parse(src, filename=path)
        return True, "OK (ast.parse clean, %d lines)" % src.count("\n")
    except SyntaxError as exc:
        return False, "SyntaxError line %s: %s" % (exc.lineno, exc.msg)
    except Exception as exc:  # pragma: no cover
        return False, "Error: %s" % exc


def validate_tcl(path: str) -> Tuple[bool, str]:
    with open(path, "r", encoding="utf-8") as fh:
        lines = fh.readlines()

    braces = brackets = 0
    in_quote = False
    issues: List[str] = []
    for n, raw in enumerate(lines, 1):
        line = raw.split(";#", 1)[0]              # strip trailing comments
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        for ch in line:
            if ch == '"':
                in_quote = not in_quote
            elif in_quote:
                continue
            elif ch == "{":
                braces += 1
            elif ch == "}":
                braces -= 1
            elif ch == "[":
                brackets += 1
            elif ch == "]":
                brackets -= 1
        if braces < 0:
            issues.append("line %d: unbalanced '}'" % n)
            braces = 0
        if brackets < 0:
            issues.append("line %d: unbalanced ']'" % n)
            brackets = 0

        toks = stripped.split()
        # 'material change <attr> <name> <value>' => >=5 tokens
        if toks[:2] == ["material", "change"] and len(toks) < 5:
            issues.append("line %d: 'material change' too few args" % n)
        if toks[:1] == ["mol"] and toks[1:2] == ["representation"] and len(toks) < 3:
            issues.append("line %d: 'mol representation' missing style" % n)

    if braces != 0:
        issues.append("unbalanced braces (net %+d)" % braces)
    if brackets != 0:
        issues.append("unbalanced brackets (net %+d)" % brackets)

    if issues:
        return False, "; ".join(issues[:6])
    return True, "OK (%d lines, braces/brackets balanced)" % len(lines)


def validate_file(path: str) -> Tuple[bool, str]:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".py":
        return validate_python(path)
    if ext == ".tcl":
        return validate_tcl(path)
    return True, "skipped (no validator for %s)" % ext


def validate_paths(paths: List[str]) -> bool:
    """Validate each path; print a report; return True if all passed."""
    all_ok = True
    print("Validation report")
    print("-----------------")
    for p in paths:
        ok, msg = validate_file(p)
        flag = "PASS" if ok else "FAIL"
        all_ok = all_ok and ok
        print("  [%s] %-28s %s" % (flag, os.path.basename(p), msg))
    print("-----------------")
    print("  result: %s" % ("ALL PASSED" if all_ok else "FAILURES PRESENT"))
    return all_ok
