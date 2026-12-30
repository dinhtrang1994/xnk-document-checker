import os
import json
import shutil
import sqlite3
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Body
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from checker import (
    extract_pages_text_from_pdf,
    classify_and_split_bundle,
    parse_comprehensive_document,
    compare_documents_comprehensive
)
from exporter import export_report_to_docx, export_report_to_xlsx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
REPORTS_DIR = os.path.join(UPLOAD_DIR, "reports")
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "xnk_checker.db")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)


def init_db():
    """Khởi tạo và tự động cập nhật schema database SQLite"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shipment_name TEXT,
            bl_no TEXT,
            inv_no TEXT,
            status TEXT,
            summary TEXT,
            score INTEGER DEFAULT 100,
            channel TEXT DEFAULT 'GREEN',
            danger_count INTEGER DEFAULT 0,
            warning_count INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            details_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    # Thêm các cột nếu phiên bản db cũ chưa có
    cur.execute("PRAGMA table_info(audit_logs)")
    columns = [row[1] for row in cur.fetchall()]
    
    needed_cols = [
        ("score", "INTEGER DEFAULT 100"),
        ("channel", "TEXT DEFAULT 'GREEN'"),
        ("danger_count", "INTEGER DEFAULT 0"),
        ("warning_count", "INTEGER DEFAULT 0"),
        ("success_count", "INTEGER DEFAULT 0"),
        ("details_json", "TEXT")
    ]
    for col_name, col_def in needed_cols:
        if col_name not in columns:
            try:
                cur.execute(f"ALTER TABLE audit_logs ADD COLUMN {col_name} {col_def}")
            except Exception as e:
                print(f"[DB Migration Note]: {e}")
    conn.commit()
    conn.close()

init_db()

app = FastAPI(
    title="⚡ XNK Document Checker Pro - Trợ Lý Soát Xét Hải Quan & Ngoại Thương",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    html_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(html_file):
        with open(html_file, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>XNK Document Checker Pro 2.0</h1>"

@app.post("/api/check-documents")
async def check_documents(
    shipment_name: Optional[str] = Form("Lô Hàng Mới"),
    bundle_file: Optional[UploadFile] = File(None),
    bl_file: Optional[UploadFile] = File(None),
    pl_file: Optional[UploadFile] = File(None),
    inv_file: Optional[UploadFile] = File(None),
    co_file: Optional[UploadFile] = File(None),
    contract_file: Optional[UploadFile] = File(None),
    customs_file: Optional[UploadFile] = File(None),
):
    parsed_docs = {}
    saved_files = []

    try:
        # TRƯỜNG HỢP 1: Tải lên 1 file PDF gộp chung toàn bộ chứng từ
        if bundle_file and bundle_file.filename:
            file_path = os.path.join(UPLOAD_DIR, f"bundle_{bundle_file.filename}")
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(bundle_file.file, buffer)
            saved_files.append(file_path)

            pages = extract_pages_text_from_pdf(file_path, enable_ocr=True)
            parsed_docs = classify_and_split_bundle(pages)

        # TRƯỜNG HỢP 2: Tải lên từng file riêng rẽ
        else:
            files_map = {
                "bl": bl_file,
                "pl": pl_file,
                "inv": inv_file,
                "co": co_file,
                "contract": contract_file,
                "customs": customs_file
            }
            for doc_type, file_obj in files_map.items():
                if file_obj and file_obj.filename:
                    file_path = os.path.join(UPLOAD_DIR, f"{doc_type}_{file_obj.filename}")
                    with open(file_path, "wb") as buffer:
                        shutil.copyfileobj(file_obj.file, buffer)
                    saved_files.append(file_path)

                    pages = extract_pages_text_from_pdf(file_path, enable_ocr=True)
                    combined_text = "\n".join([p["text"] for p in pages])
                    if combined_text.strip():
                        data = parse_comprehensive_document(combined_text, doc_type)
                        parsed_docs[doc_type] = data

        if not parsed_docs:
            return JSONResponse({
                "status": "error",
                "message": "Không tìm thấy nội dung chứng từ hợp lệ để phân tích. Nếu file PDF là ảnh chụp mờ hoặc scan, vui lòng thử lại hoặc tải từng file."
            }, status_code=400)

        # Chạy kiểm tra đối chiếu chuyên sâu
        comparison_res = compare_documents_comprehensive(parsed_docs)

        bl_no = parsed_docs.get("bl", {}).get("bl_no") or "N/A"
        inv_no = parsed_docs.get("inv", {}).get("invoice_no") or "N/A"

        result_payload = {
            "status": "success",
            "shipment_name": shipment_name,
            "channel": comparison_res["channel"],
            "channel_title": comparison_res["channel_title"],
            "channel_desc": comparison_res["channel_desc"],
            "score": comparison_res["score"],
            "danger_count": comparison_res["danger_count"],
            "warning_count": comparison_res["warning_count"],
            "success_count": comparison_res["success_count"],
            "discrepancies": comparison_res["discrepancies"],
            "matrix": comparison_res["matrix"],
            "extracted_data": parsed_docs,
            "created_at": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        }

        # Lưu lịch sử kiểm tra vào SQLite
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO audit_logs (
                shipment_name, bl_no, inv_no, status, summary, 
                score, channel, danger_count, warning_count, success_count, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            shipment_name, bl_no, inv_no, comparison_res["channel"],
            f"Điểm: {comparison_res['score']}/100 | {comparison_res['danger_count']} Lỗi | {comparison_res['warning_count']} Cảnh báo",
            comparison_res["score"], comparison_res["channel"],
            comparison_res["danger_count"], comparison_res["warning_count"], comparison_res["success_count"],
            json.dumps(result_payload, ensure_ascii=False)
        ))
        conn.commit()
        log_id = cur.lastrowid
        conn.close()

        result_payload["log_id"] = log_id
        return JSONResponse(result_payload)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.post("/api/recheck-data")
def recheck_data(payload: Dict[str, Any] = Body(...)):
    """
    Cho phép người dùng trực tiếp sửa số liệu hoặc tên trường trên giao diện
    và đối chiếu lại tức thì (Re-run Check) mà không cần quét lại file PDF.
    """
    try:
        shipment_name = payload.get("shipment_name", "Lô Hàng Đã Hiệu Chỉnh")
        extracted_data = payload.get("extracted_data", {})
        
        comparison_res = compare_documents_comprehensive(extracted_data)

        result_payload = {
            "status": "success",
            "shipment_name": shipment_name,
            "channel": comparison_res["channel"],
            "channel_title": comparison_res["channel_title"],
            "channel_desc": comparison_res["channel_desc"],
            "score": comparison_res["score"],
            "danger_count": comparison_res["danger_count"],
            "warning_count": comparison_res["warning_count"],
            "success_count": comparison_res["success_count"],
            "discrepancies": comparison_res["discrepancies"],
            "matrix": comparison_res["matrix"],
            "extracted_data": extracted_data,
            "created_at": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        }

        # Lưu log bản hiệu chỉnh
        bl_no = extracted_data.get("bl", {}).get("bl_no") or "N/A"
        inv_no = extracted_data.get("inv", {}).get("invoice_no") or "N/A"
        
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO audit_logs (
                shipment_name, bl_no, inv_no, status, summary, 
                score, channel, danger_count, warning_count, success_count, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            shipment_name, bl_no, inv_no, comparison_res["channel"],
            f"[Hiệu chỉnh] Điểm: {comparison_res['score']}/100",
            comparison_res["score"], comparison_res["channel"],
            comparison_res["danger_count"], comparison_res["warning_count"], comparison_res["success_count"],
            json.dumps(result_payload, ensure_ascii=False)
        ))
        conn.commit()
        log_id = cur.lastrowid
        conn.close()

        result_payload["log_id"] = log_id
        return result_payload
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.get("/api/demo-data")
def get_demo_data(scenario: str = "clean"):
    """
    Cung cấp bộ dữ liệu mẫu thực chiến để thử nghiệm 1-click:
    - clean: Lô Thép Tấm Hoàn Hảo (100% Khớp, Luồng Xanh)
    - discrepancy: Lô Nông Sản Phát Hiện Lệch Trọng Lượng, Container & Số Invoice (Luồng Đỏ)
    """
    if scenario == "clean":
        demo_docs = {
            "bl": {
                "doc_type": "bl",
                "gross_weight": 24500.0,
                "net_weight": 24000.0,
                "measurement": 32.5,
                "packages": 480.0,
                "package_unit": "PKGS",
                "bl_no": "COSU628192019",
                "bl_date": "15/10/2026",
                "shipper": "BAOSTEEL GROUP CORP.",
                "consignee": "HOA SEN STEEL JOINT STOCK COMPANY",
                "notify_party": "SAME AS CONSIGNEE",
                "pol": "SHANGHAI PORT, CHINA",
                "pod": "CAT LAI PORT, HO CHI MINH",
                "vessel_voyage": "WAN HAI 312 V.2601S",
                "containers": [
                    {"no": "CSQU3054383", "is_valid": True, "note": "Check-digit hợp lệ (3)"}
                ],
                "seals": ["COS291048"],
                "raw_text": "BILL OF LADING NO COSU628192019 SHANGHAI TO CAT LAI 480 PACKAGES GROSS WEIGHT 24500 KGS NET WEIGHT 24000 KGS CONTAINER CSQU3054383 SEAL COS291048"
            },
            "pl": {
                "doc_type": "pl",
                "gross_weight": 24500.0,
                "net_weight": 24000.0,
                "measurement": 32.5,
                "packages": 480.0,
                "package_unit": "PKGS",
                "invoice_no": "INV-BS-20261012",
                "invoice_date": "12/10/2026",
                "shipper": "BAOSTEEL GROUP CORP.",
                "consignee": "HOA SEN STEEL JOINT STOCK COMPANY",
                "containers": [
                    {"no": "CSQU3054383", "is_valid": True, "note": "Check-digit hợp lệ (3)"}
                ],
                "raw_text": "PACKING LIST INVOICE NO INV-BS-20261012 TOTAL 480 PACKAGES GW 24500 KGS NW 24000 KGS CSQU3054383"
            },
            "inv": {
                "doc_type": "inv",
                "gross_weight": 24500.0,
                "net_weight": 24000.0,
                "packages": 480.0,
                "package_unit": "PKGS",
                "invoice_no": "INV-BS-20261012",
                "invoice_date": "12/10/2026",
                "incoterm": "CIF Cat Lai Port, Incoterms 2020",
                "currency": "USD",
                "total_amount": 182400.0,
                "shipper": "BAOSTEEL GROUP CORP.",
                "consignee": "HOA SEN STEEL JOINT STOCK COMPANY",
                "raw_text": "COMMERCIAL INVOICE NO INV-BS-20261012 TOTAL AMOUNT USD 182,400.00 CIF CAT LAI PORT"
            },
            "co": {
                "doc_type": "co",
                "gross_weight": 24500.0,
                "packages": 480.0,
                "package_unit": "PKGS",
                "co_form": "FORM E",
                "co_criterion": "RVC 45%",
                "invoice_no": "INV-BS-20261012",
                "pol": "SHANGHAI PORT",
                "pod": "CAT LAI PORT",
                "is_retroactive": False,
                "raw_text": "CERTIFICATE OF ORIGIN FORM E PREFERENTIAL TARIFF BOX 10: INV-BS-20261012 CRITERION: RVC 45% GROSS WEIGHT 24500 KGS 480 PACKAGES"
            },
            "contract": {
                "doc_type": "contract",
                "contract_no": "SC-BS-HS-088",
                "contract_date": "05/10/2026",
                "incoterm": "CIF Cat Lai Port",
                "currency": "USD",
                "total_amount": 182400.0,
                "shipper": "BAOSTEEL GROUP CORP.",
                "consignee": "HOA SEN STEEL JOINT STOCK COMPANY"
            }
        }
        res = compare_documents_comprehensive(demo_docs)
        res["status"] = "success"
        res["shipment_name"] = "Lô Thép Cuộn Baosteel Nhập Khẩu (Mẫu Hồ Sơ Chuẩn 100%)"
        res["extracted_data"] = demo_docs
        res["created_at"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        return res
    else:
        # Scenario phát hiện lỗi lệch số liệu
        demo_docs = {
            "bl": {
                "doc_type": "bl",
                "gross_weight": 21850.0,
                "net_weight": 20000.0,
                "packages": 500.0,
                "bl_no": "ONE29104820",
                "bl_date": "18/10/2026",
                "shipper": "SHANGHAI MACHINERY EXPORT CO., LTD",
                "consignee": "TAN VIET SIN FOODS CORP",
                "pod": "CAT LAI PORT",
                "containers": [
                    {"no": "TGHU9123456", "is_valid": False, "note": "Sai check-digit: Tính toán 1, ghi trên cont 6"}
                ],
                "raw_text": "B/L NO ONE29104820 GW 21850 KGS PKGS 500 CTNS CONT TGHU9123456"
            },
            "pl": {
                "doc_type": "pl",
                "gross_weight": 20400.0, # LỆCH 1,450 KG!
                "net_weight": 21000.0,  # VÔ LÝ: NW > GW!
                "packages": 480.0,       # LỆCH 20 KIỆN!
                "invoice_no": "INV-2026-999",
                "containers": [
                    {"no": "MSKU0123456", "is_valid": False, "note": "Sai check-digit: Tính toán 9, ghi trên cont 6"} # LỆCH CONTAINER!
                ],
                "raw_text": "PACKING LIST GW 20400 KGS NW 21000 KGS PKGS 480 CARTONS INV-2026-999"
            },
            "inv": {
                "doc_type": "inv",
                "invoice_no": "INV-2026-888", # LỆCH SỐ INVOICE!
                "incoterm": "FOB Shanghai",
                "currency": "USD",
                "total_amount": 95000.0,
                "consignee": "TAN VIET SIN FOODS CORP"
            },
            "co": {
                "doc_type": "co",
                "co_form": "FORM E",
                "co_criterion": None, # THIẾU TIÊU CHÍ Ô 8!
                "pod": "HAI PHONG PORT", # LỆCH CẢNG DỠ!
                "raw_text": "CERTIFICATE OF ORIGIN FORM E HAI PHONG PORT NO INVOICE NUMBER FOUND"
            }
        }
        res = compare_documents_comprehensive(demo_docs)
        res["status"] = "success"
        res["shipment_name"] = "Lô Nông Sản Bị Lệch Dữ Liệu (Mẫu Cảnh Báo Luồng Đỏ)"
        res["extracted_data"] = demo_docs
        res["created_at"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        return res


@app.post("/api/export/docx")
def export_docx_report(payload: Dict[str, Any] = Body(...)):
    """Tạo và xuất báo cáo Word (.docx) chuyên nghiệp"""
    try:
        filename = f"BaoCao_SoatXet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        file_path = os.path.join(REPORTS_DIR, filename)
        export_report_to_docx(payload, file_path)
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export/xlsx")
def export_xlsx_report(payload: Dict[str, Any] = Body(...)):
    """Tạo và xuất bảng ma trận Excel (.xlsx) chuẩn chỉnh"""
    try:
        filename = f"MaTran_SoatXet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        file_path = os.path.join(REPORTS_DIR, filename)
        export_report_to_xlsx(payload, file_path)
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
def get_history(search: Optional[str] = None):
    """Lấy danh sách lịch sử kiểm tra gần đây kèm tìm kiếm"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    query = """
        SELECT id, shipment_name, bl_no, inv_no, status, summary, 
               score, channel, danger_count, warning_count, success_count, created_at 
        FROM audit_logs
    """
    params = []
    if search:
        query += " WHERE shipment_name LIKE ? OR bl_no LIKE ? OR inv_no LIKE ?"
        s = f"%{search}%"
        params.extend([s, s, s])
    
    query += " ORDER BY id DESC LIMIT 50"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    logs = []
    for r in rows:
        logs.append({
            "id": r[0],
            "shipment_name": r[1],
            "bl_no": r[2],
            "inv_no": r[3],
            "status": r[4],
            "summary": r[5],
            "score": r[6] if len(r) > 6 and r[6] is not None else 100,
            "channel": r[7] if len(r) > 7 and r[7] else r[4],
            "danger_count": r[8] if len(r) > 8 and r[8] is not None else 0,
            "warning_count": r[9] if len(r) > 9 and r[9] is not None else 0,
            "success_count": r[10] if len(r) > 10 and r[10] is not None else 0,
            "created_at": r[11] if len(r) > 11 else ""
        })
    return {"logs": logs}


@app.get("/api/history/{log_id}")
def get_history_detail(log_id: int):
    """Lấy toàn bộ chi tiết báo cáo của 1 lượt kiểm tra từ database"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, shipment_name, details_json, created_at FROM audit_logs WHERE id = ?", (log_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản ghi lịch sử")
    
    details_str = row[2]
    if details_str:
        try:
            data = json.loads(details_str)
            data["log_id"] = row[0]
            return data
        except Exception:
            pass
    return {"status": "error", "message": "Dữ liệu chi tiết của bản ghi cũ không đúng định dạng"}


@app.delete("/api/history/{log_id}")
def delete_history_item(log_id: int):
    """Xóa 1 bản ghi lịch sử"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM audit_logs WHERE id = ?", (log_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Đã xóa bản ghi #{log_id}"}


@app.delete("/api/history")
def clear_all_history():
    """Xóa toàn bộ lịch sử"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM audit_logs")
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Đã xóa sạch toàn bộ lịch sử"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
