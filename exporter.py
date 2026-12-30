import os
from datetime import datetime
from typing import Dict, Any
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

def set_cell_background(cell, fill_hex):
    """Đặt màu nền cho ô trong bảng Word"""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Đặt lề trong ô bảng Word (dwt: 1pt = 20dwt)"""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def export_report_to_docx(data: Dict[str, Any], output_path: str):
    """
    Xuất báo cáo soát xét hải quan chuyên nghiệp sang định dạng Word (.docx)
    """
    doc = docx.Document()

    # Căn lề trang chuẩn A4
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # 1. TIÊU ĐỀ BÁO CÁO
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("BÁO CÁO SOÁT XÉT ĐỐI CHIẾU CHỨNG TỪ XUẤT NHẬP KHẨU")
    title_run.font.name = "Calibri"
    title_run.font.size = Pt(18)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(30, 58, 138) # Deep Blue

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run("HỆ THỐNG KIỂM SOÁT PHÁP LÝ HẢI QUAN & QUẢN TRỊ RỦI RO NGOẠI THƯƠNG")
    sub_run.font.name = "Calibri"
    sub_run.font.size = Pt(10.5)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph() # Khoảng cách

    # 2. BẢNG THÔNG TIN LÔ HÀNG VÀ KẾT QUẢ ĐÁNH GIÁ
    info_table = doc.add_table(rows=5, cols=2)
    info_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_table.autofit = False

    shipment_name = data.get("shipment_name", "Lô Hàng Mới")
    channel = data.get("channel", "GREEN")
    channel_title = data.get("channel_title", "Luồng Xanh")
    score = data.get("score", 100)
    created_at = data.get("created_at") or datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    bl_no = data.get("extracted_data", {}).get("bl", {}).get("bl_no") or "N/A"
    inv_no = data.get("extracted_data", {}).get("inv", {}).get("invoice_no") or "N/A"

    info_rows = [
        ("Tên Lô Hàng / Mã Quản Lý:", shipment_name),
        ("Thời Gian Soát Xét:", str(created_at)),
        ("Số Vận Đơn (B/L) / Hóa Đơn (Invoice):", f"B/L: {bl_no} | Inv: {inv_no}"),
        ("Độ An Toàn Hồ Sơ (Risk Score):", f"{score}/100 Điểm"),
        ("Phân Luồng Hải Quan Dự Kiến:", f"● {channel_title}")
    ]

    for idx, (label, val) in enumerate(info_rows):
        row = info_table.rows[idx]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        cell_lbl.width = Inches(2.5)
        cell_val.width = Inches(4.3)
        
        p1 = cell_lbl.paragraphs[0]
        r1 = p1.add_run(label)
        r1.font.bold = True
        r1.font.size = Pt(10)
        
        p2 = cell_val.paragraphs[0]
        r2 = p2.add_run(val)
        r2.font.size = Pt(10)
        if "Phân Luồng" in label:
            r2.font.bold = True
            if channel == "RED":
                r2.font.color.rgb = RGBColor(220, 38, 38)
            elif channel == "YELLOW":
                r2.font.color.rgb = RGBColor(217, 119, 6)
            else:
                r2.font.color.rgb = RGBColor(22, 163, 74)
        
        set_cell_background(cell_lbl, "F1F5F9" if idx % 2 == 0 else "FFFFFF")
        set_cell_background(cell_val, "F8FAFC" if idx % 2 == 0 else "FFFFFF")
        set_cell_margins(cell_lbl, top=80, bottom=80)
        set_cell_margins(cell_val, top=80, bottom=80)

    doc.add_paragraph()

    # 3. DANH SÁCH CẢNH BÁO VÀ RỦI RO HẢI QUAN
    h2 = doc.add_paragraph()
    h2_run = h2.add_run("1. TỔNG HỢP CẢNH BÁO & KHUYẾN NGHỊ XỬ LÝ")
    h2_run.font.size = Pt(13)
    h2_run.font.bold = True
    h2_run.font.color.rgb = RGBColor(30, 58, 138)

    discrepancies = data.get("discrepancies", [])
    if not discrepancies:
        p_ok = doc.add_paragraph()
        r_ok = p_ok.add_run("✅ Tuyệt vời! Không phát hiện bất kỳ sai lệch nào. Toàn bộ hồ sơ đạt chuẩn.")
        r_ok.font.color.rgb = RGBColor(22, 163, 74)
        r_ok.font.bold = True
    else:
        for item in discrepancies:
            sev = item.get("severity", "info")
            p_alert = doc.add_paragraph()
            
            # Icon
            icon = "🔴" if sev == "danger" else ("🟡" if sev == "warning" else "🟢")
            r_icon = p_alert.add_run(f"{icon} ")
            
            r_title = p_alert.add_run(f"[{item.get('title')}]\n")
            r_title.font.bold = True
            if sev == "danger":
                r_title.font.color.rgb = RGBColor(220, 38, 38)
            elif sev == "warning":
                r_title.font.color.rgb = RGBColor(217, 119, 6)
            else:
                r_title.font.color.rgb = RGBColor(22, 163, 74)
                
            r_msg = p_alert.add_run(f"Chi tiết: {item.get('message')}\n")
            r_msg.font.size = Pt(9.5)
            
            if item.get("legal_risk"):
                r_risk = p_alert.add_run(f"⚠️ Rủi ro Hải quan: {item.get('legal_risk')}\n")
                r_risk.font.size = Pt(9.5)
                r_risk.font.italic = True
                r_risk.font.color.rgb = RGBColor(71, 85, 105)

    doc.add_paragraph()

    # 4. MA TRẬN ĐỐI CHIẾU CHÉO ĐA CHỈ TIÊU (TABLE MATRIX)
    h3 = doc.add_paragraph()
    h3_run = h3.add_run("2. MA TRẬN ĐỐI CHIẾU CHÉO ĐA CHỨNG TỪ (CROSS-CHECK MATRIX)")
    h3_run.font.size = Pt(13)
    h3_run.font.bold = True
    h3_run.font.color.rgb = RGBColor(30, 58, 138)

    matrix = data.get("matrix", [])
    if matrix:
        mat_table = doc.add_table(rows=len(matrix) + 1, cols=6)
        mat_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        mat_table.autofit = False

        headers = ["Chỉ Tiêu Soát Xét", "B/L", "Packing List", "Invoice", "C/O", "Kết Quả"]
        col_widths = [Inches(1.8), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.0), Inches(0.8)]

        # Header row
        hdr_row = mat_table.rows[0]
        for c_idx, h_text in enumerate(headers):
            cell = hdr_row.cells[c_idx]
            cell.width = col_widths[c_idx]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(h_text)
            r.font.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(255, 255, 255)
            set_cell_background(cell, "1E3A8A") # Navy
            set_cell_margins(cell, top=100, bottom=100)

        # Data rows
        for r_idx, row_data in enumerate(matrix):
            table_row = mat_table.rows[r_idx + 1]
            status = row_data.get("status", "info")
            st_text = "✅ Khớp" if status == "match" else ("❌ LỆCH" if status == "mismatch" else "ℹ️")

            vals = [
                row_data.get("criterion", ""),
                row_data.get("bl", "-"),
                row_data.get("pl", "-"),
                row_data.get("inv", "-"),
                row_data.get("co", "-"),
                st_text
            ]

            bg_color = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
            if status == "mismatch":
                bg_color = "FEF2F2"

            for c_idx, val in enumerate(vals):
                cell = table_row.cells[c_idx]
                cell.width = col_widths[c_idx]
                p = cell.paragraphs[0]
                if c_idx >= 1:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(str(val))
                r.font.size = Pt(8.5)
                if c_idx == 5:
                    r.font.bold = True
                    if status == "mismatch":
                        r.font.color.rgb = RGBColor(220, 38, 38)
                    elif status == "match":
                        r.font.color.rgb = RGBColor(22, 163, 74)
                set_cell_background(cell, bg_color)
                set_cell_margins(cell, top=60, bottom=60)

    # 5. CHỮ KÝ VÀ PHÊ DUYỆT
    doc.add_paragraph()
    doc.add_paragraph()
    sign_table = doc.add_table(rows=2, cols=2)
    sign_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sign_table.autofit = False

    s1 = sign_table.rows[0].cells[0].paragraphs[0]
    s1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s1 = s1.add_run("CHUYÊN VIÊN SOÁT XÉT CHỨNG TỪ\n(Ký và ghi rõ họ tên)")
    r_s1.font.bold = True
    r_s1.font.size = Pt(10)

    s2 = sign_table.rows[0].cells[1].paragraphs[0]
    s2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s2 = s2.add_run("TRƯỞNG PHÒNG XUẤT NHẬP KHẨU / HẢI QUAN\n(Ký và phê duyệt truyền tờ khai)")
    r_s2.font.bold = True
    r_s2.font.size = Pt(10)

    doc.save(output_path)
    return output_path


def export_report_to_xlsx(data: Dict[str, Any], output_path: str):
    """
    Xuất báo cáo soát xét hải quan sang định dạng Excel (.xlsx) chuẩn chỉnh
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Soat_Xet_Chung_Tu"

    # Font definitions
    title_font = Font(name="Calibri", size=16, bold=True, color="1E3A8A")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True)
    normal_font = Font(name="Calibri", size=10)

    # Fills
    navy_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    light_gray_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    danger_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    success_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")

    # Borders
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    # 1. TIÊU ĐỀ
    ws.merge_cells("A1:G1")
    ws["A1"] = "BẢNG ĐỐI CHIẾU CHÉO CHỨNG TỪ XUẤT NHẬP KHẨU & HẢI QUAN"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # 2. THÔNG TIN CHUNG
    ws["A3"] = "Tên Lô Hàng:"
    ws["A3"].font = bold_font
    ws["B3"] = data.get("shipment_name", "Lô Hàng Mới")

    ws["D3"] = "Phân Luồng Dự Kiến:"
    ws["D3"].font = bold_font
    ws["E3"] = data.get("channel_title", "Luồng Xanh")

    ws["A4"] = "Điểm An Toàn:"
    ws["A4"].font = bold_font
    ws["B4"] = f"{data.get('score', 100)}/100"

    ws["D4"] = "Thời Gian Quét:"
    ws["D4"].font = bold_font
    ws["E4"] = str(data.get("created_at") or datetime.now().strftime("%d/%m/%Y %H:%M:%S"))

    # 3. BẢNG MA TRẬN
    start_row = 6
    headers = ["STT", "Chỉ Tiêu Kiểm Tra", "Vận Đơn (B/L)", "Packing List", "Invoice", "C/O", "Kết Quả"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[start_row].height = 25

    matrix = data.get("matrix", [])
    for idx, row in enumerate(matrix, 1):
        curr_row = start_row + idx
        status = row.get("status", "info")
        res_text = "KHỚP" if status == "match" else ("LỆCH" if status == "mismatch" else "INFO")

        vals = [
            idx,
            row.get("criterion", ""),
            row.get("bl", "-"),
            row.get("pl", "-"),
            row.get("inv", "-"),
            row.get("co", "-"),
            res_text
        ]

        row_fill = danger_fill if status == "mismatch" else (light_gray_fill if idx % 2 == 0 else PatternFill(fill_type=None))

        for c_idx, val in enumerate(vals, 1):
            cell = ws.cell(row=curr_row, column=c_idx, value=val)
            cell.font = normal_font
            cell.border = thin_border
            if row_fill.fill_type:
                cell.fill = row_fill
            if c_idx in [1, 7]:
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if c_idx == 7:
                    cell.font = bold_font
                    cell.fill = danger_fill if status == "mismatch" else success_fill
            ws.row_dimensions[curr_row].height = 20

    # 4. SHEET 2: CHI TIẾT CẢNH BÁO
    ws2 = wb.create_sheet(title="Canh_Bao_Rui_Ro")
    ws2.merge_cells("A1:E1")
    ws2["A1"] = "DANH SÁCH CẢNH BÁO & NGUY CƠ PHÁP LÝ HẢI QUAN"
    ws2["A1"].font = title_font
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[1].height = 30

    alert_headers = ["Mức Độ", "Tiêu Đề Cảnh Báo", "Nội Dung Chi Tiết", "Rủi Ro Pháp Lý Hải Quan", "Chứng Từ Liên Quan"]
    for col_idx, h in enumerate(alert_headers, 1):
        cell = ws2.cell(row=3, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws2.row_dimensions[3].height = 24

    discrepancies = data.get("discrepancies", [])
    for idx, alert in enumerate(discrepancies, 1):
        r_num = 3 + idx
        sev = alert.get("severity", "info").upper()
        c1 = ws2.cell(row=r_num, column=1, value=sev)
        c2 = ws2.cell(row=r_num, column=2, value=alert.get("title", ""))
        c3 = ws2.cell(row=r_num, column=3, value=alert.get("message", ""))
        c4 = ws2.cell(row=r_num, column=4, value=alert.get("legal_risk", ""))
        c5 = ws2.cell(row=r_num, column=5, value=", ".join(alert.get("docs_involved", [])))

        c1.alignment = Alignment(horizontal="center", vertical="center")
        c1.font = bold_font
        if sev == "DANGER":
            c1.fill = danger_fill
        elif sev == "WARNING":
            c1.fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
        else:
            c1.fill = success_fill

        for c in [c1, c2, c3, c4, c5]:
            c.border = thin_border
            if c != c1:
                c.font = normal_font

    # Auto-adjust column widths
    for sheet in [ws, ws2]:
        for col in sheet.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val_str = str(cell.value or '')
                if len(val_str) > max_len and cell.row > 1:
                    max_len = len(val_str)
            sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

    wb.save(output_path)
    return output_path

