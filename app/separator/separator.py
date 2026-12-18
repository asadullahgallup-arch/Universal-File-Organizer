from pathlib import Path

import pandas as pd

from app.separator.excel_split import split_excel


def get_file_columns(file_path):
    """Read the first row of a CSV or Excel file."""
    path = Path(file_path)
    if not path.is_file() or path.suffix.lower() not in (".csv", ".xlsx", ".xls"):
        return []
    try:
        if path.suffix.lower() == ".csv":
            frame = pd.read_csv(path, nrows=0)
        else:
            frame = pd.read_excel(path, nrows=0)
        return [str(column) for column in frame.columns]
    except Exception:
        return []


def split_file_by_column(file_path, target_column, output_dir):
    """Split a dataset, retaining Excel cell styles and worksheet dimensions."""
    path = Path(file_path)
    if not path.is_file():
        return False, "Selected master file does not exist."
    if path.suffix.lower() not in (".csv", ".xlsx", ".xls"):
        return False, "Unsupported file format. Please use CSV, XLSX, or XLS."

    try:
        column_name = "".join(c for c in str(target_column) if c.isalnum() or c in " _-").strip() or "Column"
        destination = Path(output_dir) / f"Separated_{column_name}_Files"
        if path.suffix.lower() != ".csv":
            count = split_excel(path, target_column, destination)
        else:
            frame = pd.read_csv(path)
            if target_column not in frame.columns:
                return False, f"Column '{target_column}' not found."
            destination.mkdir(parents=True, exist_ok=True)
            values = frame[target_column].dropna().unique()
            for value in values:
                name = "".join(c for c in str(value) if c.isalnum() or c in " _-").strip() or "Unnamed"
                output = destination / f"{name}_Division.csv"
                counter = 2
                while output.exists():
                    output = destination / f"{name}_Division_{counter}.csv"
                    counter += 1
                frame[frame[target_column] == value].to_csv(output, index=False)
            count = len(values)
        return True, f"Successfully split data into {count} files inside:\n{destination}"
    except Exception as error:
        return False, f"Could not split the file: {error}"
