import os
import pandas as pd

def merge_excel_files(file_paths, output_dir, common_column=None):
    """
    Merge multiple Excel/CSV files into one.

    Parameters:
        file_paths: list of file paths
        output_dir: directory to save the merged file
        common_column: if provided, merge on that column; otherwise stack rows.

    Returns:
        (success: bool, message: str)
    """
    if not file_paths:
        return False, "No files selected for merging."

    try:
        dfs = []
        for path in file_paths:
            if path.endswith('.csv'):
                df = pd.read_csv(path)
            elif path.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(path)
            else:
                return False, f"Unsupported file format: {path}"

            if df.empty:
                continue
            dfs.append(df)

        if not dfs:
            return False, "All selected files are empty."

        if common_column and common_column in dfs[0].columns:
            merged = dfs[0]
            for df in dfs[1:]:
                if common_column in df.columns:
                    merged = pd.merge(merged, df, on=common_column, how='outer')
                else:
                    merged = pd.concat([merged, df], ignore_index=True)
        else:
            merged = pd.concat(dfs, ignore_index=True)

        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "Merged_Data.xlsx")
        merged.to_excel(output_path, index=False)
        return True, f"Successfully merged {len(file_paths)} files into:\n{output_path}"

    except Exception as e:
        return False, f"Merge failed: {str(e)}"