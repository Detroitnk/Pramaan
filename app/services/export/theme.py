"""Theme system for the Export Engine v2.

Defines the styling tokens (colors, typography) so renderers don't hardcode
visual presentation, supporting Light, Dark, Government, and Court themes.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class ReportTheme:
    """Color and layout tokens for a report renderer."""
    
    name: str
    
    # Core Colors
    primary: str
    secondary: str
    border: str
    text: str
    text_muted: str
    surface: str
    background: str
    
    # Status Colors
    success: str
    warning: str
    error: str

# Default Light Theme (Corporate/Standard)
LIGHT_THEME = ReportTheme(
    name="Light",
    primary="#1F3864",      # Navy Blue
    secondary="#334155",    # Slate
    border="#E2E8F0",       # Light Gray
    text="#1E293B",         # Dark Slate
    text_muted="#64748B",   # Medium Slate
    surface="#F8FAFC",      # Off-white / Panel
    background="#FFFFFF",   # Pure White
    success="#16A34A",
    warning="#EA580C",
    error="#DC2626",
)

