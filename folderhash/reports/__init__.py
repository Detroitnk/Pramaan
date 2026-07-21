"""Rich report generation for FolderHash CLI.

Provides :class:`~folderhash.reports.forensics.ForensicsReportGenerator`
for producing digital forensics investigation reports in HTML, JSON, and
TXT formats with chain-of-custody metadata.
"""

from folderhash.reports.forensics import (
    ForensicsMetadata,
    ForensicsReportGenerator,
)

__all__ = [
    "ForensicsMetadata",
    "ForensicsReportGenerator",
]
