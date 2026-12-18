"""Split the first worksheet while retaining cell and layout formatting."""

from collections import OrderedDict
from copy import copy
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formula.translate import Translator, TranslatorError
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def _copy_style(source, destination):
    if source.has_style:
        destination.font = copy(source.font)
        destination.fill = copy(source.fill)
        destination.border = copy(source.border)
        destination.alignment = copy(source.alignment)
        destination.number_format = source.number_format
        destination.protection = copy(source.protection)


def _legacy_workbook(path):
    """Read common formatting from an Excel 97–2003 workbook."""
    import xlrd

    book = xlrd.open_workbook(str(path), formatting_info=True)
    sheet = book.sheet_by_index(0)
    workbook = Workbook()
    target = workbook.active
    target.title = sheet.name

    def color(index):
        rgb = book.colour_map.get(index)
        return "FF%02X%02X%02X" % rgb if rgb else None

    border_names = {
        1: "thin", 2: "medium", 3: "dashed", 4: "dotted", 5: "thick",
        6: "double", 7: "hair", 8: "mediumDashed", 9: "dashDot",
        10: "mediumDashDot", 11: "dashDotDot", 12: "mediumDashDotDot",
        13: "slantDashDot",
    }
    styles = {}
    for index, xf in enumerate(book.xf_list):
        font = book.font_list[xf.font_index]
        alignment = xf.alignment
        background = xf.background
        border = xf.border
        sides = {}
        for edge in ("left", "right", "top", "bottom"):
            kind = getattr(border, edge + "_line_style")
            sides[edge] = Side(style=border_names.get(kind),
                               color=color(getattr(border, edge + "_colour_index")))
        fmt = book.format_map.get(xf.format_key)
        styles[index] = (
            Font(name=font.name, size=font.height / 20, bold=bool(font.bold),
                 italic=bool(font.italic), color=color(font.colour_index),
                 strike=bool(font.struck_out),
                 underline={1: "single", 2: "double", 33: "singleAccounting",
                            34: "doubleAccounting"}.get(font.underline_type)),
            PatternFill(patternType="solid", fgColor=color(background.pattern_colour_index) or "FFFFFFFF")
            if background.fill_pattern == 1 else PatternFill(),
            Border(**sides),
            Alignment(horizontal={1: "left", 2: "center", 3: "right", 4: "fill",
                                  5: "justify", 6: "centerContinuous", 7: "distributed"}.get(alignment.hor_align),
                      vertical={0: "top", 1: "center", 2: "bottom", 3: "justify",
                                4: "distributed"}.get(alignment.vert_align),
                      wrap_text=bool(alignment.text_wrapped),
                      text_rotation=alignment.rotation if alignment.rotation <= 90 else 0),
            fmt.format_str if fmt else "General",
        )
    for row in range(sheet.nrows):
        for col in range(sheet.ncols):
            cell = sheet.cell(row, col)
            value = cell.value
            if cell.ctype == xlrd.XL_CELL_DATE:
                value = xlrd.xldate_as_datetime(value, book.datemode)
            elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                value = bool(value)
            elif cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                value = None
            elif cell.ctype == xlrd.XL_CELL_ERROR:
                value = xlrd.error_text_from_code.get(value, "#VALUE!")
            dest = target.cell(row + 1, col + 1, value)
            font, fill, border, alignment, number_format = styles[sheet.cell_xf_index(row, col)]
            dest.font, dest.fill, dest.border = copy(font), copy(fill), copy(border)
            dest.alignment, dest.number_format = copy(alignment), number_format
    for col, dimension in sheet.colinfo_map.items():
        target.column_dimensions[get_column_letter(col + 1)].width = dimension.width / 256
        target.column_dimensions[get_column_letter(col + 1)].hidden = bool(dimension.hidden)
    for row, dimension in sheet.rowinfo_map.items():
        if dimension.height:
            target.row_dimensions[row + 1].height = dimension.height / 20
        target.row_dimensions[row + 1].hidden = bool(dimension.hidden)
    for rlo, rhi, clo, chi in sheet.merged_cells:
        target.merge_cells(start_row=rlo + 1, end_row=rhi, start_column=clo + 1, end_column=chi)
    book.release_resources()
    return workbook


def _write_group(source, rows, destination):
    workbook = Workbook()
    workbook.loaded_theme = source.parent.loaded_theme
    workbook.epoch = source.parent.epoch
    target = workbook.active
    target.title = source.title
    target.sheet_format = copy(source.sheet_format)
    target.sheet_properties = copy(source.sheet_properties)
    target.sheet_view.showGridLines = source.sheet_view.showGridLines
    if source.freeze_panes:
        target.freeze_panes = source.freeze_panes

    for key, dimension in source.column_dimensions.items():
        new_dimension = copy(dimension)
        new_dimension.parent = target
        new_dimension._style = None
        _copy_style(dimension, new_dimension)
        target.column_dimensions[key] = new_dimension

    row_map = {old: new for new, old in enumerate(rows, 1)}
    for old_row, new_row in row_map.items():
        if old_row in source.row_dimensions:
            dimension = source.row_dimensions[old_row]
            new_dimension = copy(dimension)
            new_dimension.parent = target
            new_dimension.index = new_row
            new_dimension._style = None
            _copy_style(dimension, new_dimension)
            target.row_dimensions[new_row] = new_dimension
        for col in range(1, source.max_column + 1):
            original = source.cell(old_row, col)
            cell = target.cell(new_row, col)
            value = original.value
            if original.data_type == "f" and old_row != new_row:
                try:
                    value = Translator(value, origin=original.coordinate).translate_formula(cell.coordinate)
                except TranslatorError:
                    pass
            cell.value = value
            _copy_style(original, cell)
            if original.hyperlink:
                cell.hyperlink = copy(original.hyperlink)
            if original.comment:
                cell.comment = copy(original.comment)

    for merged in source.merged_cells.ranges:
        mapped = [row_map.get(row) for row in range(merged.min_row, merged.max_row + 1)]
        if all(row is not None for row in mapped) and mapped == list(range(mapped[0], mapped[0] + len(mapped))):
            target.merge_cells(start_row=mapped[0], end_row=mapped[-1],
                               start_column=merged.min_col, end_column=merged.max_col)
            for old_row, new_row in zip(range(merged.min_row, merged.max_row + 1), mapped):
                for col in range(merged.min_col, merged.max_col + 1):
                    _copy_style(source.cell(old_row, col), target.cell(new_row, col))
    if source.auto_filter.ref:
        target.auto_filter.ref = f"A1:{get_column_letter(source.max_column)}{len(rows)}"
    workbook.save(destination)
    workbook.close()


def split_excel(file_path, target_column, output_directory):
    path = Path(file_path)
    workbook = _legacy_workbook(path) if path.suffix.lower() == ".xls" else load_workbook(path)
    try:
        sheet = workbook.worksheets[0]
        headers = [cell.value for cell in sheet[1]]
        column = next((i for i, value in enumerate(headers, 1) if str(value) == str(target_column)), None)
        if column is None:
            raise ValueError(f"Column '{target_column}' not found.")
        groups = OrderedDict()
        for row in range(2, sheet.max_row + 1):
            value = sheet.cell(row, column).value
            if value is not None and value != "":
                groups.setdefault(value, []).append(row)

        output_directory.mkdir(parents=True, exist_ok=True)
        for value, rows in groups.items():
            name = "".join(c for c in str(value) if c.isalnum() or c in " _-").strip() or "Unnamed"
            destination = output_directory / f"{name}_Division.xlsx"
            counter = 2
            while destination.exists():
                destination = output_directory / f"{name}_Division_{counter}.xlsx"
                counter += 1
            _write_group(sheet, [1, *rows], destination)
        return len(groups)
    finally:
        workbook.close()
