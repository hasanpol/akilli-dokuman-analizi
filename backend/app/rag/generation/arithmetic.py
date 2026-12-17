"""Modelin yazdığı hesapları denetleme (F14.3).

Dil modeli hesap yapmaz, hesabın sonucunu tahmin eder: "(40×0,4) + (75×0,6) = 69" (doğrusu 61).
Değerlendirme bölümü cevaptan önce yazıldığı için hata kullanıcı görmeden yakalanabilir:
`corrections` yanlış eşitlik ve karşılaştırmaların doğrusunu verir, `ChatService` bunları isteme
ekleyip cevabı bir kez daha yazdırır. Yalnız sayı ve işlemden oluşan ifadelere bakılır; içinde
kelime olan hesap atlanır.
"""

import ast
import operator
import re
from collections.abc import Callable

_NUMBER = r"%?\d+(?:[.,]\d+)*"
_EQUATION = re.compile(
    rf"(?<![\w.,])([(\s]*{_NUMBER}(?:[()\s]*[×x*+/÷−–-][()\s]*{_NUMBER})+[)\s]*)"
    rf"=\s*\**\s*({_NUMBER})"
)
_COMPARISON = re.compile(
    rf"(?<![\w.,×x*+/÷−–)-])(?<![×x*+/÷−–-]\s)({_NUMBER})\s*([<>≤≥])\s*({_NUMBER})"
    r"(?!\s*[×x*+/÷−–-])"
)
_THOUSANDS = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")
_RELATIVE_TOLERANCE = 0.01  # yuvarlanmış sonuç yanlış sayılmaz

_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_COMPARE: dict[str, Callable[[float, float], bool]] = {
    "<": operator.lt,
    ">": operator.gt,
    "≤": operator.le,
    "≥": operator.ge,
}


def to_number(text: str) -> float:
    """Türkçe yazılmış sayı: "0,4" → 0.4 · "2.75" → 2.75 · "1.250" → 1250 · "%40" → 0.4"""
    percent, digits = text.startswith("%"), text.lstrip("%")
    if _THOUSANDS.fullmatch(digits):
        digits = digits.replace(".", "")
    value = float(digits.replace(",", "."))
    return value / 100 if percent else value


def _evaluate(expression: str) -> float | None:
    """Yalnız sayı, dört işlem ve ayraç içeren ifadenin değeri; çözülemezse None."""
    python = re.sub(_NUMBER, lambda m: repr(to_number(m.group())), expression.strip())
    for written, symbol in (("×", "*"), ("x", "*"), ("÷", "/"), ("−", "-"), ("–", "-")):
        python = python.replace(written, symbol)

    def value(node: ast.expr) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](value(node.left), value(node.right))
        raise ValueError(ast.dump(node))

    try:
        return value(ast.parse(python, mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError):
        return None


def _format(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".").replace(".", ",")


def corrections(text: str) -> list[str]:
    """Metindeki yanlış hesap ve karşılaştırmaların doğru yazılışı; hata yoksa boş liste."""
    found: list[str] = []
    for match in _EQUATION.finditer(text):
        try:
            result, claimed = _evaluate(match.group(1)), to_number(match.group(2))
        except ValueError:
            continue
        if result is None:
            continue
        if abs(result - claimed) > max(abs(result) * _RELATIVE_TOLERANCE, 0.005):
            found.append(f"{match.group(1).strip()} = {_format(result)}")
    for match in _COMPARISON.finditer(text):
        left, sign, right = match.groups()
        try:
            a, b = to_number(left), to_number(right)
        except ValueError:
            continue
        if not _COMPARE[sign](a, b):
            found.append(f"{left} {'=' if a == b else '<' if a < b else '>'} {right}")
    return list(dict.fromkeys(found))
