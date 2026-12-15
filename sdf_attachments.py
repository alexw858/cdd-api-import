"""
Attachment checks for SDF uploads
"""

import os
import re
import shutil
import tempfile
import zipfile

from config import logger, ANALYTICAL_FILE_FIELDS

# matches "<Field Name>" header line for all headers to search for attachment file name headers later
FIELD_HEADER = re.compile(r"^>\s*<(.+?)>")

def extract_attachment_names(sdf_lines):
    """
    Returns {file_name: [(record_num, record_name, field_name), ...]} for every
    non-empty value in the fields listed in ANALYTICAL_FILE_FIELDS.
    """

    wanted = set(ANALYTICAL_FILE_FIELDS)
    found = {}

    record_num = 0
    record_name = ""
    at_record_start = True
    current_field = None

    for line in sdf_lines:
        stripped = line.strip()

        if at_record_start:
            record_num += 1
            record_name = stripped
            at_record_start = False
            current_field = None
            continue

        if stripped == "$$$$":
            at_record_start = True
            current_field = None
            continue

        if line.startswith(">"):
            match = FIELD_HEADER.match(line)
            current_field = match.group(1) if match else None
            continue

        if current_field in wanted:
            if stripped:
                # each non-blank line under the field header is treated as one file name
                found.setdefault(stripped, []).append((record_num, record_name, current_field))
            else:
                current_field = None # a blank line ends the field's value

    return found

def check_attachments(sdf_lines, sdf_path):
    """
    Verifies every referenced attachment exists in the same folder as the SDF.  
    Returns the list of attachment paths (empty if the SDF references none).  
    Raises ValueError listing the problems otherwise.
    """

    names = extract_attachment_names(sdf_lines=sdf_lines)
    if not names:
        return[]

    folder = os.path.dirname(os.path.abspath(sdf_path))
    attachment_paths = []
    problems = []

    for name, refs in names.items():
        record_num, record_name, field = refs[0]
        where = f"record {record_num} ('{record_name}'), field '{field}'"

        # file names typed into an SDF are untrusted: accept plain names only, not full or partial file paths
        if "/" in name or "\\" in name or ":" in name:
            problems.append(f" '{name}': must be a plain file name, not a path ({where})")
            continue

        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            problems.append(f" '{name}': not found in the user's folder ({where})")
            continue

        attachment_paths.append(path)

    if problems:
        shown = problems[:10]
        extra = f"\n ...and {len(problems) - 10} more" if len(problems) > 10 else ""
        raise ValueError(
            f"{len(problems)} attachment problem(s) in {os.path.basename(sdf_path)}:\n"
            + "\n".join(shown) + extra
        )

    logger.info(f"Attachment check passed: {len(attachment_paths)} file(s) referenced")
    return attachment_paths

def build_upload_zip(sdf_path, attachment_paths):
    """
    Zips the SDF plus its attachments (all at the top level of the zip) into a 
    temporary folder and returns the zip folder's path.  The caller must delete it with 
    cleanup_upload_zip() when done.
    """
    zip_name = os.path.splitext(os.path.basename(sdf_path))[0] + ".zip"
    temp_dir = tempfile.mkdtemp(prefix="cdd_upload_")
    zip_path = os.path.join(temp_dir, zip_name)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(sdf_path, arcname=os.path.basename(sdf_path))
        for path in attachment_paths:
            zf.write(path, arcname=os.path.basename(path))

    logger.info(f"Built upload zip with {len(attachment_paths)} attachment(s): {zip_name}")
    return zip_path

def cleanup_upload_zip(zip_path):
    """Removes the temp folder created by build_upload_zip()."""
    shutil.rmtree(os.path.dirname(zip_path), ignore_errors=True)