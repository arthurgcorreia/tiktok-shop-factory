#!/usr/bin/env python3
"""Valida library/styles/index.json e um arquivo contracts/style-choice.json (Regra 2.0.9).

Uso:
  python3 tools/validate-style-choice.py                         # valida apenas library/styles/
  python3 tools/validate-style-choice.py path/style-choice.json  # valida biblioteca + contrato
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tsf.style_selection import validate_style_choice, validate_style_library


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    errors = validate_style_library(REPO)
    if argv:
        target = argv[0]
        if not os.path.isfile(target):
            errors.append(f"arquivo não encontrado: {target}")
        else:
            try:
                data = json.load(open(target, encoding="utf-8"))
            except Exception as exc:
                errors.append(f"{target}: JSON inválido ({exc})")
            else:
                errors.extend(validate_style_choice(data, repo=REPO))
    for err in errors:
        print("FALHA " + err)
    if errors:
        return 1
    print("ok: biblioteca de estilos e style-choice validados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
