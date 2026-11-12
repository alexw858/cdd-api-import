import os
from config import logger

# opens and reads the SDF file
def load_sdf(filename):
    if not os.path.exists(filename):
        msg = f"SDF file not found: '{filename}'."
        logger.error(msg)
        raise FileNotFoundError(msg)
    with open(filename, "r") as f:
        return f.read().splitlines()

def check_v3000_format(sdf_lines):
    """
    Verifies every structure in the SDF is V3000.  Raises ValueError listing
    the offending record if any are any other format (eg V2000).
    """
    lines = sdf_lines

    bad_records = []
    record_num = 0 # running counter of chemical position
    record_start = 0

    # sentinel "$$$$" ensures the final record is checked even if the file
    # doesn't end with a terminator
    #loop through sdf lines until hitting "$$$$" delimiter
    for i, line in enumerate(lines + ["$$$$"]):
        if line.strip() != "$$$$":
            continue

        # use position of i (index of where delimiter is) to grab records from record start to that point, then set record start to be 1 after i for next iteration
        record_lines = lines[record_start:i]
        record_start = i + 1

        if not any(l.strip() for l in record_lines):
            continue #emty chunk, eg. trailing blank lines after the last $$$$

        record_num += 1
        name = record_lines[0].strip() if record_lines else ""

        # because mol version info is on line 4, record must be at least 4 lines- prevents potential IndexError later.  Anything shorter is an invalid record.
        if len(record_lines) < 4:
            bad_records.append((record_num, name, "too short to contain a counts line"))
            continue

        counts_line = record_lines[3].rstrip() #grab 4th line of the record for the counts line, which contains molfile version tag
        if not counts_line.endswith("V3000"): #counts_line must end with "V3000", or else will be filed in bad_records list and will not be processed
            parts = counts_line.split()
            found_version = parts[-1] if parts else "(blank line)"
            bad_records.append((record_num, name, f"found {found_version}, expected V3000"))

    if bad_records:
        shown = bad_records[:10]
        details = "\n".join(
            f"Record {n} ('{name}'): {reason}" for n, name, reason in shown
        )
        extra = f"\n and {len(bad_records) - 10} more" if len(bad_records) > 10 else ""
        raise ValueError(
            f"{len(bad_records)} of {record_num} structure(s) are not V3000 format. "
            f"All structures must be V3000.\n{details}{extra}"
        )

    logger.info(f"V3000 format check passed for all {record_num} structure(s)")



# ID/Barcode/chemical name mismatch validation
def check_sdf(sdf_contents):

    idNames = []
    barcodeNames = []
    chemNames = []

    for i, line in enumerate(sdf_contents):
        if line.strip() == ">  <ID>":
            idName = sdf_contents[i+1]
            idNames.append(idName)

        if line.strip() == ">  <Barcode>":
            barcodeName = sdf_contents[i+1]
            barcodeNames.append(barcodeName)

        if line.strip() == ">  <Chemical name>":
            chemName = sdf_contents[i+1]
            chemNames.append(chemName)

    for id_val, barcode_val, name_val in zip(idNames, barcodeNames, chemNames):
        if id_val != barcode_val:
            msg = f"ID/Barcode mismatch found: ID '{id_val}' does not match Barcode '{barcode_val}' for chemical '{name_val}'.  Please correct before proceeding."
            logger.error(msg)
            raise Exception(msg)

    #ensure all structures are in V3000 format, or else do not upload the file
    check_v3000_format(sdf_lines=sdf_contents)

# finds and validates project name
def extract_project_name(sdf_contents):
    projectNames = []

    for i, line in enumerate(sdf_contents):
        if line.strip() == ">  <Project name>":
            projectName = sdf_contents[i+1]
            projectNames.append(projectName)

    if len(set(projectNames)) == 1:
        projectName = projectNames[0]
        print(f"Project name found: {projectName}")
        return projectName
    else:
        msg = f"Mixed project names found in SDF file: {set(projectNames)}"
        logger.error(msg)
        raise Exception(msg)