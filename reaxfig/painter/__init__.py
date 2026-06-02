from __future__ import annotations

from reaxfig.errors import PaintError
from reaxfig.layout.types import LayoutResult
from reaxfig.painter.card_theme import CardTheme
from reaxfig.painter.registry import Theme, get_theme_class, register_theme
from reaxfig.schema import PathwaySpec

register_theme("card", CardTheme)


def render_svg(spec: PathwaySpec, layout: LayoutResult, assets: dict[str, str]) -> str:
    try:
        theme_cls = get_theme_class(spec.theme.name)
    except ValueError as e:
        raise PaintError(str(e), hint="检查 spec.theme.name 字段") from e
    theme = theme_cls()
    return theme.render(spec, layout, assets)


__all__ = ["Theme", "get_theme_class", "register_theme", "render_svg"]
