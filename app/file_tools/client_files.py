import re
import shutil
import mimetypes
import urllib.request
from pathlib import Path
from string import Formatter
from urllib.parse import unquote, urlparse

import pandas as pd


INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
COMPOUND_EXTENSIONS = (".tar.gz", ".tar.bz2", ".tar.xz", ".tar.zst", ".tar.lz", ".tar.lzma")
COMMON_MEDIA_EXTENSIONS = {"image/jpeg": ".jpg", "audio/ogg": ".ogg", "audio/mpeg": ".mp3"}


def load_dataset(path, sheet_name=None):
    path = Path(path)
    suffix = path.suffix.casefold()
    if suffix == ".csv":
        dataframe = pd.read_csv(path, dtype=str, keep_default_na=False)
        dataframe.columns = [str(column) for column in dataframe.columns]
        return dataframe
    if suffix in {".xlsx", ".xlsm", ".xls"}:
        dataframe = pd.read_excel(path, sheet_name=sheet_name or 0, dtype=str).fillna("")
        dataframe.columns = [str(column) for column in dataframe.columns]
        return dataframe
    raise ValueError("Choose an Excel workbook or CSV file.")


def get_sheet_names(path):
    if Path(path).suffix.casefold() in {".xlsx", ".xlsm", ".xls"}:
        with pd.ExcelFile(path) as workbook:
            return list(workbook.sheet_names)
    return []


def render_name(template, row):
    """Expand column placeholders while preserving the requested format."""
    parts = list(Formatter().parse(template))
    if any(field == "" or spec or conversion for _, field, spec, conversion in parts if field is not None):
        raise ValueError("Use plain column placeholders such as {Client ID}.")
    fields = [field for _, field, _, _ in parts if field is not None]
    if not fields:
        raise ValueError("Add at least one column placeholder, for example {Client ID}_{Brand}_{Model}.")
    unknown = [field for field in fields if field not in row.index]
    if unknown:
        raise ValueError("Unknown column in name pattern: " + ", ".join(unknown))
    blank = [field for field in fields if not _cell_text(row.get(field))]
    if blank:
        raise ValueError("Blank value in column: " + ", ".join(dict.fromkeys(blank)))

    raw = "".join(literal + (_cell_text(row.get(field)) if field is not None else "")
                  for literal, field, _, _ in parts)
    if not raw or raw in {".", ".."}:
        raise ValueError("The selected columns produced an empty filename.")
    if INVALID_FILENAME_CHARS.search(raw) or raw.endswith((" ", ".")):
        raise ValueError("The filename contains characters Windows cannot use.")
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if raw.upper().split(".", 1)[0] in reserved:
        raise ValueError("The filename is reserved by Windows.")
    if len(raw) > 240:
        raise ValueError("The filename is too long.")
    return raw


def build_local_plan(dataframe, source_folder, match_column, name_template, output_folder=None):
    if not str(source_folder).strip():
        raise ValueError("Choose a folder containing the files.")
    source = Path(source_folder).expanduser().resolve()
    if not source.is_dir():
        raise ValueError("Choose an existing folder containing the files.")
    if match_column not in dataframe.columns:
        raise ValueError("Choose a valid column for matching source filenames.")

    output = Path(output_folder).expanduser().resolve() if output_folder else None
    nested_output = output if output and source in output.parents else None
    index = {}
    for file_path in source.rglob("*"):
        if not file_path.is_file():
            continue
        if nested_output and nested_output in file_path.parents:
            continue
        stem, _ = _split_filename(file_path.name)
        stem_key = stem.casefold()
        name_key = file_path.name.casefold()
        index.setdefault(stem_key, []).append(file_path)
        if name_key != stem_key:
            index.setdefault(name_key, []).append(file_path)

    plan = []
    for row_number, (_, row) in enumerate(dataframe.iterrows(), start=2):
        source_key = _cell_text(row.get(match_column))
        source_key = Path(source_key).name.casefold() if source_key else ""
        candidates = index.get(source_key, []) if source_key else []
        try:
            base_name = render_name(name_template, row)
            name_error = ""
        except ValueError as error:
            base_name, name_error = "", str(error)
        if not source_key:
            status = "Skipped: blank match value"
        elif not candidates:
            status = "Not found"
        elif name_error:
            status = "Invalid name: " + name_error
        else:
            status = f"Ready ({len(candidates)} file{'s' if len(candidates) != 1 else ''})"
        for source_path in candidates or [None]:
            extension = _split_filename(source_path.name)[1] if source_path else ""
            plan.append({
                "row": row_number,
                "source": str(source_path) if source_path else source_key,
                "name": f"{base_name}{extension}" if base_name else "",
                "status": status,
                "path": source_path,
            })
    return _mark_conflicts(plan, output_folder)


def build_download_plan(dataframe, url_column, name_template, output_folder=None):
    if url_column not in dataframe.columns:
        raise ValueError("Choose a valid column containing download links.")
    plan = []
    for row_number, (_, row) in enumerate(dataframe.iterrows(), start=2):
        url = _cell_text(row.get(url_column))
        try:
            base_name = render_name(name_template, row)
            name_error = ""
        except ValueError as error:
            base_name, name_error = "", str(error)
        parsed = urlparse(url)
        if not url:
            status = "Skipped: blank link"
        elif parsed.scheme.casefold() not in {"http", "https"} or not parsed.netloc:
            status = "Invalid link: expected HTTP or HTTPS"
        elif name_error:
            status = "Invalid name: " + name_error
        else:
            status = "Ready to download"
        filename = unquote(Path(parsed.path).name) if parsed.path else ""
        _, extension = _split_filename(filename)
        plan.append({
            "row": row_number,
            "source": url or "(blank link)",
            "name": f"{base_name}{extension}" if base_name else "",
            "status": status,
            "url": url,
            "extension": extension,
        })
    return _mark_conflicts(plan, output_folder)


def _mark_conflicts(plan, output_folder=None):
    """Flag conflicting names so client formats remain exact."""
    counts = {}
    for item in plan:
        if item["status"].startswith("Ready"):
            key = item["name"].casefold()
            counts[key] = counts.get(key, 0) + 1
    output = Path(output_folder).expanduser() if output_folder else None
    for item in plan:
        if not item["status"].startswith("Ready"):
            continue
        if counts[item["name"].casefold()] > 1:
            item["status"] = "Conflict: duplicate proposed filename"
        elif output and (output / item["name"]).exists():
            item["status"] = "Conflict: output file already exists"
    return plan


def execute_plan(plan, output_folder, mode, timeout=45):
    output = Path(output_folder).expanduser()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for item in plan:
        result = {key: item.get(key, "") for key in ("row", "source", "name", "status")}
        if not str(item.get("status", "")).startswith(("Ready", "Ready to download")):
            results.append(result)
            continue
        try:
            if mode == "local":
                target = output / item["name"]
                with Path(item["path"]).open("rb") as source:
                    _write_new_file(source, target)
                try:
                    shutil.copystat(item["path"], target)
                except OSError:
                    pass
            else:
                request = urllib.request.Request(
                    item["url"], headers={"User-Agent": "SurveyOperationsToolkit/1.0"}
                )
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    filename = item["name"]
                    if not item.get("extension"):
                        response_name = response.headers.get_filename() or ""
                        _, extension = _split_filename(response_name)
                        if not extension:
                            content_type = response.headers.get_content_type()
                            extension = COMMON_MEDIA_EXTENSIONS.get(content_type) or mimetypes.guess_extension(content_type) or ""
                        filename += extension
                    target = output / filename
                    _write_new_file(response, target)
            result["name"] = target.name
            result["status"] = "Copied" if mode == "local" else "Downloaded"
        except FileExistsError:
            result["status"] = "Conflict: output file already exists"
        except Exception as error:
            result["status"] = f"Failed: {error}"
        results.append(result)

    report = output / "client_file_prep_report.csv"
    counter = 1
    while report.exists():
        report = output / f"client_file_prep_report_{counter}.csv"
        counter += 1
    pd.DataFrame(results).to_csv(report, index=False, encoding="utf-8-sig")
    return results, report


def _write_new_file(source, target):
    with target.open("xb") as handle:
        try:
            shutil.copyfileobj(source, handle)
        except Exception:
            handle.close()
            target.unlink(missing_ok=True)
            raise


def _split_filename(filename):
    for extension in COMPOUND_EXTENSIONS:
        if filename.casefold().endswith(extension):
            return filename[:-len(extension)], filename[-len(extension):]
    path = Path(filename)
    return path.stem, path.suffix


def _cell_text(value):
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()
