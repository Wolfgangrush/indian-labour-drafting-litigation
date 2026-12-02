"""Cross-platform Markdown-to-.docx pairing helper.

Converts a Markdown output artifact to a paired .docx using pandoc, the
shipped reference.docx, and fix_docx_tables.py (including optional --posh
Section 16 confidentiality header and metadata stripping).

Usage:
    python3 pair_md_to_docx.py [--posh] <input.md> [<reference.docx>] [<output.docx>]
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import fix_docx_tables  # noqa: E402


def pair_markdown_to_docx(
    input_md: Path,
    ref_docx: Path | None = None,
    output_docx: Path | None = None,
    *,
    posh: bool = False,
) -> Path:
    """Render input_md to output_docx via pandoc and run fix_docx_tables."""
    input_md = Path(input_md)
    ref_docx = Path(ref_docx) if ref_docx else SCRIPT_DIR / "reference.docx"
    output_docx = Path(output_docx) if output_docx else input_md.with_suffix(".docx")

    if not ref_docx.is_file():
        raise FileNotFoundError(f"reference.docx not found at {ref_docx}")
    if not input_md.is_file():
        raise FileNotFoundError(f"input markdown not found at {input_md}")

    pandoc_bin = shutil.which("pandoc")
    if not pandoc_bin:
        raise FileNotFoundError(
            "pandoc executable not found on PATH; install pandoc to render .docx files"
        )

    subprocess.run(
        [
            pandoc_bin,
            str(input_md),
            "-o",
            str(output_docx),
            f"--reference-doc={ref_docx}",
            "--from=markdown+pipe_tables+raw_tex",
        ],
        check=True,
    )

    fix_docx_tables.process_docx(output_docx, output_docx, posh=posh)
    return output_docx


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert a Markdown output artifact to a paired .docx."
    )
    parser.add_argument(
        "--posh",
        action="store_true",
        help="Apply POSH Section 16 confidentiality header and strip .docx metadata.",
    )
    parser.add_argument("input_md", help="Path to input .md file.")
    parser.add_argument(
        "reference_docx",
        nargs="?",
        default="",
        help="Optional reference.docx path.",
    )
    parser.add_argument(
        "output_docx",
        nargs="?",
        default="",
        help="Optional output .docx path.",
    )
    args = parser.parse_args(argv)

    ref_path = Path(args.reference_docx) if args.reference_docx else None
    out_path = Path(args.output_docx) if args.output_docx else None

    try:
        rendered = pair_markdown_to_docx(
            Path(args.input_md),
            ref_docx=ref_path,
            output_docx=out_path,
            posh=args.posh,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"OK · paired {args.input_md} → {rendered}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
