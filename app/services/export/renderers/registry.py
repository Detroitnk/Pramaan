"""Plugin Registry for the Export Engine v2."""

import logging
from typing import Type

from app.services.export.renderers.base import BaseReportRenderer

logger = logging.getLogger(__name__)

class RendererRegistry:
    """Dynamically resolves and provides renderer implementations."""

    _renderers: dict[str, Type[BaseReportRenderer]] = {}

    @classmethod
    def register(cls, format_id: str, renderer_class: Type[BaseReportRenderer]) -> None:
        """Register a new renderer class for a given format string."""
        if format_id in cls._renderers:
            logger.warning("Overwriting existing renderer for format: %s", format_id)
        cls._renderers[format_id.lower()] = renderer_class
        logger.debug("Registered renderer %s for format '%s'", renderer_class.__name__, format_id)

    @classmethod
    def get_renderer(cls, format_id: str) -> BaseReportRenderer:
        """Instantiate and return a renderer for the requested format."""
        format_key = format_id.lower()
        if format_key not in cls._renderers:
            raise ValueError(
                f"Unsupported export format '{format_id}'. "
                f"Available formats: {list(cls._renderers.keys())}"
            )
        
        renderer_class = cls._renderers[format_key]
        return renderer_class()
