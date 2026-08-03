"""报表导出服务：Excel / CSV / PDF（预留）"""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def export_to_excel(report_data, report_title='报表', sheet_name='Sheet1'):
    """
    将报表数据导出为 Excel
    report_data: { columns: [{prop, label}], rows: [{...}] }
    返回: BytesIO
    """
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]  # Excel 表名最长 31 字符

    columns = report_data.get('columns', [])
    rows = report_data.get('rows', [])
    summary = report_data.get('summary', {})

    # 标题行
    ws.merge_cells('A1:{}1'.format(get_column_letter(len(columns))))
    ws['A1'] = report_title
    ws['A1'].font = Font(bold=True, size=14)
    ws['A1'].alignment = Alignment(horizontal='center')
    ws.row_dimensions[1].height = 28

    # 表头
    header_font = Font(bold=True)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'),
    )
    for col_idx, col in enumerate(columns, 1):
        cell = ws.cell(row=3, column=col_idx, value=col.get('label', col.get('prop', '')))
        cell.font = header_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[3].height = 24

    # 数据行
    for row_idx, row in enumerate(rows, 4):
        for col_idx, col in enumerate(columns):
            prop = col.get('prop')
            val = row.get(prop, '')
            cell = ws.cell(row=row_idx, column=col_idx + 1, value=val)
            cell.border = thin_border
            if isinstance(val, (int, float)) and prop not in ('rank',):
                cell.alignment = Alignment(horizontal='right')
            else:
                cell.alignment = Alignment(vertical='center', wrap_text=True)

    # 汇总行（如有）
    if summary and rows:
        last_row = 3 + len(rows)
        ws.cell(row=last_row + 2, column=1, value='汇总')
        ws.cell(row=last_row + 2, column=1).font = Font(bold=True)
        for k, v in summary.items():
            if k != 'row_count':
                ws.cell(row=last_row + 2, column=2, value=f'{k}: {v}')
                break

    # 列宽
    for col_idx in range(1, len(columns) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 14

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def export_to_csv(report_data):
    """将报表数据导出为 CSV（备用）"""
    import csv
    from io import StringIO
    columns = report_data.get('columns', [])
    rows = report_data.get('rows', [])
    buf = StringIO()
    buf.write('\ufeff')  # BOM
    writer = csv.writer(buf)
    writer.writerow([c.get('label', c.get('prop', '')) for c in columns])
    for row in rows:
        writer.writerow([row.get(c.get('prop'), '') for c in columns])
    return buf.getvalue()


# ========== PDF 导出扩展点 ==========
# 后续可接入 weasyprint / reportlab / fpdf 等库实现
# 示例：
#   def export_to_pdf(report_data, report_title='报表'):
#       from weasyprint import HTML
#       html = _report_to_html(report_data, report_title)
#       return HTML(string=html).write_pdf()
# 或使用 reportlab 直接绘制表格
