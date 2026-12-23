#!/usr/bin/env python3
"""Falha se a interface usar imagem raster, fonte de ícone ou SVG sem viewBox (RNF13).

Uso: ``python scripts/check_svg_only.py [pasta]`` (padrão: ``frontend/src``).
"""

import re
import sys
from pathlib import Path

RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp", ".ico"}
FONT_SUFFIXES = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".css", ".html"}

_ICON_FONT_IMPORT = re.compile(
    # O nome do pacote precisa começar um trecho do caminho: "sectionIcons" não é "ionicons".
    r"""(?:import|from|@import|url\()\s*\(?\s*['"](?:[^'"]*?[/~@-])?"""
    r"(?:font-?awesome|fortawesome/fontawesome-free|bootstrap-icons/font|material-icons|"
    r"material-symbols|remixicon|boxicons|ionicons|icomoon|glyphicons)",
    re.IGNORECASE,
)
# Ícone servido como fonte pelo Google Fonts (Material Icons/Symbols), sem pacote npm.
_GOOGLE_ICON_FONT = re.compile(
    r"""fonts\.googleapis\.com/(?:icon|css2?)\?[^'"\s)]*"""
    r"""material(?:\+|%20|\s)?(?:icons|symbols)""",
    re.IGNORECASE,
)
_SVG_TAG = re.compile(r"<svg\b[^>]*>", re.IGNORECASE)


def find_violations(root: Path) -> list[str]:
    """Lista as violações encontradas sob ``root``."""
    violations: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        name = path.relative_to(root)
        if suffix in RASTER_SUFFIXES:
            violations.append(f"{name}: imagem raster (use SVG)")
        elif suffix in FONT_SUFFIXES:
            violations.append(f"{name}: arquivo de fonte (fontes de ícone são proibidas)")
        elif suffix == ".svg":
            tag = _SVG_TAG.search(path.read_text(encoding="utf-8"))
            if tag is None or "viewBox" not in tag.group(0):
                violations.append(f"{name}: SVG sem viewBox")
        elif suffix in SOURCE_SUFFIXES:
            content = path.read_text(encoding="utf-8")
            if _ICON_FONT_IMPORT.search(content) or _GOOGLE_ICON_FONT.search(content):
                violations.append(f"{name}: import de fonte de ícone")
    return violations


def main(argv: list[str]) -> int:
    """Imprime as violações e devolve o código de saída."""
    default = Path(__file__).resolve().parent.parent / "frontend" / "src"
    root = Path(argv[0]) if argv else default
    if not root.is_dir():
        print(f"Pasta não encontrada: {root}")
        return 2
    violations = find_violations(root)
    for violation in violations:
        print(violation)
    if violations:
        return 1
    print(f"OK: nenhuma imagem raster ou fonte de ícone em {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
