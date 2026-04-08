
"""
CSV generation utilities.
Add new export formats here (Excel, JSON lines, etc.) in the future.
"""
import csv
import io
from typing import List

from app.schemas.sitemap import LinkItem


def generate_sitemap_csv(links: List[LinkItem]) -> str:
    """Serialize a list of LinkItem objects to a CSV string."""
    output = io.StringIO()
    fieldnames = ["url", "source_url", "depth", "status_code", "link_text"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for link in links:
        writer.writerow({
            "url": link.url,
            "source_url": link.source_url,
            "depth": link.depth,
            "status_code": link.status_code or "",
            "link_text": link.link_text or "",
        })

    return output.getvalue()


# ── Future exporters ────────────────────────────────────────────────────────────
# def generate_sitemap_excel(links: List[LinkItem]) -> bytes:
#     """Return Excel (.xlsx) bytes for download."""
#     ...
#
# def generate_sitemap_json_lines(links: List[LinkItem]) -> str:
#     """Return newline-delimited JSON."""
#     ...