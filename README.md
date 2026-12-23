# CDD-API-Import

Python automation for importing SDF files into CDD Vault through its REST API, built for a multi-user research department.  Each user drops their SDF files (and optional analytical files such as PDFs or images) into their own folder on a shared drive.  A scheduled run then validates every file, uploads it with that user's own API key, and emails the user a status update with the run log attached.

CDD Vault locks down parts of the vault during imports and processes one SDF import at a time, so the goal is to run uploads during off-hours instead of disrupting processes during work hours.

## Table of contents

- [How it works](#how-it-works)
- [Validation checks](#validation-checks)
- [Repository layout](#repository-layout)
- [Prerequisites](#prerequisites)
- [Setup](#setup)
    - [Configuration reference](#configuration-reference)
    - [Onboarding users](#onboarding-users)
- [Shared folder layout](#shared-folder-layout)
- [SDF requirements](#sdf-requirements)
- [How to run](#how-to-run)
- [Email notifications](#email-notifications)
- [Logging](#logging)
- [Security notes](#security-notes)
- [Work in progress](#work-in-progress)
- [License](#license)

## How it works

1. **Onboard users** (one time per user): store the user's API key in Windows Credential Manager with `add_user_credentials.py`.  See [Onboarding users](#onboarding-users).
2. **Discover**: scans the shared folder.  Each subfolder name is a username, and every .sdf file in it is queued for that user.
3. **Credentials**: looks up that user's API key in Windows Credential Manager
4. **Validate**: checks each SDF before anything is sent to CDD.  See [Validation checks](#validation-checks).
5. **Upload**: posts the SDF to CDD with the configured mapping template.  If the SDF references analytical files, the script zips them together with the SDF automatically and uploads the zip.
6. **Notify**: emails the user in the result with the log file attached.  See [Email notifications](#email-notifications).

A failure in one file never stops the rest of the run, and everything is written to a log file.

## Validation checks

- **Format**: every structure must be V3000.  V2000 or any other format fails the whole file, and the error lists the offending records.
- **Project**: the project field in the SDF is matched to a CDD project by name, with the numeric project ID as a fallback.  A project that matches neither fails the file, and the error message names the unknown project.
- **Mapping template**: the configured template must exist in the vault.
- **Attachments**: every file named in the configured analytical file-name fields in the SDF must exist in the user's folder.  Only plain file names are accepted, not file paths.  See [SDF requirements](#sdf-requirements).

## Repository layout

| File | Purpose |
|---|---|
| `import_chemicals.py` | Main entry point: discovers users and files, then processes each one |
| `add_user_credentials.py` | One-time onboarding script for adding users' API keys |
| `cdd_client.py` | CDD API calls and project/ mapping template resolution |
| `config.py` | Loads settings from `.env` and configures logging |
| `credential_utils.py` | Reads and writes API keys in Windows Credential Manager |
| `email_utils.py` | Status emails: internal SMTP relay first, fallback account second |
| `file_discovery.py` | Scans the shared folder for users and their SDF files |
| `sdf_attachments.py` | Finds, validates, and zips analytical files referenced by an SDF |
| `sdf_processor.py` | Runs the full validate, upload, and notify flow for one SDF |
| `sdf_utils.py` | Loads SDF files and runs format, project, and structure checks |

## Prerequisites

- Windows (API keys are stored with Windows Credential Manager through `keyring`)
- Python 3.14.7 or newer, with packages pinned in `requirements.txt`
- A CDD API key for each user, and access to the shared folder
- In CDD: a mapping template for SDF imports, and (for analytical files) file-type batch fields defined by a vault administrator, with the file-name columns mapped to them in the template

## Setup

1. Install Python 3.14.7 or newer (check with `python --version`).
2. Clone the repo from Github: https://github.com/alexw858/cdd-api-import
3. Create a virtual environment:
    `python -m venv .venv`
4. Install dependencies:
    `pip install -r requirements.txt`
5. Create a `.env` file in the project directory (it is git-ignored, so never commit it).  See the [Configuration reference](#configuration-reference) below.  Example with placeholders:

    ```dotenv
    CDD_VAULT_ID=<vault id>
    MAPPING_TEMPLATE=<mapping template name>
    SHARED_FOLDER=<path to shared folder>
    EMAIL_DOMAIN=<@your domain>
    ANALYTICAL_FILE_FIELDS=<file name field 1>,<file name field 2>,...

    # preferred email method: internal SMTP relay (no login, typically set up by IT department)
    RELAY_HOST=<relay hostname>
    RELAY_PORT=25
    RELAY_FROM=<sender address> (set this to whatever you want, using the full email address; eg. uploads-noreply@your-domain)

    # optional fallback email account (any SMTP provider)
    FALLBACK_SMTP_HOST=<host> (eg. smtp.gmail.com)
    FALLBACK_SMTP_PORT=<port> (eg. 587)
    FALLBACK_SMTP_USER=<your email account>
    FALLBACK_SMTP_PASSWORD=<your app password>
    ```

    Enter all vaules unquoted.  Quotes in a `.env` file change how backslashes in a path are read.

6. Add each user's API key (See [Onboarding users](#onboarding-users)).

### Configuration reference

| Variable | Purpose |
|---|---|
| `CDD_VAULT_ID` | The vault to import into (usually a 4-digit number) |
| `MAPPING_TEMPLATE` | Name of the CDD mapping template used for imports (create this within CDD) |
| `SHARED_FOLDER` | Root folder containing one subfolder per user (see [Shared folder layout](#shared-folder-layout)) |
| `EMAIL_DOMAIN` | Appended to the username to form the user's email address |
| `ANALYTICAL_FILE_FIELDS` | Comma-separated SDF field names that hold analytical file names, exactly as they appear in the SDF |
| `RELAY_HOST`, `RELAY_PORT`, `RELAY_FROM` | Internal SMTP relay settings (tried first) |
| `FALLBACK_SMTP_HOST`, `FALLBACK_SMTP_PORT`, `FALLBACK_SMTP_USER`, `FALLBACK_SMTP_PASSWORD` | Optional fallback account, used only if the relay fails or is not configured |

API keys are not stored in `.env`.  They live in Windows Credential Manager.

### Onboarding users

Run once per new user:

`python add_user_credentials.py`

This will ask for the username (which must match the user's folder name in the shared folder) and their API key.  The key is checked against the vault first, and only stored if the check succeeds.

## Shared folder layout

```
<SHARED_FOLDER>/
    jsmith/
        compounds_batch1.sdf
        lcms_report.pdf
        nmr_spectrum.png
    lkim
        new_compounds_batch1.sdf
```

The folder name is the username.  It is also the key for the user's stored API key and the prefix of their email address (`jsmith` becomes `jsmith@<EMAIL_DOMAIN>`).

## SDF requirements

- All structures in V3000 format.
- A project field containing the CDD project name or numeric project ID.
- Optional: one or more of the configured analytical file-name fields (see `ANALYTICAL_FILE_FIELDS` in the [Configuration reference](#configuration-reference)), each naming a file in the same folder as the SDF.  A field with no file is simply omitted.  Other fields, including the "File URL" fields CDD adds when exporting an already-uploaded SDF, are ignored.


## How to run

`python import_chemicals.py`

This tool is designed to run unattended through Windows Task Scheduler on a fixed, on-campus machine (setup is in progress, see [Work in progress](#work-in-progress)).  Notes for scheduling:

- The scheduled task must run as the same Windows account that stored the credentials, since Credential Manager entries belong to one account.
- The machine needs access to the shared folder, and the internal SMTP relay only accepts connections from an authorized machine (typically an IT department would handle this).
- Use absolute paths in the task's configuration so it does not depend on the working directory.

## Email notifications

Status emails go out through the internal SMTP relay first.  If that fails or is not configured, the optional fallback is tried.  The run log is attached to each email.  Relay and fallback settings are listed in the [Configuration reference](#configuration-reference).

## Logging

Output goes to the console and to `cdd_import.log`, which is appended to on every run.  Each run is bookended with start and end markers, with a divider after each user for better organization and ease in locating issues.

## Security notes

- API keys are never stored in the repo or in `.env`.
- `.env` must stay out of version control.
- File names read from an SDF are checked so they cannot point outside the user's own folder.

## Work in progress

- **Import status tracking**: currently a run reports success once CDD accepts the upload.  Status polling to confirm the final committed state is being worked on.
- **Archiving processed files**: in progress.  Until this is updated, files stay in the user's folder after upload, and re-uploading the same compounds may create new batches in CDD (if duplicate batch ID's are allowed in the vault)
- **Consolidated status emails**: currently one email is sent per file.  A single summary per user is in progress.
- **Scheduled runs**: Windows Task Scheduler setup is in progress.
- **Modifying of existing batches**: modifying existing data in the vault, including adding analytical files, is being worked on.

## License
This project is internal work product. Please contact Alex Wooten before reusing or redistributing.