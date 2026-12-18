# Survey Operations Toolkit

A Windows desktop application for preparing client deliverables and processing survey datasets in batches.

## Workflows

### File Management

- **File Organizer** matches spreadsheet rows to files, organizes them into folders, and produces an operation report.
- **Client File Prep** copies local files or downloads dataset links using project-specific filename templates.

### Dataset Workflows

- **Split Dataset** creates a separate file for each value in a selected column. For Excel files it retains cell fonts, fills, borders, alignment, number formats, row heights, and column widths from the first worksheet. CSV files have no formatting. Legacy XLS files are exported as XLSX and use their stored cell values.
- **Merge Datasets** combines multiple Excel or CSV files into one workbook, optionally using a common key.
- **Reconcile Datasets** compares two datasets by key and exports matched, missing, new, and duplicate records with a summary.

For routine filtering, finding IDs, and removing duplicates in a single sheet, use Excel's built-in tools.

## Prepare client-named files

The **Client File Prep** tool creates client-ready copies from a folder of colleague-provided files or downloads files from direct HTTP/HTTPS links in an Excel or CSV dataset. Match local filenames to a dataset column, or select a link column, then build filenames with column placeholders such as `{Client ID}_{Brand}_{Model}`. Spaces and separators in the pattern are preserved. Preview the proposed names before preparing files. Original files are preserved, extensions are retained or inferred from download responses, and a CSV report records each result. Conflicting names are skipped so the client format stays exact. Saved client formats can be reused later.

A ready-to-use example is in `examples/client_file_prep_demo`. Select its `sample_dataset.xlsx` and `original_files` folder to try the two naming patterns described in its README. To generate another copy, run `python -m examples.create_client_file_prep_demo --output <new-folder>` from the project root.

## Team-safe behavior

- Matching is case-insensitive, which suits normal Windows file workflows.
- Blank Excel file-name cells are skipped and recorded.
- Folder names generated from Excel are cleaned of invalid Windows characters.
- A destination inside the source folder is rejected to prevent accidental re-processing.
- Move mode now genuinely moves files; use Copy for a non-destructive first run.

## Run from source

Install Python 3.11 or newer, then run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Build a Windows executable

```powershell
pip install pyinstaller
pyinstaller --noconfirm "Survey_Operations_Toolkit.spec"
```

The application folder is `dist\Survey Operations Toolkit`. Keep the entire folder together.

## Build the setup installer locally

Install [Inno Setup](https://jrsoftware.org/isinfo.php), build the application as shown above, then run

```powershell
iscc installer.iss
```

The setup executable is generated in `dist` and includes Start Menu and optional desktop shortcuts.

## Publish a team update

1. Update `APP_VERSION` in `app/common/version.py`, then commit and push the project.
2. On GitHub, open **Releases** → **Draft a new release**.
3. Create a matching tag, such as `v1.0.8`, add release notes, and publish.
4. Wait for **Build Windows release** to finish. The workflow attaches the installer to the release.

Team members can use **Settings** → **Check for Updates** to check for a newer published version.
