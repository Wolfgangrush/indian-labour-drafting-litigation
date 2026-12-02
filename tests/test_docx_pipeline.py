"""Tests for POSH Section 16 post-processing and cross-platform .docx pairing."""
from __future__ import annotations

import datetime
import io
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest import mock

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_SKILL_DIR = REPO_ROOT / "skills" / "_labour_drafting_base"
if str(BASE_SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_SKILL_DIR))

import fix_docx_tables  # noqa: E402
import pair_md_to_docx  # noqa: E402


def _add_page_field(header_para):
    run = header_para.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def _inject_app_and_custom_metadata(docx_path: Path):
    ext_ns = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
    custom_ns = "http://schemas.openxmlformats.org/officeDocument/2006/custom-properties"
    vt_ns = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"
    ET.register_namespace("", ext_ns)
    ET.register_namespace("vt", vt_ns)

    buf = io.BytesIO()
    saw_app = False
    with zipfile.ZipFile(docx_path, "r") as zin:
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "docProps/app.xml":
                    saw_app = True
                    root = ET.fromstring(data)
                    for tag, val in (
                        ("Company", "Acme Legal"),
                        ("Manager", "Senior Partner"),
                        ("Application", "Microsoft Word"),
                    ):
                        el = root.find(f"{{{ext_ns}}}{tag}")
                        if el is None:
                            el = ET.SubElement(root, f"{{{ext_ns}}}{tag}")
                        el.text = val
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(item.filename, data)

            if not saw_app:
                app_root = ET.Element(f"{{{ext_ns}}}Properties")
                for tag, val in (
                    ("Company", "Acme Legal"),
                    ("Manager", "Senior Partner"),
                    ("Application", "Microsoft Word"),
                ):
                    el = ET.SubElement(app_root, f"{{{ext_ns}}}{tag}")
                    el.text = val
                zout.writestr(
                    "docProps/app.xml",
                    ET.tostring(app_root, encoding="utf-8", xml_declaration=True),
                )

            custom_xml = (
                f'<?xml version="1.0" encoding="utf-8"?>'
                f'<Properties xmlns="{custom_ns}" xmlns:vt="{vt_ns}">'
                f'<property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" '
                f'pid="2" name="MatterSecret">'
                f"<vt:lpwstr>ClientX</vt:lpwstr>"
                f"</property></Properties>"
            ).encode("utf-8")
            zout.writestr("docProps/custom.xml", custom_xml)

    docx_path.write_bytes(buf.getvalue())


class DocxPipelineTests(unittest.TestCase):
    def test_packaging_declares_python_docx(self):
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        reqs = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("python-docx", pyproject)
        self.assertIn("python-docx", reqs)
        self.assertTrue((BASE_SKILL_DIR / "pair_md_to_docx.py").is_file())

    def test_posh_adds_section16_header_and_strips_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "draft-v2.docx"
            doc = Document()
            section = doc.sections[0]
            section.different_first_page_header_footer = True
            doc.settings.odd_and_even_pages_header_footer = True
            _add_page_field(section.header.paragraphs[0])

            cp = doc.core_properties
            cp.author = "Complainant Name"
            cp.last_modified_by = "Associate Name"
            cp.title = "Confidential Complaint"
            cp.subject = "POSH Matter"
            cp.keywords = "posh, secret"
            cp.comments = "Internal notes"
            cp.category = "HR"
            cp.revision = 7
            cp.created = datetime.datetime(2026, 1, 10, 9, 0, 0)
            cp.modified = datetime.datetime(2026, 1, 11, 10, 0, 0)

            rsids = OxmlElement("w:rsids")
            rsid = OxmlElement("w:rsid")
            rsid.set(qn("w:val"), "00123456")
            rsids.append(rsid)
            doc.settings.element.append(rsids)

            doc.add_paragraph("Paragraph 1")
            doc.save(docx_path)
            _inject_app_and_custom_metadata(docx_path)

            fix_docx_tables.main(["--posh", str(docx_path)])
            # Idempotency check
            fix_docx_tables.main(["--posh", str(docx_path)])

            updated = Document(str(docx_path))
            hdr = updated.sections[0].header
            hdr_text = "\n".join(p.text for p in hdr.paragraphs)
            self.assertIn(fix_docx_tables.POSH_SECTION_16_HEADER, hdr_text)
            self.assertEqual(hdr_text.count(fix_docx_tables.POSH_SECTION_16_HEADER), 1)
            self.assertFalse(updated.sections[0].different_first_page_header_footer)
            self.assertFalse(updated.settings.odd_and_even_pages_header_footer)

            instr_texts = [
                el.text for el in hdr._element.findall(".//" + qn("w:instrText"))
            ]
            self.assertIn("PAGE", instr_texts)

            ucp = updated.core_properties
            self.assertEqual(ucp.author, "")
            self.assertEqual(ucp.last_modified_by, "")
            self.assertEqual(ucp.title, "")
            self.assertEqual(ucp.subject, "")
            self.assertEqual(ucp.keywords, "")
            self.assertEqual(ucp.comments, "")
            self.assertEqual(ucp.category, "")
            self.assertIsNone(ucp.created)
            self.assertIsNone(ucp.modified)
            self.assertEqual(ucp.revision, 0)
            self.assertEqual(updated.settings.element.findall(qn("w:rsids")), [])

            with zipfile.ZipFile(docx_path, "r") as zin:
                app_xml = zin.read("docProps/app.xml").decode("utf-8")
                self.assertNotIn("Acme Legal", app_xml)
                self.assertNotIn("Senior Partner", app_xml)
                self.assertNotIn("Microsoft Word", app_xml)
                # the scrubber may empty docProps/custom.xml or drop it; either way no client data may survive,
                # and a dropped part must not stay referenced (or Word reports the file as damaged)
                if "docProps/custom.xml" in zin.namelist():
                    custom_xml = zin.read("docProps/custom.xml").decode("utf-8")
                    self.assertNotIn("ClientX", custom_xml)
                    self.assertEqual(len(ET.fromstring(custom_xml)), 0)
                else:
                    self.assertNotIn("custom.xml", zin.read("[Content_Types].xml").decode("utf-8"))
                    self.assertNotIn("custom.xml", zin.read("_rels/.rels").decode("utf-8"))

    def test_fix_docx_tables_locks_layout_and_widths(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "tables.docx"
            doc = Document()
            table = doc.add_table(rows=2, cols=5)
            table.rows[0].cells[0].text = "Sr.No"
            table.rows[0].cells[1].text = "Annx"
            table.rows[0].cells[2].text = "Particulars"
            table.rows[0].cells[3].text = "Date"
            table.rows[0].cells[4].text = "Pgs"
            doc.save(docx_path)

            fix_docx_tables.main([str(docx_path)])

            updated = Document(str(docx_path))
            tbl = updated.tables[0]
            layouts = tbl._tbl.tblPr.findall(qn("w:tblLayout"))
            self.assertEqual(len(layouts), 1)
            self.assertEqual(layouts[0].get(qn("w:type")), "fixed")
            self.assertTrue(all(r.bold for r in tbl.rows[0].cells[0].paragraphs[0].runs))

    def test_pair_md_to_docx_cross_platform_posh_and_errors(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_path = tmp / "draft-v2.md"
            md_path.write_text("# BEFORE THE INTERNAL COMMITTEE\n\nFacts.\n", encoding="utf-8")
            ref_path = tmp / "reference.docx"
            Document().save(ref_path)

            def fake_run(cmd, check=True):
                out_idx = cmd.index("-o") + 1
                out_file = Path(cmd[out_idx])
                doc = Document()
                doc.core_properties.author = "Secret Author"
                doc.add_table(rows=2, cols=2)
                doc.save(out_file)
                return mock.Mock(returncode=0)

            with mock.patch("pair_md_to_docx.shutil.which", return_value="/usr/bin/pandoc"), \
                 mock.patch("pair_md_to_docx.subprocess.run", side_effect=fake_run) as run_mock:
                rc = pair_md_to_docx.main(["--posh", str(md_path), str(ref_path)])

            self.assertEqual(rc, 0)
            run_mock.assert_called_once()
            out_docx = md_path.with_suffix(".docx")
            self.assertTrue(out_docx.is_file())
            rendered = Document(str(out_docx))
            hdr_text = "\n".join(p.text for p in rendered.sections[0].header.paragraphs)
            self.assertIn(fix_docx_tables.POSH_SECTION_16_HEADER, hdr_text)
            self.assertEqual(rendered.core_properties.author, "")

            # Missing pandoc yields exit code 2
            with mock.patch("pair_md_to_docx.shutil.which", return_value=None):
                rc_no_pandoc = pair_md_to_docx.main([str(md_path), str(ref_path)])
            self.assertEqual(rc_no_pandoc, 2)

            # Missing input markdown yields exit code 2
            rc_missing_md = pair_md_to_docx.main([str(tmp / "missing.md"), str(ref_path)])
            self.assertEqual(rc_missing_md, 2)


if __name__ == "__main__":
    unittest.main()
