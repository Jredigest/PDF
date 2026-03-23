#!/usr/bin/env python3
"""
PDF Signature Removal Workflow
- Takes PDF files from a source folder
- Removes digital signatures and signature form fields
- Saves the cleaned PDFs to a subfolder named "signert utenID"
"""

import sys
import shutil
from pathlib import Path
import pikepdf


def remove_signatures(input_path: Path, output_path: Path) -> None:
    """Remove digital signatures and signature fields from a PDF."""
    with pikepdf.open(input_path) as pdf:
        # Remove AcroForm signature fields
        if "/AcroForm" in pdf.Root:
            acroform = pdf.Root["/AcroForm"]

            if "/Fields" in acroform:
                fields = acroform["/Fields"]
                non_sig_fields = []

                for field_ref in fields:
                    field = pdf.get_object(field_ref.objgen)
                    field_type = field.get("/FT")
                    if field_type != pikepdf.Name("/Sig"):
                        non_sig_fields.append(field_ref)

                # Replace field list with only non-signature fields
                acroform["/Fields"] = pikepdf.Array(non_sig_fields)

            # Remove /SigFlags (indicates document has signatures)
            if "/SigFlags" in acroform:
                del acroform["/SigFlags"]

        # Remove signature annotations from each page
        for page in pdf.pages:
            if "/Annots" in page:
                annots = page["/Annots"]
                clean_annots = []
                for annot_ref in annots:
                    annot = pdf.get_object(annot_ref.objgen)
                    subtype = annot.get("/Subtype")
                    if subtype != pikepdf.Name("/Widget") or annot.get("/FT") != pikepdf.Name("/Sig"):
                        clean_annots.append(annot_ref)
                page["/Annots"] = pikepdf.Array(clean_annots)

        # Remove document-level signature permissions (/Perms)
        if "/Perms" in pdf.Root:
            del pdf.Root["/Perms"]

        pdf.save(output_path, linearize=False)


def process_folder(source_folder: Path) -> None:
    """Process all PDFs in source_folder, saving results to 'signert utenID' subfolder."""
    if not source_folder.exists():
        print(f"Error: Folder '{source_folder}' does not exist.")
        sys.exit(1)

    pdf_files = list(source_folder.glob("*.pdf")) + list(source_folder.glob("*.PDF"))

    if not pdf_files:
        print(f"No PDF files found in '{source_folder}'.")
        return

    output_folder = source_folder / "signert utenID"
    output_folder.mkdir(exist_ok=True)
    print(f"Output folder: {output_folder}")

    success_count = 0
    error_count = 0

    for pdf_path in pdf_files:
        output_path = output_folder / pdf_path.name
        print(f"Processing: {pdf_path.name} ...", end=" ", flush=True)
        try:
            remove_signatures(pdf_path, output_path)
            print("done")
            success_count += 1
        except Exception as e:
            print(f"ERROR: {e}")
            error_count += 1

    print(f"\nDone. {success_count} file(s) processed, {error_count} error(s).")


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 remove_signatures.py <folder>")
        print("  <folder>  Path to the folder containing PDF files")
        sys.exit(1)

    source_folder = Path(sys.argv[1]).resolve()
    process_folder(source_folder)


if __name__ == "__main__":
    main()
