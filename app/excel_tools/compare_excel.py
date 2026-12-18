import os
import pandas as pd

def compare_excel_files(file_a, file_b, key_column, output_dir):
    """
    Compare two Excel files and generate analysis reports.

    Parameters:
        file_a: path to the first Excel file (reference list)
        file_b: path to the second Excel file (comparison list)
        key_column: column used for matching (must exist in both files)
        output_dir: directory to save the report files

    Returns:
        (success: bool, message: str)
    """
    try:
        # Read both files
        def read_dataset(path):
            return pd.read_csv(path) if os.path.splitext(path)[1].lower() == ".csv" else pd.read_excel(path)

        df_a = read_dataset(file_a)
        df_b = read_dataset(file_b)

        if key_column not in df_a.columns:
            return False, f"Column '{key_column}' not found in the first file."
        if key_column not in df_b.columns:
            return False, f"Column '{key_column}' not found in the second file."

        # Clean blank IDs
        df_a = df_a[df_a[key_column].notna()]
        df_b = df_b[df_b[key_column].notna()]

        # Convert to string for reliable set operations
        ids_a = set(df_a[key_column].astype(str))
        ids_b = set(df_b[key_column].astype(str))

        # Find duplicates in file B
        duplicates = df_b[df_b.duplicated(key_column, keep=False)]

        # Matched / Missing / New
        matched_ids = ids_a.intersection(ids_b)
        missing_ids = ids_a - ids_b
        new_ids = ids_b - ids_a

        matched = df_b[df_b[key_column].astype(str).isin(matched_ids)]
        missing = df_a[df_a[key_column].astype(str).isin(missing_ids)]
        new = df_b[df_b[key_column].astype(str).isin(new_ids)]

        os.makedirs(output_dir, exist_ok=True)

        # Save results
        matched.to_excel(os.path.join(output_dir, "Matched.xlsx"), index=False)
        missing.to_excel(os.path.join(output_dir, "Missing.xlsx"), index=False)
        new.to_excel(os.path.join(output_dir, "New.xlsx"), index=False)
        duplicates.to_excel(os.path.join(output_dir, "Duplicates.xlsx"), index=False)

        # Summary report
        summary = pd.DataFrame({
            "Result": ["Matched", "Missing", "New", "Duplicate IDs"],
            "Count": [len(matched), len(missing), len(new), len(duplicates)]
        })
        summary.to_excel(os.path.join(output_dir, "Summary.xlsx"), index=False)

        return True, (
            f"Comparison complete.\n"
            f"Matched: {len(matched)} | Missing: {len(missing)} | "
            f"New: {len(new)} | Duplicates: {len(duplicates)}\n"
            f"Reports saved to: {output_dir}"
        )

    except Exception as e:
        return False, f"Comparison failed: {str(e)}"