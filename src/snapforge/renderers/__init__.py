"""Code image renderers (Pillow primary; Silicon/Freeze optional)."""

from .pillow_renderer import render_code_card
from .dispatch import render_snippet

__all__ = ["render_code_card", "render_snippet"]
