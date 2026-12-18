import os
import pandas as pd

def search_ids(file_path, column, ids, output_dir):
    """
    Search for specific IDs in an Excel/CSV file and export matching rows.

    Parameters:
        file_path: path to the Excel/CSV file
        column: name of the column to search in
        ids: list of IDs (strings) to search for
        output_dir: directory to save the results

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

        # Clean IDs: strip whitespace, convert to string
        df[column] = df[column].astype(str).str.strip()
        ids_clean = [str(i).strip() for i in ids if str(i).strip()]

        if not ids_clean:
            return False, "No valid IDs provided."

        # Find matches
        matches = df[df[column].isin(ids_clean)]
        not_found = [i for i in ids_clean if i not in df[column].values]

        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "Search_Results.xlsx")
        matches.to_excel(output_path, index=False)

        msg = f"Found {len(matches)} matching rows."
        if not_found:
            msg += f"\nIDs not found: {', '.join(not_found)}"
        msg += f"\nResults saved to: {output_path}"
        return True, msg

    except Exception as e:
        return False, f"Search failed: {str(e)}"