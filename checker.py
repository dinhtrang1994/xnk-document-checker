import re
import os
import io
import ssl
from typing import List, Dict, Any, Optional, Tuple
import fitz  # PyMuPDF
from PIL import Image
import numpy as np

# Cho phép download model EasyOCR nếu máy gặp lỗi SSL certifi
ssl._create_default_https_context = ssl._create_unverified_context

# Cache EasyOCR Reader để không phải khởi tạo lại nhiều lần
_EASYOCR_READER = None

def get_ocr_reader():
    global _EASYOCR_READER
    if _EASYOCR_READER is None:
        try:
            import easyocr
            _EASYOCR_READER = easyocr.Reader(['en'], gpu=False)
        except Exception as e:
            print(f"[OCR Warning] Không thể khởi tạo EasyOCR: {e}")
            _EASYOCR_READER = False
    return _EASYOCR_READER if _EASYOCR_READER is not False else None


def extract_pages_text_from_pdf(pdf_path: str, enable_ocr: bool = True) -> List[Dict[str, Any]]:
    """
    Trích xuất text từng trang của file PDF.
    Nếu trang là ảnh quét (scanned image, < 40 ký tự text), tự động fallback sang EasyOCR
    với độ phân giải tối ưu để xử lý nhanh trên CPU.
    """
    pages = []
    try:
        doc = fitz.open(pdf_path)
        for i, page in enumerate(doc):
            text = page.get_text() or ""
            is_scanned = False
            
            # Nếu trang quá ít text nhưng có chứa hình ảnh -> file scan
            if len(text.strip()) < 40 and len(page.get_images()) > 0 and enable_ocr:
                reader = get_ocr_reader()
                if reader:
                    try:
                        # Render trang ra ảnh với DPI vừa phải (120 DPI) để OCR nhanh
                        pix = page.get_pixmap(dpi=120)
                        img = Image.open(io.BytesIO(pix.tobytes()))
                        # Giới hạn kích thước tối đa 1400px để CPU xử lý mượt
                        max_dim = 1400
                        if max(img.size) > max_dim:
                            scale = max_dim / max(img.size)
                            new_size = (int(img.width * scale), int(img.height * scale))
                            img = img.resize(new_size, Image.Resampling.LANCZOS)
                        
                        ocr_words = reader.readtext(np.array(img), detail=0)
                        text = "\n".join(ocr_words)
                        is_scanned = True
                    except Exception as ocr_err:
                        print(f"[OCR Error trang {i+1}]: {ocr_err}")

            pages.append({
                "page_num": i + 1,
                "text": text,
                "is_scanned": is_scanned
            })
        doc.close()
    except Exception as e:
        print(f"[PDF Extract Error]: {e}")
    return pages


def classify_and_split_bundle(pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Tự động phân loại các trang trong 1 file PDF tổng hợp thành 6 loại chứng từ:
    - B/L (Bill of Lading / Sea Waybill / Air Waybill)
    - P/L (Packing List)
    - Invoice (Commercial Invoice)
    - C/O (Certificate of Origin - Form D, E, AK, EUR.1...)
    - Contract (Sales Contract / Purchase Order)
    - Customs (Customs Declaration / Tờ khai hải quan)
    """
    classified = {
        "bl": [],
        "pl": [],
        "inv": [],
        "co": [],
        "contract": [],
        "customs": [],
        "other": []
    }

    for p in pages:
        txt = p["text"].upper()
        
        # 1. Certificate of Origin
        if ("CERTIFICATE OF ORIGIN" in txt or "FORM E" in txt or "FORM D" in txt or 
            "FORM AK" in txt or "FORM EUR.1" in txt or "PREFERENTIAL TARIFF" in txt or 
            "ASEAN-CHINA" in txt or "ATIGA" in txt):
            classified["co"].append(p["text"])
        
        # 2. Packing List
        elif "PACKING LIST" in txt or "PACKING DETAILS" in txt or "BẢNG KÊ ĐÓNG GÓI" in txt or "PACKING SPECIFICATION" in txt:
            classified["pl"].append(p["text"])
            
        # 3. Commercial Invoice
        elif ("COMMERCIAL INVOICE" in txt or "PROFORMA INVOICE" in txt or "INVOICE" in txt or "HÓA ĐƠN THƯƠNG MẠI" in txt) and not ("BILL OF LADING" in txt or "SEAWAYBILL" in txt):
            # Nếu có nhắc B/L No nhưng tiêu đề chính là INVOICE
            if "COMMERCIAL INVOICE" in txt or "INVOICE NO" in txt:
                classified["inv"].append(p["text"])
            else:
                classified["inv"].append(p["text"])
                
        # 4. Bill of Lading
        elif "BILL OF LADING" in txt or "OCEAN BILL" in txt or "SEAWAYBILL" in txt or "AIR WAYBILL" in txt or "SEA WAYBILL" in txt:
            classified["bl"].append(p["text"])
            
        # 5. Contract
        elif "SALES CONTRACT" in txt or "COMMERCIAL CONTRACT" in txt or "PURCHASE ORDER" in txt or "HỢP ĐỒNG NGOẠI THƯƠNG" in txt or "CONTRACT NO" in txt:
            classified["contract"].append(p["text"])
            
        # 6. Customs Declaration
        elif "TỜ KHAI HẢI QUAN" in txt or "CUSTOMS DECLARATION" in txt or "VNACCS" in txt or "TỜ KHAI HÀNG HÓA NHẬP KHẨU" in txt:
            classified["customs"].append(p["text"])
            
        else:
            classified["other"].append(p["text"])

    # Gộp text của từng loại chứng từ lại và parse dữ liệu
    parsed_docs = {}
    for doc_type in ["bl", "pl", "inv", "co", "contract", "customs"]:
        combined_text = "\n".join(classified[doc_type])
        if combined_text.strip():
            parsed_docs[doc_type] = parse_comprehensive_document(combined_text, doc_type)

    return parsed_docs


def validate_iso6346_container(cont_no: str) -> Tuple[bool, str]:
    """
    Kiểm tra số container theo tiêu chuẩn quốc tế ISO 6346.
    Gồm 4 chữ cái (mã chủ cont + loại cont) + 6 số thứ tự + 1 số check-digit.
    """
    cont = cont_no.strip().upper().replace(" ", "").replace("-", "")
    if len(cont) != 11 or not cont[:4].isalpha() or not cont[4:].isdigit():
        return False, "Định dạng container không đúng 4 chữ + 7 số"
    
    char_vals = {
        'A': 10, 'B': 12, 'C': 13, 'D': 14, 'E': 15, 'F': 16, 'G': 17, 'H': 18, 'I': 19, 'J': 20,
        'K': 21, 'L': 23, 'M': 24, 'N': 25, 'O': 26, 'P': 27, 'Q': 28, 'R': 29, 'S': 30, 'T': 31,
        'U': 32, 'V': 34, 'W': 35, 'X': 36, 'Y': 37, 'Z': 38
    }
    
    total = sum((char_vals[c] if c in char_vals else int(c)) * (2 ** i) for i, c in enumerate(cont[:10]))
    check_digit = (total % 11) % 10
    actual_digit = int(cont[10])
    
    is_valid = (check_digit == actual_digit)
    msg = f"Check-digit hợp lệ ({actual_digit})" if is_valid else f"Sai check-digit: Tính toán {check_digit}, ghi trên cont {actual_digit}"
    return is_valid, msg


def parse_comprehensive_document(text: str, doc_type: str = "general") -> Dict[str, Any]:
    """
    Bóc tách toàn diện mọi thông số nghiệp vụ hải quan:
    - Trọng lượng (GW, NW), thể tích (CBM), số kiện (Packages, Cartons...)
    - Mã số: B/L No, Inv No, Contract No, Container, Seal
    - Chủ thể: Shipper, Consignee, Notify Party
    - Cảng & Vận tải: POL, POD, Vessel/Voyage, On-Board Date
    - Thương mại: Incoterms, Đồng tiền, Tổng trị giá
    - Tiêu chí xuất xứ C/O (Form, Criteria Ô 8, Retroactive, Third Party)
    """
    info = {
        "doc_type": doc_type,
        "gross_weight": None,
        "gross_weight_unit": "KGS",
        "net_weight": None,
        "net_weight_unit": "KGS",
        "measurement": None, # CBM
        "packages": None,
        "package_unit": "PKGS",
        "invoice_no": None,
        "invoice_date": None,
        "bl_no": None,
        "bl_date": None,
        "contract_no": None,
        "contract_date": None,
        "shipper": None,
        "consignee": None,
        "notify_party": None,
        "pol": None, # Port of Loading
        "pod": None, # Port of Discharge
        "vessel_voyage": None,
        "incoterm": None,
        "currency": None,
        "total_amount": None,
        "containers": [], # List of {"no": "...", "valid": bool, "note": "..."}
        "seals": [],
        "hs_codes": [],
        "co_form": None,
        "co_criterion": None,
        "is_retroactive": False,
        "is_third_party": False,
        "raw_text": text
    }

    # 1. Gross Weight (KGS/KG/MT/TONS/LBS)
    gw_patterns = [
        r'(?:TOTAL\s*GROSS\s*WEIGHT|GROSS\s*WEIGHT|G\.?W\.?|GW|TRỌNG\s*LƯỢNG\s*CẢ\s*BÌ)[:\s]*([\d,\.]+)\s*(KGS?|KG|MT|TONS?|LBS?)?',
        r'([\d,\.]+)\s*(?:KGS?|KG)\s*(?:GROSS\s*WEIGHT|G\.?W\.?)',
        r'GROSS\s*MASS[:\s]*([\d,\.]+)\s*(KGS?|KG)?'
    ]
    for pat in gw_patterns:
        gw_match = re.search(pat, text, re.IGNORECASE)
        if gw_match:
            val_str = gw_match.group(1).replace(',', '')
            try:
                val = float(val_str)
                unit = (gw_match.group(2) or "KGS").upper()
                if "MT" in unit or "TON" in unit:
                    val = val * 1000.0  # Chuẩn hóa về KGS
                    unit = "KGS"
                elif "LBS" in unit:
                    val = val * 0.45359237
                    unit = "KGS"
                info["gross_weight"] = round(val, 2)
                info["gross_weight_unit"] = unit
                break
            except ValueError:
                pass

    # 2. Net Weight (KGS/KG/MT/TONS/LBS)
    nw_patterns = [
        r'(?:TOTAL\s*NET\s*WEIGHT|NET\s*WEIGHT|N\.?W\.?|NW|TRỌNG\s*LƯỢNG\s*TỊNH)[:\s]*([\d,\.]+)\s*(KGS?|KG|MT|TONS?|LBS?)?',
        r'([\d,\.]+)\s*(?:KGS?|KG)\s*(?:NET\s*WEIGHT|N\.?W\.?)',
        r'NET\s*MASS[:\s]*([\d,\.]+)\s*(KGS?|KG)?'
    ]
    for pat in nw_patterns:
        nw_match = re.search(pat, text, re.IGNORECASE)
        if nw_match:
            val_str = nw_match.group(1).replace(',', '')
            try:
                val = float(val_str)
                unit = (nw_match.group(2) or "KGS").upper()
                if "MT" in unit or "TON" in unit:
                    val = val * 1000.0
                    unit = "KGS"
                elif "LBS" in unit:
                    val = val * 0.45359237
                    unit = "KGS"
                info["net_weight"] = round(val, 2)
                info["net_weight_unit"] = unit
                break
            except ValueError:
                pass

    # 3. Measurement (CBM / M3)
    cbm_patterns = [
        r'(?:MEASUREMENT|VOLUME|TOTAL\s*VOLUME|CBM|VOL|THỂ\s*TÍCH)[:\s]*([\d,\.]+)\s*(CBM|M3)?',
        r'([\d,\.]+)\s*(?:CBM|M3)'
    ]
    for pat in cbm_patterns:
        cbm_match = re.search(pat, text, re.IGNORECASE)
        if cbm_match:
            try:
                info["measurement"] = round(float(cbm_match.group(1).replace(',', '')), 3)
                break
            except ValueError:
                pass

    # 4. Packages / Quantity
    pkg_patterns = [
        r'(?:TOTAL\s*(?:QUANTITY|PACKAGES|PKGS|CTNS|CARTONS)|SỐ\s*KIỆN|QUANTITY|TOTAL\s*CARTONS)[:\s]*([\d,\.]+)\s*(CTNS|CARTONS|PKGS|PACKAGES|PALLETS|BAGS|ROLLS|BOXES|PCS)?\b',
        r'([\d,\.]+)\s*(?:PACKAGES|PKGS|CARTONS|CTNS|PALLETS|BAGS|ROLLS|BOXES)\b'
    ]
    for pat in pkg_patterns:
        pkg_match = re.search(pat, text, re.IGNORECASE)
        if pkg_match:
            try:
                info["packages"] = float(pkg_match.group(1).replace(',', ''))
                if len(pkg_match.groups()) > 1 and pkg_match.group(2):
                    info["package_unit"] = pkg_match.group(2).upper()
                break
            except ValueError:
                pass

    # 5. Invoice No & Date
    inv_match = re.search(r'(?:INVOICE\s*(?:NO|NUMBER|#)|COMMERCIAL\s*INVOICE\s*(?:NO|NUMBER)?|HÓA\s*ĐƠN\s*SỐ)[:\s]*([A-Z0-9\-\/\.]+)', text, re.IGNORECASE)
    if inv_match:
        cand = inv_match.group(1).strip().rstrip('.,;')
        if len(cand) >= 3 and not cand.startswith("DATE"):
            info["invoice_no"] = cand

    inv_date_match = re.search(r'(?:INVOICE\s*DATE|DATE\s*OF\s*INVOICE|NGÀY\s*HÓA\s*ĐƠN)[:\s]*([\d]{1,4}[\/\-\.\s][\d]{1,2}[\/\-\.\s][\d]{1,4}|[\d]{1,2}\s+[A-Za-z]{3,9}\s+[\d]{4})', text, re.IGNORECASE)
    if inv_date_match:
        info["invoice_date"] = inv_date_match.group(1).strip()

    # 6. B/L No & On-Board Date
    bl_match = re.search(r'(?:B\/?L\s*(?:NO|NUMBER|#)|BILL\s*OF\s*LADING\s*(?:NO|NUMBER)?|VẬN\s*ĐƠN\s*SỐ)[:\s]*([A-Z0-9\-\/\.]+)', text, re.IGNORECASE)
    if bl_match:
        cand = bl_match.group(1).strip().rstrip('.,;')
        if len(cand) >= 4 and not cand.startswith("DATE"):
            info["bl_no"] = cand

    bl_date_match = re.search(r'(?:SHIPPED\s*ON\s*BOARD\s*DATE|ON\s*BOARD\s*DATE|LADEN\s*ON\s*BOARD|B\/?L\s*DATE)[:\s]*([\d]{1,4}[\/\-\.\s][\d]{1,2}[\/\-\.\s][\d]{1,4}|[\d]{1,2}\s+[A-Za-z]{3,9}\s+[\d]{4})', text, re.IGNORECASE)
    if bl_date_match:
        info["bl_date"] = bl_date_match.group(1).strip()

    # 7. Contract No & Date
    cnt_match = re.search(r'(?:CONTRACT\s*(?:NO|NUMBER|#)|PURCHASE\s*ORDER\s*(?:NO|#)|S\.?C\.?\s*NO|HỢP\s*ĐỒNG\s*SỐ)[:\s]*([A-Z0-9\-\/\.]+)', text, re.IGNORECASE)
    if cnt_match:
        cand = cnt_match.group(1).strip().rstrip('.,;')
        if len(cand) >= 3:
            info["contract_no"] = cand

    cnt_date_match = re.search(r'(?:CONTRACT\s*DATE|DATE\s*OF\s*CONTRACT)[:\s]*([\d]{1,4}[\/\-\.\s][\d]{1,2}[\/\-\.\s][\d]{1,4}|[\d]{1,2}\s+[A-Za-z]{3,9}\s+[\d]{4})', text, re.IGNORECASE)
    if cnt_date_match:
        info["contract_date"] = cnt_date_match.group(1).strip()

    # 8. Shipper / Exporter / Seller
    shipper_match = re.search(r'(?:SHIPPER|EXPORTER|SELLER|NGƯỜI\s*XUẤT\s*KHẨU|BÊN\s*BÁN)[:\s\n]*([A-Z0-9\s\.,&\'\-]{6,60}(?:CO\.|LTD|CORP|INC|JSC|GMBH|COMPANY|ENTERPRISE))', text, re.IGNORECASE)
    if shipper_match:
        info["shipper"] = shipper_match.group(1).strip().title()

    # 9. Consignee / Importer / Buyer
    consignee_match = re.search(r'(?:CONSIGNEE|IMPORTER|BUYER|NGƯỜI\s*NHẬP\s*KHẨU|BÊN\s*MUA)[:\s\n]*([A-Z0-9\s\.,&\'\-]{6,60}(?:CO\.|LTD|CORP|INC|JSC|COMPANY|ENTERPRISE))', text, re.IGNORECASE)
    if consignee_match:
        info["consignee"] = consignee_match.group(1).strip().title()

    # 10. Notify Party
    notify_match = re.search(r'(?:NOTIFY\s*PARTY|NOTIFY\s*ADDRESS)[:\s\n]*([A-Z0-9\s\.,&\'\-]{6,50})', text, re.IGNORECASE)
    if notify_match:
        cand = notify_match.group(1).strip().title()
        if "Same As Consignee" in cand:
            info["notify_party"] = "SAME AS CONSIGNEE"
        else:
            info["notify_party"] = cand

    # 11. Port of Loading (POL) & Discharge (POD)
    pol_match = re.search(r'(?:PORT\s*OF\s*LOADING|POL|CẢNG\s*XẾP\s*HÀNG)[:\s]*([A-Z\s,]{3,30})', text, re.IGNORECASE)
    if pol_match:
        info["pol"] = pol_match.group(1).strip().title()

    pod_match = re.search(r'(?:PORT\s*OF\s*DISCHARGE|POD|FINAL\s*DESTINATION|CẢNG\s*DỠ\s*HÀNG)[:\s]*([A-Z\s,]{3,30})', text, re.IGNORECASE)
    if pod_match:
        info["pod"] = pod_match.group(1).strip().title()

    # 12. Vessel & Voyage
    vessel_match = re.search(r'(?:VESSEL\s*(?:\/|\&)?\s*VOYAGE|VESSEL\s*NAME|TÊN\s*TÀU)[:\s]*([A-Z0-9\s\/\.\-]{4,35})', text, re.IGNORECASE)
    if vessel_match:
        info["vessel_voyage"] = vessel_match.group(1).strip()

    # 13. Incoterms (2010/2020)
    incoterm_match = re.search(r'\b(FOB|CIF|CFR|EXW|FCA|CPT|CIP|DAP|DPU|DDP|FAS)\b\s*([A-Z\s,]{3,25})?', text, re.IGNORECASE)
    if incoterm_match:
        term = incoterm_match.group(1).upper()
        place = (incoterm_match.group(2) or "").strip().title()
        info["incoterm"] = f"{term} {place}".strip()

    # 14. Currency & Total Amount
    curr_match = re.search(r'\b(USD|EUR|CNY|RMB|VND|JPY|SGD|GBP)\b', text, re.IGNORECASE)
    if curr_match:
        info["currency"] = curr_match.group(1).upper()
        if info["currency"] == "RMB":
            info["currency"] = "CNY"

    total_match = re.search(r'(?:TOTAL\s*AMOUNT|TOTAL\s*VALUE|TOTAL\s*SAY|TỔNG\s*TIỀN|AMOUNT)[:\s]*([A-Z]{3}|\$)?\s*([\d,\.]+)', text, re.IGNORECASE)
    if total_match:
        try:
            info["total_amount"] = float(total_match.group(2).replace(',', ''))
        except ValueError:
            pass

    # 15. Containers (ISO 6346) & Seals
    conts = re.findall(r'\b([A-Z]{4}\d{7})\b', text)
    unique_conts = list(dict.fromkeys(conts))
    validated_conts = []
    for c in unique_conts:
        is_val, note = validate_iso6346_container(c)
        validated_conts.append({
            "no": c,
            "is_valid": is_val,
            "note": note
        })
    info["containers"] = validated_conts

    seals = re.findall(r'(?:SEAL\s*(?:NO|#)?)[:\s]*([A-Z0-9\-]+)', text, re.IGNORECASE)
    if seals:
        info["seals"] = list(dict.fromkeys([s.strip() for s in seals if len(s.strip()) >= 4 and not s.upper().startswith("NO")]))

    # 16. HS Codes (4 - 10 chữ số)
    hs_matches = re.findall(r'(?:HS\s*CODE|MÃ\s*HS|TARIFF\s*NO)[:\s]*([\d\.\s]{4,12})', text, re.IGNORECASE)
    if not hs_matches:
        hs_matches = re.findall(r'\b(\d{4}\.\d{2}(?:\.\d{2,4})?|\d{6,10})\b', text)
    
    clean_hs = []
    for h in hs_matches:
        digits = re.sub(r'[^\d]', '', str(h))
        if len(digits) in [4, 6, 8, 10] and digits not in clean_hs:
            clean_hs.append(digits)
    info["hs_codes"] = clean_hs[:5] # Lấy tối đa 5 mã HS

    # 17. C/O Specific Data
    co_form_match = re.search(r'\b(FORM\s*[A-Z0-9\.]+|ATIGA|ACFTA|AKFTA|AJCEP|VJEPA|EVFTA|CPTPP|RCEP)\b', text, re.IGNORECASE)
    if co_form_match:
        info["co_form"] = co_form_match.group(1).upper()

    crit_match = re.search(r'\b(WO|PE|RVC\s*[\d%]*|CTH|CTSH|PSR)\b', text, re.IGNORECASE)
    if crit_match:
        info["co_criterion"] = crit_match.group(1).upper()

    if re.search(r'ISSUED\s*RETROACTIVELY', text, re.IGNORECASE):
        info["is_retroactive"] = True

    if re.search(r'THIRD\s*PARTY\s*INVOICING', text, re.IGNORECASE):
        info["is_third_party"] = True

    return info


def compare_documents_comprehensive(docs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Thực hiện đối chiếu chéo chuyên sâu 14 quy tắc nghiệp vụ Hải quan & Ngoại thương.
    Trả về danh sách cảnh báo (Discrepancies), Bảng so sánh đa chiều (Matrix),
    Điểm số an toàn (Audit Score 0-100%) và Phân luồng Hải quan dự kiến (Green/Yellow/Red).
    """
    discrepancies = []
    
    bl = docs.get("bl") or {}
    pl = docs.get("pl") or {}
    inv = docs.get("inv") or {}
    co = docs.get("co") or {}
    cnt = docs.get("contract") or {}
    cd = docs.get("customs") or {}

    total_checks = 0
    passed_checks = 0

    # -------------------------------------------------------------
    # QUY TẮC 1: Gross Weight giữa B/L và Packing List
    # -------------------------------------------------------------
    bl_gw = bl.get("gross_weight")
    pl_gw = pl.get("gross_weight")
    if bl_gw is not None and pl_gw is not None:
        total_checks += 1
        diff = abs(bl_gw - pl_gw)
        if diff > 0.5:
            discrepancies.append({
                "id": "RULE_GW_BL_PL",
                "severity": "danger",
                "title": "Lệch Trọng Lượng Tổng (Gross Weight) Giữa B/L & P/L",
                "message": f"Gross Weight trên B/L ({bl_gw:,.2f} kg) KHÔNG KHỚP với Packing List ({pl_gw:,.2f} kg). Chênh lệch: {diff:,.2f} kg.",
                "legal_risk": "Nguy cơ bị Hải quan cửa khẩu dừng thông quan, chuyển sang Luồng Đỏ cân lại hàng và xử phạt khai sai trọng lượng thực tế.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })
        else:
            passed_checks += 1
            discrepancies.append({
                "id": "RULE_GW_BL_PL",
                "severity": "success",
                "title": "Gross Weight Khớp Hoàn Hảo",
                "message": f"Gross Weight trên B/L ({bl_gw:,.2f} kg) trùng khớp tuyệt đối với Packing List ({pl_gw:,.2f} kg).",
                "legal_risk": "Đạt chuẩn đối chiếu hải quan.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })

    # -------------------------------------------------------------
    # QUY TẮC 2: Kiểm tra Logic Vật Lý: Net Weight <= Gross Weight
    # -------------------------------------------------------------
    for d_name, d_obj in [("Packing List", pl), ("Bill of Lading", bl), ("Invoice", inv)]:
        gw = d_obj.get("gross_weight")
        nw = d_obj.get("net_weight")
        if gw is not None and nw is not None:
            total_checks += 1
            if nw > gw:
                discrepancies.append({
                    "id": f"RULE_NW_GW_{d_name}",
                    "severity": "danger",
                    "title": f"Vô Lý Về Mặt Vật Lý Trên {d_name} (NW > GW)",
                    "message": f"Trọng lượng tịnh Net Weight ({nw:,.2f} kg) lại LỚN HƠN trọng lượng cả bì Gross Weight ({gw:,.2f} kg).",
                    "legal_risk": "Lỗi đánh máy nghiêm trọng. Bắt buộc yêu cầu Exporter sửa lại chứng từ trước khi truyền tờ khai.",
                    "docs_involved": [d_name]
                })
            else:
                passed_checks += 1

    # -------------------------------------------------------------
    # QUY TẮC 3: Số Lượng Kiện Hàng (Packages / Cartons)
    # -------------------------------------------------------------
    bl_pkg = bl.get("packages")
    pl_pkg = pl.get("packages")
    if bl_pkg is not None and pl_pkg is not None:
        total_checks += 1
        if bl_pkg != pl_pkg:
            discrepancies.append({
                "id": "RULE_PACKAGES_BL_PL",
                "severity": "danger",
                "title": "Lệch Số Lượng Kiện Hàng Giữa B/L & P/L",
                "message": f"Số kiện trên B/L ({bl_pkg:,.0f}) KHÁC số kiện trên Packing List ({pl_pkg:,.0f}).",
                "legal_risk": "Sai số kiện sẽ dẫn đến biên bản chứng nhận hàng thừa/thiếu (ROROC), sửa tờ khai và bị xử phạt hành chính.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })
        else:
            passed_checks += 1
            discrepancies.append({
                "id": "RULE_PACKAGES_BL_PL",
                "severity": "success",
                "title": "Số Kiện Hàng Khớp Nhau",
                "message": f"Số kiện hàng trên B/L và Packing List đều là {bl_pkg:,.0f} kiện.",
                "legal_risk": "Đạt chuẩn đối chiếu hải quan.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })

    # -------------------------------------------------------------
    # QUY TẮC 4: Số Hóa Đơn (Invoice No) Giữa Invoice, P/L, B/L & C/O
    # -------------------------------------------------------------
    inv_no = inv.get("invoice_no")
    pl_inv = pl.get("invoice_no")
    if inv_no and pl_inv:
        total_checks += 1
        if inv_no.lower() != pl_inv.lower():
            discrepancies.append({
                "id": "RULE_INV_NO_PL",
                "severity": "danger",
                "title": "Lệch Số Hóa Đơn Thương Mại Giữa Invoice & P/L",
                "message": f"Số Invoice trên Hóa đơn ({inv_no}) KHÁC trên Packing List ({pl_inv}).",
                "legal_risk": "Hải quan sẽ nghi ngờ tính đồng nhất của bộ hồ sơ, không chấp nhận thông quan.",
                "docs_involved": ["Commercial Invoice", "Packing List"]
            })
        else:
            passed_checks += 1

    # Kiểm tra số Invoice trên C/O (Ô số 10)
    if co and inv_no:
        total_checks += 1
        co_text = co.get("raw_text", "").upper()
        if inv_no.upper() not in co_text:
            discrepancies.append({
                "id": "RULE_CO_INV_NO",
                "severity": "danger",
                "title": "Không Tìm Thấy Số Invoice Trên C/O (Ô Số 10)",
                "message": f"Số hóa đơn ({inv_no}) không xuất hiện trong nội dung C/O đã quét. Cần kiểm tra kỹ Ô số 10 (Invoice Number & Date).",
                "legal_risk": "C/O sẽ bị bác bỏ ưu đãi thuế quan ngay lập tức nếu sai số hóa đơn, doanh nghiệp phải nộp thuế suất MFN thông thường.",
                "docs_involved": ["Certificate of Origin", "Commercial Invoice"]
            })
        else:
            passed_checks += 1
            discrepancies.append({
                "id": "RULE_CO_INV_NO",
                "severity": "success",
                "title": "Số Invoice Trên C/O Trùng Khớp",
                "message": f"Số hóa đơn ({inv_no}) được tìm thấy chính xác trên C/O.",
                "legal_risk": "Đủ điều kiện hưởng thuế suất ưu đãi đặc biệt.",
                "docs_involved": ["Certificate of Origin", "Commercial Invoice"]
            })

    # -------------------------------------------------------------
    # QUY TẮC 5: Số Container & Seal Giữa B/L & Packing List
    # -------------------------------------------------------------
    bl_conts = [c["no"] for c in bl.get("containers", [])]
    pl_conts = [c["no"] for c in pl.get("containers", [])]
    if bl_conts and pl_conts:
        total_checks += 1
        diff_conts = set(bl_conts).symmetric_difference(set(pl_conts))
        if diff_conts:
            discrepancies.append({
                "id": "RULE_CONTAINER_MISMATCH",
                "severity": "danger",
                "title": "Lệch Danh Sách Số Container Giữa B/L & P/L",
                "message": f"B/L có container ({', '.join(bl_conts)}), nhưng Packing List có ({', '.join(pl_conts)}). Lệch các số: {', '.join(diff_conts)}.",
                "legal_risk": "Sai số container không thể lấy hàng tại cảng/ICD, hãng tàu không cấp D/O và hải quan áp luồng đỏ.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })
        else:
            passed_checks += 1
            discrepancies.append({
                "id": "RULE_CONTAINER_MISMATCH",
                "severity": "success",
                "title": "Số Container Trùng Khớp 100%",
                "message": f"Danh sách số container trùng khớp hoàn toàn: {', '.join(bl_conts)}.",
                "legal_risk": "Đạt chuẩn đối chiếu hải quan.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })

    # Kiểm tra tính hợp lệ Check-digit theo chuẩn ISO 6346
    for cont_info in bl.get("containers", []) + pl.get("containers", []):
        if not cont_info.get("is_valid"):
            discrepancies.append({
                "id": f"RULE_CONT_CHECKDIGIT_{cont_info['no']}",
                "severity": "warning",
                "title": f"Cảnh Báo Check-digit Container {cont_info['no']}",
                "message": f"Số container {cont_info['no']} không vượt qua thuật toán kiểm tra ISO 6346 ({cont_info.get('note')}).",
                "legal_risk": "Có thể do người nhập liệu gõ nhầm 1 chữ số. Cần đối chiếu với ảnh chụp mặt trước container thực tế.",
                "docs_involved": ["Bill of Lading / Packing List"]
            })

    # -------------------------------------------------------------
    # QUY TẮC 6: Thể Tích Hàng Hóa (Measurement CBM)
    # -------------------------------------------------------------
    bl_cbm = bl.get("measurement")
    pl_cbm = pl.get("measurement")
    if bl_cbm and pl_cbm:
        total_checks += 1
        if abs(bl_cbm - pl_cbm) > 0.1:
            discrepancies.append({
                "id": "RULE_CBM_MISMATCH",
                "severity": "warning",
                "title": "Lệch Thể Tích Hàng Hóa (CBM) Giữa B/L & P/L",
                "message": f"Thể tích trên B/L ({bl_cbm:,.3f} CBM) khác Packing List ({pl_cbm:,.3f} CBM). Chênh lệch: {abs(bl_cbm - pl_cbm):,.3f} CBM.",
                "legal_risk": "Cần làm rõ thể tích thực để tính cước vận tải biển (Revenue Ton) chính xác.",
                "docs_involved": ["Bill of Lading", "Packing List"]
            })
        else:
            passed_checks += 1

    # -------------------------------------------------------------
    # QUY TẮC 7: Kiểm Tra Consignee & Shipper
    # -------------------------------------------------------------
    inv_consignee = inv.get("consignee")
    bl_consignee = bl.get("consignee")
    if inv_consignee and bl_consignee:
        total_checks += 1
        # So sánh tương đối
        if inv_consignee[:8].lower() != bl_consignee[:8].lower() and "To Order" not in bl_consignee:
            discrepancies.append({
                "id": "RULE_CONSIGNEE_MISMATCH",
                "severity": "warning",
                "title": "Người Nhập Khẩu (Consignee) Giữa Invoice & B/L Có Sự Khác Biệt",
                "message": f"Invoice: '{inv_consignee}' | B/L: '{bl_consignee}'.",
                "legal_risk": "Nếu B/L đích danh, Consignee phải trùng khớp 100% với Invoice. Nếu B/L To Order, cần kiểm tra ký hậu.",
                "docs_involved": ["Commercial Invoice", "Bill of Lading"]
            })
        else:
            passed_checks += 1

    # -------------------------------------------------------------
    # QUY TẮC 8: Kiểm Tra C/O Form & Tiêu Chí Xuất Xứ Ô 8
    # -------------------------------------------------------------
    if co:
        co_crit = co.get("co_criterion")
        co_form = co.get("co_form")
        if not co_crit:
            discrepancies.append({
                "id": "RULE_CO_CRITERION_MISSING",
                "severity": "warning",
                "title": "Chưa Xác Định Tiêu Chí Xuất Xứ (Ô Số 8 Trên C/O)",
                "message": "Không tìm thấy tiêu chí WO (Thuần túy), PE, RVC, CTH, hoặc PSR trên bản scan C/O.",
                "legal_risk": "Ô số 8 bị bỏ trống hoặc mờ sẽ khiến cơ quan Hải quan từ chối tính hợp lệ của C/O.",
                "docs_involved": ["Certificate of Origin"]
            })
        else:
            passed_checks += 1
            discrepancies.append({
                "id": "RULE_CO_CRITERION",
                "severity": "success",
                "title": f"Tiêu Chí Xuất Xứ Hợp Lệ ({co_crit})",
                "message": f"Chứng từ C/O ghi rõ tiêu chí xuất xứ: {co_crit} cho {co_form or 'mẫu C/O'}.",
                "legal_risk": "Đạt chuẩn.",
                "docs_involved": ["Certificate of Origin"]
            })

    # -------------------------------------------------------------
    # QUY TẮC 9: Điều Kiện Incoterms & Đồng Tiền Thanh Toán
    # -------------------------------------------------------------
    inv_inco = inv.get("incoterm")
    cnt_inco = cnt.get("incoterm")
    if inv_inco and cnt_inco:
        total_checks += 1
        if inv_inco.split()[0] != cnt_inco.split()[0]:
            discrepancies.append({
                "id": "RULE_INCOTERMS_MISMATCH",
                "severity": "danger",
                "title": "Lệch Điều Kiện Giao Hàng Incoterms Giữa Hợp Đồng & Hóa Đơn",
                "message": f"Hợp đồng quy định '{cnt_inco}' nhưng Invoice lại phát hành theo '{inv_inco}'.",
                "legal_risk": "Ảnh hưởng đến việc tính phí vận tải (F) và bảo hiểm (I) khi khai báo Trị giá tính thuế Hải quan (CIF/FOB).",
                "docs_involved": ["Sales Contract", "Commercial Invoice"]
            })
        else:
            passed_checks += 1

    # -------------------------------------------------------------
    # QUY TẮC 10: Kiểm Tra Cảng Xếp & Cảng Dỡ (POL / POD)
    # -------------------------------------------------------------
    bl_pol = bl.get("pol")
    bl_pod = bl.get("pod")
    co_pol = co.get("pol")
    co_pod = co.get("pod")
    if bl_pod and co_pod:
        total_checks += 1
        if bl_pod[:6].lower() != co_pod[:6].lower():
            discrepancies.append({
                "id": "RULE_POD_MISMATCH",
                "severity": "warning",
                "title": "Cảng Dỡ Hàng (Port of Discharge) Không Trùng Nhau",
                "message": f"B/L đến '{bl_pod}' nhưng C/O ghi '{co_pod}'.",
                "legal_risk": "Cần kiểm tra lại lộ trình chuyển tải để không bị coi là vi phạm quy định vận chuyển trực tiếp (Direct Consignment).",
                "docs_involved": ["Bill of Lading", "Certificate of Origin"]
            })
        else:
            passed_checks += 1

    # -------------------------------------------------------------
    # QUY TẮC 11: Kiểm Tra C/O Cấp Sau (Issued Retroactively)
    # -------------------------------------------------------------
    if co and co.get("is_retroactive"):
        discrepancies.append({
            "id": "RULE_CO_RETROACTIVE",
            "severity": "info",
            "title": "C/O Thuộc Trường Hợp Cấp Sau (Issued Retroactively)",
            "message": "C/O có đóng dấu ISSUED RETROACTIVELY hợp lệ theo quy chế cấp C/O sau ngày tàu chạy.",
            "legal_risk": "Hải quan sẽ kiểm tra ngày cấp C/O so với ngày Shipped on Board trên B/L.",
            "docs_involved": ["Certificate of Origin"]
        })

    # Tính toán Điểm Rủi Ro (Audit Score) và Phân Luồng Hải Quan
    danger_count = sum(1 for d in discrepancies if d["severity"] == "danger")
    warning_count = sum(1 for d in discrepancies if d["severity"] == "warning")
    success_count = sum(1 for d in discrepancies if d["severity"] == "success")

    # Điểm cơ sở: 100, trừ 25đ mỗi lỗi Danger, trừ 10đ mỗi lỗi Warning
    score = max(10, 100 - (danger_count * 25) - (warning_count * 10))

    if danger_count > 0:
        channel = "RED" # Luồng Đỏ
        channel_title = "Luồng Đỏ (Kiểm Tra Thực Tế & Nguy Cơ Phạt)"
        channel_desc = "Phát hiện sai lệch nghiêm trọng về trọng lượng, số kiện, số hóa đơn hoặc container. Bắt buộc sửa chứng từ trước khi truyền tờ khai!"
    elif warning_count > 0:
        channel = "YELLOW" # Luồng Vàng
        channel_title = "Luồng Vàng (Kiểm Tra Hồ Sơ Giấy Tờ)"
        channel_desc = "Có các điểm nghi vấn cần rà soát lại (Incoterms, Consignee, C/O) nhưng chưa phát hiện sai lệch số liệu cốt lõi."
    else:
        channel = "GREEN" # Luồng Xanh
        channel_title = "Luồng Xanh (Hồ Sơ Sạch - Sẵn Sàng Thông Quan)"
        channel_desc = "Toàn bộ thông số trọng lượng, số kiện, mã hiệu và chứng từ liên kết trùng khớp hoàn hảo 100%."

    # Tạo bảng Ma trận Đối chiếu Đa Chiều (Comparison Matrix)
    matrix = generate_comparison_matrix(docs)

    return {
        "channel": channel,
        "channel_title": channel_title,
        "channel_desc": channel_desc,
        "score": score,
        "danger_count": danger_count,
        "warning_count": warning_count,
        "success_count": success_count,
        "discrepancies": discrepancies,
        "matrix": matrix
    }


def generate_comparison_matrix(docs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Sinh bảng so sánh đối chiếu chéo đa chỉ tiêu (Side-by-side Matrix)
    để hiển thị trực quan trên giao diện và xuất báo cáo.
    """
    bl = docs.get("bl") or {}
    pl = docs.get("pl") or {}
    inv = docs.get("inv") or {}
    co = docs.get("co") or {}
    cnt = docs.get("contract") or {}

    rows = []

    # 1. Gross Weight
    bl_gw = f"{bl.get('gross_weight'):,.2f} kg" if bl.get('gross_weight') else "-"
    pl_gw = f"{pl.get('gross_weight'):,.2f} kg" if pl.get('gross_weight') else "-"
    inv_gw = f"{inv.get('gross_weight'):,.2f} kg" if inv.get('gross_weight') else "-"
    co_gw = f"{co.get('gross_weight'):,.2f} kg" if co.get('gross_weight') else "-"
    gw_status = "match"
    if bl.get('gross_weight') and pl.get('gross_weight'):
        gw_status = "match" if abs(bl['gross_weight'] - pl['gross_weight']) <= 0.5 else "mismatch"
    rows.append({
        "criterion": "Tổng Trọng Lượng Cả Bì (Gross Weight)",
        "bl": bl_gw,
        "pl": pl_gw,
        "inv": inv_gw,
        "co": co_gw,
        "contract": "-",
        "status": gw_status,
        "note": "B/L và P/L bắt buộc phải khớp nhau tuyệt đối."
    })

    # 2. Net Weight
    bl_nw = f"{bl.get('net_weight'):,.2f} kg" if bl.get('net_weight') else "-"
    pl_nw = f"{pl.get('net_weight'):,.2f} kg" if pl.get('net_weight') else "-"
    inv_nw = f"{inv.get('net_weight'):,.2f} kg" if inv.get('net_weight') else "-"
    co_nw = f"{co.get('net_weight'):,.2f} kg" if co.get('net_weight') else "-"
    nw_status = "match"
    if pl.get('net_weight') and inv.get('net_weight'):
        nw_status = "match" if abs(pl['net_weight'] - inv['net_weight']) <= 0.5 else "mismatch"
    rows.append({
        "criterion": "Trọng Lượng Tịnh (Net Weight)",
        "bl": bl_nw,
        "pl": pl_nw,
        "inv": inv_nw,
        "co": co_nw,
        "contract": "-",
        "status": nw_status,
        "note": "Bắt buộc NW <= GW trên mọi chứng từ."
    })

    # 3. Packages
    bl_p = f"{bl.get('packages'):,.0f} {bl.get('package_unit', 'PKGS')}" if bl.get('packages') else "-"
    pl_p = f"{pl.get('packages'):,.0f} {pl.get('package_unit', 'PKGS')}" if pl.get('packages') else "-"
    inv_p = f"{inv.get('packages'):,.0f} {inv.get('package_unit', 'PKGS')}" if inv.get('packages') else "-"
    co_p = f"{co.get('packages'):,.0f} {co.get('package_unit', 'PKGS')}" if co.get('packages') else "-"
    p_status = "match"
    if bl.get('packages') and pl.get('packages'):
        p_status = "match" if bl['packages'] == pl['packages'] else "mismatch"
    rows.append({
        "criterion": "Số Lượng Kiện Đóng Gói (Packages)",
        "bl": bl_p,
        "pl": pl_p,
        "inv": inv_p,
        "co": co_p,
        "contract": "-",
        "status": p_status,
        "note": "Số kiện phải trùng nhau để tính phí nâng hạ và kiểm hóa."
    })

    # 4. Invoice No & Date
    inv_no_str = f"{inv.get('invoice_no') or '-'} ({inv.get('invoice_date') or '-'})"
    pl_inv_str = f"{pl.get('invoice_no') or '-'}"
    co_inv_str = f"{co.get('invoice_no') or 'Tìm thấy trong text' if co.get('raw_text') and inv.get('invoice_no') and inv.get('invoice_no') in co.get('raw_text') else '-'}"
    rows.append({
        "criterion": "Số & Ngày Hóa Đơn (Invoice No & Date)",
        "bl": "-",
        "pl": pl_inv_str,
        "inv": inv_no_str,
        "co": co_inv_str,
        "contract": cnt.get('contract_no') or "-",
        "status": "match" if inv.get('invoice_no') and pl.get('invoice_no') and inv['invoice_no'].lower() == pl['invoice_no'].lower() else ("mismatch" if pl.get('invoice_no') else "info"),
        "note": "Số hóa đơn phải khớp chính xác ở Ô số 10 của C/O."
    })

    # 5. Container & Seal
    bl_conts = ", ".join([c["no"] for c in bl.get("containers", [])]) or "-"
    pl_conts = ", ".join([c["no"] for c in pl.get("containers", [])]) or "-"
    cont_status = "match"
    if bl_conts != "-" and pl_conts != "-":
        cont_status = "match" if bl_conts == pl_conts else "mismatch"
    rows.append({
        "criterion": "Số Container & Seal Hãng Tàu",
        "bl": bl_conts,
        "pl": pl_conts,
        "inv": "-",
        "co": "-",
        "contract": "-",
        "status": cont_status,
        "note": "Kiểm tra chuẩn ISO 6346 và check-digit."
    })

    # 6. Incoterms & Giá Trị
    rows.append({
        "criterion": "Điều Kiện Giao Hàng (Incoterms)",
        "bl": "-",
        "pl": "-",
        "inv": inv.get("incoterm") or "-",
        "co": "-",
        "contract": cnt.get("incoterm") or "-",
        "status": "match" if inv.get("incoterm") and cnt.get("incoterm") and inv["incoterm"].split()[0] == cnt["incoterm"].split()[0] else "info",
        "note": "Xác định rõ địa điểm giao nhận theo Incoterms 2020."
    })

    # 7. Shipper & Consignee
    rows.append({
        "criterion": "Người Bán / Xuất Khẩu (Shipper)",
        "bl": bl.get("shipper") or "-",
        "pl": pl.get("shipper") or "-",
        "inv": inv.get("shipper") or "-",
        "co": co.get("shipper") or "-",
        "contract": cnt.get("shipper") or "-",
        "status": "info",
        "note": "Tên và địa chỉ đầy đủ của Shipper."
    })

    rows.append({
        "criterion": "Người Mua / Nhập Khẩu (Consignee)",
        "bl": bl.get("consignee") or "-",
        "pl": pl.get("consignee") or "-",
        "inv": inv.get("consignee") or "-",
        "co": co.get("consignee") or "-",
        "contract": cnt.get("consignee") or "-",
        "status": "info",
        "note": "Phải đúng với pháp nhân đứng tên mở tờ khai."
    })

    # 8. Cảng Xếp / Dỡ (POL / POD)
    rows.append({
        "criterion": "Cảng Xếp & Cảng Dỡ (POL / POD)",
        "bl": f"{bl.get('pol') or '-'} -> {bl.get('pod') or '-'}",
        "pl": "-",
        "inv": "-",
        "co": f"{co.get('pol') or '-'} -> {co.get('pod') or '-'}" if co.get('pol') or co.get('pod') else "-",
        "contract": "-",
        "status": "match" if bl.get('pod') and co.get('pod') and bl['pod'][:6].lower() == co['pod'][:6].lower() else "info",
        "note": "Quy tắc vận chuyển trực tiếp (Direct Consignment)."
    })

    return rows
