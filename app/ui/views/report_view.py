"""Report view -- PLACEHOLDER (future phase).

Forensics report generation is out of scope for Version 1.0.0 (project brief:
"DO NOT IMPLEMENT: Reports").
"""

from __future__ import annotations

from app.ui.views.placeholder_view import PlaceholderView


class ReportView(PlaceholderView):
    """Placeholder for the future forensics-report feature."""

    def __init__(self, parent=None) -> None:
        super().__init__(
            title="Report",
            description=(
                "Generate cryptographic integrity reports suitable for "
                "documentation and evidence verification, in HTML, JSON, or "
                "plain text."
            ),
            icon_name="file-text",
            parent=parent,
        )
