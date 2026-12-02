"""Post-pandoc fix script — force column widths on every table in a rendered .docx.

Pandoc pipe-tables ignore the reference.docx's tblLayout=fixed lock for column
widths and instead apportion widths based on the column-header text length —
which produces narrow stacking columns (the v0.2.0 Index-table defect).

This script opens the rendered .docx, walks every table, and applies the
column-width profile that matches the table's column count:

  5 columns  → Sr.No | Annx | Particulars   | Date | Pgs    → 8% / 8% / 60% / 14% / 10%
  4 columns  → Sr.No |      | Particulars   | Date         → 10% / 10% / 65% / 15%
  3 columns  → Sr.No | Particulars | Date                  → 10% / 75% / 15%
  2 columns  → Dates | Events                              → 18% / 82%

Also locks first-row bold + centered + vertically-centered cells across all
tables. Run as the final step of the Drafter's pandoc conversion.

When invoked with ``--posh``, also injects the POSH Act 2013 Section 16
confidentiality header into every page header and strips identifying metadata
from ``docProps/core.xml``, ``docProps/app.xml``, ``docProps/custom.xml``, and
Word revision IDs (``w:rsids``).

Usage:
    python3 fix_docx_tables.py [--posh] <input.docx> [<output.docx>]

If <output.docx> is omitted, overwrites <input.docx> in place.
"""
import argparse
import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

POSH_SECTION_16_HEADER = (
    "CONFIDENTIAL UNDER SECTION 16 OF THE POSH ACT 2013 — "
    "NOT FOR DISCLOSURE OUTSIDE THE INTERNAL COMMITTEE PROCEEDINGS"
)

# A4 usable width = 21cm - 4cm left - 2.5cm right = 14.5cm
USABLE_WIDTH_CM = 14.5

# Column-width profiles (proportions sum to 100)
PROFILES = {
    5: [8, 8, 60, 14, 10],         # Sr.No | Annx | Particulars | Date | Pgs
    4: [10, 10, 65, 15],           # Sr.No | Annx | Particulars | Date
    3: [10, 75, 15],               # Sr.No | Particulars | Date
    2: [18, 82],                   # Dates | Events
    1: [100],
}


def lock_table_layout_fixed(table):
    """Set tblLayout=fixed so column widths are honoured."""
    tblPr = table._tbl.tblPr
    # Remove any existing tblLayout
    existing = tblPr.findall(qn("w:tblLayout"))
    for el in existing:
        tblPr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)


def set_column_widths(table, widths_cm):
    """Apply column widths in cm to every cell in the table + tblGrid."""
    # Update tblGrid (Word's column-width table)
    tblGrid = table._tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        # Remove existing gridCol elements
        for grid_col in tblGrid.findall(qn("w:gridCol")):
            tblGrid.remove(grid_col)
        # Add new gridCol elements with computed widths in twips (1cm = 567 twips)
        for width_cm in widths_cm:
            grid_col = OxmlElement("w:gridCol")
            grid_col.set(qn("w:w"), str(int(width_cm * 567)))
            tblGrid.append(grid_col)

    # Update every cell in every row
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            if idx < len(widths_cm):
                cell.width = Cm(widths_cm[idx])


def lock_header_row(table):
    """Make the first row bold + centered + vertically-centered."""
    if not table.rows:
        return
    hdr_row = table.rows[0]
    for cell in hdr_row.cells:
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.first_line_indent = Cm(0)
            for run in paragraph.runs:
                run.bold = True
                if not run.font.name:
                    run.font.name = "Times New Roman"
                if not run.font.size:
                    run.font.size = Pt(14)


def lock_all_cells(table):
    """Apply consistent cell formatting (no auto-indent, vertically centered)."""
    for row in table.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.first_line_indent = Cm(0)


def fix_table(table):
    n_cols = len(table.columns)
    if n_cols not in PROFILES:
        # Unknown column count — apply uniform widths
        widths_pct = [100 / n_cols] * n_cols
    else:
        widths_pct = PROFILES[n_cols]
    widths_cm = [USABLE_WIDTH_CM * p / 100 for p in widths_pct]

    lock_table_layout_fixed(table)
    set_column_widths(table, widths_cm)
    lock_all_cells(table)
    lock_header_row(table)


def apply_posh_header(doc):
    """Inject the POSH Act 2013 Section 16 confidentiality header into every section."""
    if hasattr(doc, "settings") and doc.settings is not None:
        doc.settings.odd_and_even_pages_header_footer = False

    for section in doc.sections:
        section.different_first_page_header_footer = False
        header = section.header
        header.is_linked_to_previous = False
        existing_text = "\n".join(p.text for p in header.paragraphs)
        if POSH_SECTION_16_HEADER in existing_text:
            continue

        if header.paragraphs:
            first_para = header.paragraphs[0]
            has_field = bool(first_para._p.findall(".//" + qn("w:fldChar")))
            if not first_para.text and not first_para.runs and not has_field:
                para = first_para
                para.text = POSH_SECTION_16_HEADER
            else:
                para = first_para.insert_paragraph_before(POSH_SECTION_16_HEADER)
        else:
            para = header.add_paragraph(POSH_SECTION_16_HEADER)

        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        for run in para.runs:
            run.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)


def strip_core_properties(doc):
    """Clear core document properties and revision history in the Document."""
    cp = doc.core_properties
    for attr in (
        "author",
        "category",
        "comments",
        "content_status",
        "identifier",
        "keywords",
        "language",
        "last_modified_by",
        "subject",
        "title",
    ):
        setattr(cp, attr, "")

    cp_el = cp._element
    for child in list(cp_el):
        local_name = child.tag.rsplit("}", 1)[-1]
        if local_name in ("created", "modified", "lastPrinted", "revision"):
            cp_el.remove(child)

    if hasattr(doc, "settings") and doc.settings is not None:
        settings_el = doc.settings.element
        for rsids in settings_el.findall(qn("w:rsids")):
            settings_el.remove(rsids)


def strip_zip_app_metadata(docx_path: Path):
    """Clear sensitive extended/custom properties inside the saved .docx ZIP."""
    sensitive_app_tags = {
        "Application",
        "AppVersion",
        "Company",
        "HyperlinkBase",
        "Manager",
        "Template",
    }
    zero_app_tags = {"TotalTime"}
    ET.register_namespace(
        "vt",
        "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(docx_path, "r") as zin:
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "docProps/app.xml":
                    root = ET.fromstring(data)
                    ns = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""
                    if ns:
                        ET.register_namespace("", ns)
                    for child in list(root):
                        local = child.tag.rsplit("}", 1)[-1]
                        if local in sensitive_app_tags:
                            child.text = ""
                        elif local in zero_app_tags:
                            child.text = "0"
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                elif item.filename == "docProps/custom.xml":
                    root = ET.fromstring(data)
                    ns = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""
                    if ns:
                        ET.register_namespace("", ns)
                    for child in list(root):
                        root.remove(child)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(item.filename, data)

    docx_path.write_bytes(buf.getvalue())


def process_docx(input_path, output_path=None, *, posh=False):
    """Fix table widths and optionally apply POSH Section 16 post-processing."""
    input_path = Path(input_path)
    output_path = Path(output_path) if output_path is not None else input_path

    doc = Document(str(input_path))
    table_count = len(doc.tables)
    for table in doc.tables:
        fix_table(table)
    if posh:
        apply_posh_header(doc)
        strip_core_properties(doc)
    doc.save(str(output_path))
    if posh:
        strip_zip_app_metadata(output_path)
    return table_count


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Force table column widths and optionally apply POSH Section 16 post-processing."
    )
    parser.add_argument(
        "--posh",
        action="store_true",
        help="Add Section 16 confidentiality header on every page and strip .docx metadata.",
    )
    parser.add_argument("input_docx", help="Path to input .docx file.")
    parser.add_argument("output_docx", nargs="?", default=None, help="Optional output .docx path.")
    args = parser.parse_args(argv)

    output_path = Path(args.output_docx) if args.output_docx else Path(args.input_docx)
    table_count = process_docx(args.input_docx, output_path, posh=args.posh)
    suffix = " + POSH Section 16 confidentiality" if args.posh else ""
    print(f"OK · fixed {table_count} table(s){suffix} in {output_path}")


if __name__ == "__main__":
    main()
