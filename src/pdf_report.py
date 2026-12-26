"""Render Markdown reports and their original charts to a printable PDF."""

from __future__ import annotations

import base64
import html
import sys
from pathlib import Path


def _image_data(data: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def render_pdf(
    markdown_text: str,
    figures: list[tuple[str, bytes]] | None = None,
    image_sources: dict[str, bytes] | None = None,
) -> bytes:
    """Render a supplied report, optionally embedding trusted local PNG data."""
    from markdown_it import MarkdownIt
    from playwright.sync_api import Error, sync_playwright

    renderer = MarkdownIt("commonmark", {"html": False}).enable("table")
    body = renderer.render(markdown_text)
    for url, data in (image_sources or {}).items():
        body = body.replace(f'src="{html.escape(url, quote=True)}"', f'src="{_image_data(data)}"')
    if figures:
        body += "<h2>附录：分析图表</h2>"
        for name, data in figures:
            body += f'<figure><img src="{_image_data(data)}" alt="{html.escape(name)}"><figcaption>{html.escape(name)}</figcaption></figure>'

    document = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <style>
    body {{ font: 10.5pt/1.65 'Microsoft YaHei', 'Noto Sans CJK SC', 'SimSun', sans-serif; color: #202b36; }}
    h1 {{ font-size: 21pt; line-height:1.4; color:#153a54; margin: 0 0 14pt; }}
    h2 {{ font-size: 15pt; color:#153a54; border-bottom: 1px solid #c4d5df; padding-bottom: 5pt; margin-top: 19pt; }}
    h3 {{ font-size: 12pt; color:#153a54; }}
    h1,h2,h3,figcaption {{ break-after: avoid; }}
    p,li {{ overflow-wrap: anywhere; orphans: 2; widows: 2; }}
    a {{ color:#145a86; text-decoration: none; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 8pt 0 12pt; }}
    th,td {{ border: 1px solid #d1d8df; padding: 5pt; text-align: left; overflow-wrap: anywhere; }}
    th {{ background: #e8f0f5; }}
    thead {{ display: table-header-group; }}
    tr {{ break-inside: avoid; }}
    blockquote {{ border-left:3pt solid #8ba4b6; padding: 1pt 10pt; margin: 10pt 0; background:#f3f6f8; }}
    code {{ font-family: Consolas, 'Microsoft YaHei', monospace; font-size:0.90em; overflow-wrap:anywhere; }}
    pre {{ padding: 8pt; background:#f3f6f8; white-space:pre-wrap; overflow-wrap:anywhere; }}
    img {{ display:block; max-width:100%; max-height:185mm; object-fit:contain; margin:10pt auto; break-inside: avoid; }}
    figure {{ break-inside: avoid; margin:12pt 0; }}
    figcaption {{ text-align:center; font-size:9pt; color:#546572; }}
    hr {{ border:0; border-top:1px solid #d1d8df; }}
    </style></head><body>{body}</body></html>"""

    try:
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True)
            except Error:
                if sys.platform != "win32":
                    raise
                browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                page = browser.new_page()
                # All images are embedded locally; no report-generated network requests.
                page.route("**/*", lambda route: route.abort())
                page.set_content(document, wait_until="load")
                page.evaluate("document.fonts.ready")
                return page.pdf(
                    format="A4", print_background=True, display_header_footer=True,
                    header_template="<span></span>",
                    footer_template='<div style="font-size:9px;color:#667788;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                    margin={"top": "17mm", "bottom": "19mm", "left": "17mm", "right": "17mm"},
                )
            finally:
                browser.close()
    except Error as exc:
        raise RuntimeError("PDF 导出失败，请运行 python -m playwright install chromium 或使用 Windows Edge。") from exc


def export_pdf(report: Path, destination: Path, figures: list[Path]) -> None:
    """Save the same generated Markdown content with its charts as a PDF."""
    destination.write_bytes(render_pdf(
        report.read_text(encoding="utf-8"),
        [(path.name, path.read_bytes()) for path in figures],
    ))
