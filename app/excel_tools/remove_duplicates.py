import os
import pandas as pd

def remove_duplicates(file_path, output_dir, columns=None, keep='first'):
    """
    Remove duplicate rows from an Excel/CSV file.

    Parameters:
        file_path: path to the input file
        output_dir: directory to save the cleaned file
        columns: list of column names to check for duplicates (if None, all columns)
        keep: 'first' (keep first occurrence), 'last', or False (drop all)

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

        original_count = len(df)
        if columns:
            # Keep only columns that exist
            valid_cols = [col for col in columns if col in df.columns]
            if not valid_cols:
                return False, "None of the specified columns exist in the file."
            df = df.drop_duplicates(subset=valid_cols, keep=keep)
        else:
            df = df.drop_duplicates(keep=keep)

        removed_count = original_count - len(df)

        os.makedirs(output_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(file_path))[0]
        output_path = os.path.join(output_dir, f"{base}_NoDuplicates.xlsx")
        df.to_excel(output_path, index=False)

        return True, f"Removed {removed_count} duplicate rows. Clean file saved to:\n{output_path}"

    except Exception as e:
        return False, f"Remove duplicates failed: {str(e)}"