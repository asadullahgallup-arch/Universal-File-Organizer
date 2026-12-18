import os
import pandas as pd

def filter_data(file_path, column, operator, value, output_dir):
    """
    Filter rows in an Excel/CSV file based on a column condition.

    Parameters:
        file_path: path to the input file
        column: column to apply the filter on
        operator: one of 'equals', 'not equals', 'contains', 'greater than', 'less than', 'starts with'
        value: comparison value (string, number)
        output_dir: directory to save the filtered file

    Returns:
        (success: bool, message: str)
    """
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path)
        else:
            return False, "Unsupported file format."

        if column not in df.columns:
            return False, f"Column '{column}' not found."

        col = df[column].astype(str).str.strip()
        value = str(value).strip()

        if operator == "equals":
            filtered = df[col == value]
        elif operator == "not equals":
            filtered = df[col != value]
        elif operator == "contains":
            filtered = df[col.str.contains(value, case=False, na=False)]
        elif operator == "greater than":
            try:
                numeric_col = pd.to_numeric(df[column], errors='coerce')
                filtered = df[numeric_col > float(value)]
            except ValueError:
                return False, "Cannot compare non-numeric values with 'greater than'."
        elif operator == "less than":
            try:
                numeric_col = pd.to_numeric(df[column], errors='coerce')
                filtered = df[numeric_col < float(value)]
            except ValueError:
                return False, "Cannot compare non-numeric values with 'less than'."
        elif operator == "starts with":
            filtered = df[col.str.startswith(value, na=False)]
        else:
            return False, f"Unknown operator: {operator}"

        os.makedirs(output_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(file_path))[0]
        output_path = os.path.join(output_dir, f"{base}_Filtered.xlsx")
        filtered.to_excel(output_path, index=False)

        return True, (
            f"Filtered {len(df)} rows → {len(filtered)} rows matched.\n"
            f"Saved to: {output_path}"
        )

    except Exception as e:
        return False, f"Filter failed: {str(e)}"