import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.separator.separator import get_file_columns, split_file_by_column


class ExcelSplitTests(unittest.TestCase):
    def test_preserves_styles_and_dimensions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Survey"
            sheet.append(["Group", "Name", "Amount"])
            sheet.append(["A", "First", 12.5])
            sheet.append(["B", "Second", 25])
            sheet.append(["A", "Third", 30])
            edge = Side(style="thin", color="FF112233")
            for cell in sheet[1]:
                cell.font = Font(name="Arial", bold=True, color="FFFFFFFF")
                cell.fill = PatternFill("solid", fgColor="FF225588")
                cell.border = Border(left=edge, right=edge, top=edge, bottom=edge)
                cell.alignment = Alignment(horizontal="center", wrap_text=True)
            sheet["C2"].number_format = "0.00"
            sheet.column_dimensions["B"].width = 32
            sheet.row_dimensions[1].height = 34
            sheet.row_dimensions[4].height = 27
            sheet.freeze_panes = "B2"
            workbook.save(source)

            self.assertEqual(get_file_columns(source), ["Group", "Name", "Amount"])
            success, message = split_file_by_column(source, "Group", root)
            self.assertTrue(success, message)
            output = load_workbook(root / "Separated_Group_Files" / "A_Division.xlsx")
            result = output.active
            self.assertEqual(list(result.values), [
                ("Group", "Name", "Amount"), ("A", "First", 12.5), ("A", "Third", 30)
            ])
            self.assertTrue(result["A1"].font.bold)
            self.assertEqual(result["A1"].fill.fgColor.rgb, "FF225588")
            self.assertEqual(result["A1"].border.bottom.style, "thin")
            self.assertEqual(result["A1"].alignment.horizontal, "center")
            self.assertEqual(result["C2"].number_format, "0.00")
            self.assertEqual(result.column_dimensions["B"].width, 32)
            self.assertEqual(result.row_dimensions[1].height, 34)
            self.assertEqual(result.row_dimensions[3].height, 27)
            self.assertEqual(result.freeze_panes, "B2")
            output.close()

    def test_csv_still_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.csv"
            source.write_text("Group,Name\nA,First\nB,Second\n", encoding="utf-8")
            success, message = split_file_by_column(source, "Group", root)
            self.assertTrue(success, message)
            self.assertTrue((root / "Separated_Group_Files" / "A_Division.csv").is_file())

    def test_merged_cells_and_relative_formulas(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(["Group", "Value", "Calculated", "Notes", ""])
            sheet.merge_cells("D1:E1")
            sheet["D1"] = "Notes"
            sheet.append(["B", 2, "=B2*2"])
            sheet.append(["A", 3, "=B3*2"])
            workbook.save(source)
            success, message = split_file_by_column(source, "Group", root)
            self.assertTrue(success, message)
            result = load_workbook(root / "Separated_Group_Files" / "A_Division.xlsx")
            self.assertIn("D1:E1", str(result.active.merged_cells))
            self.assertEqual(result.active["C2"].value, "=B2*2")
            result.close()


if __name__ == "__main__":
    unittest.main()
