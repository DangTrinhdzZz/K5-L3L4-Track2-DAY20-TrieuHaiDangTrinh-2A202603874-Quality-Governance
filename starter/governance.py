import re

from lib.types import (AccessRequest, Classification, Decision, GatewayConnection,
                       PiiSpan, PiiType, Principal)
from lib.vn_codes import PROVINCE_CODES

# Mẫu email cấp sẵn. Mẫu điện thoại và CCCD viết theo bảng trong docs/POLICY.md.
_EMAIL = r"[A-Za-z0-9!#$%&'*+/=?^_\x60{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_\x60{|}~-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,63}"

# Câu lệnh cố định của PEP. Tham số duy nhất là vùng lấy từ Decision.
_QUERY = ("SELECT order_id, region, order_status, amount_vnd, masked_email, delivery_note "
          "FROM serving.orders_agent WHERE region = ? ORDER BY order_id")



def detect_pii(value: str | None) -> PiiType | None:
    """Nhận một giá trị chuỗi hoặc None.
    Trả EMAIL, PHONE, NATIONAL_ID khi toàn giá trị khớp, ngược lại trả None.
    Giá trị trống và mã đơn lẫn trong chuỗi được loại. Xét mã tỉnh cho CCCD.
    Số di động có 9 chữ số sau +84 có thể khớp PHONE, còn hotline 1900 6868 thì không.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not isinstance(value,str) or not value: return None
    if re.fullmatch(_EMAIL,value): return "EMAIL"
    if re.fullmatch(r"(?:\+84\s?|0)(?:3|5|7|8|9)\d{8}", re.sub(r"[ .-]","",value)): return "PHONE"
    digits=re.sub(r"\D","",value)
    if re.fullmatch(r"\d{12}",digits) and digits[:3] in PROVINCE_CODES: return "NATIONAL_ID"
    return None


def find_pii_spans(text: str) -> list[PiiSpan]:
    """Nhận văn bản tự do, ví dụ ghi chú giao hàng.
    Trả danh sách PiiSpan theo thứ tự vị trí, offset đầu bao gồm và cuối loại trừ.
    Văn bản rỗng cho danh sách rỗng. Bỏ match nằm giữa mã nghiệp vụ và tránh span chồng lấp.
    Chuỗi `Mã 240000` có 0 span. Chuỗi chứa một email độc lập có 1 span.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not text: return []
    patterns=[
        ("EMAIL", rf"(?<![A-Za-z0-9]){_EMAIL}(?![A-Za-z0-9])"),
        ("PHONE", r"(?<![A-Za-z0-9_.-])(?:\+84\s?|0)(?:3|5|7|8|9)(?:\d[ .-]?){7}\d(?![A-Za-z0-9_])"),
        ("NATIONAL_ID", r"(?<![A-Za-z0-9])\d{12}(?![A-Za-z0-9])"),
    ]
    found=[]
    for typ,pat in patterns:
        for m in re.finditer(pat,text):
            if detect_pii(m.group(0))==typ and not any(m.start()<e and s<m.end() for s,e,_ in found): found.append((m.start(),m.end(),typ))
    return [PiiSpan(*x) for x in sorted(found)]


def classify_columns(samples: dict[str, list[str | None]],
                     threshold: float = 0.8) -> dict[str, Classification]:
    """Nhận ánh xạ tên cột sang danh sách mẫu và ngưỡng từ 0 đến 1.
    Trả ánh xạ tên cột sang nhãn Classification.
    Bỏ mẫu trống. Cột là restricted khi tỉ lệ giá trị detect_pii nhận ra đạt ngưỡng,
    ngược lại là internal. Khi không có mẫu sử dụng được, mặc định restricted.
    4/5 giá trị khớp ở ngưỡng 0,8 cho nhãn restricted.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    out={}
    for name,values in samples.items():
        vals=[v for v in values if v not in (None,"")]
        out[name]="restricted" if not vals or sum(detect_pii(v) is not None for v in vals)/len(vals)>=threshold else "internal"
    return out


def decide(principal: Principal | None, request: AccessRequest) -> Decision:
    """Nhận principal từ registry hoặc None và một AccessRequest.
    Trả Decision gồm allow, mã nguyên nhân và vùng tin cậy khi cho phép.
    Thiếu principal, sai danh tính hoặc thiếu vùng bị từ chối. Xét đúng thứ tự lý do.
    Ma trận 8 request fixture có 2 allow và 6 deny, trong đó agent NORTH yêu cầu SOUTH bị từ chối.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if principal is None: return Decision(False,"UNKNOWN_PRINCIPAL")
    if principal.principal_id != request.principal_id: return Decision(False,"IDENTITY_MISMATCH")
    if principal.role != "agent": return Decision(False,"ROLE_DENIED")
    if request.region != principal.region: return Decision(False,"REGION_DENIED")
    if request.resource != "orders_agent": return Decision(False,"RESOURCE_DENIED")
    if request.action != "read": return Decision(False,"ACTION_DENIED")
    return Decision(True,"ALLOW_REGION",principal.region)


def read_orders(con: GatewayConnection, decision: Decision) -> list[dict]:
    """Nhận kết nối gateway và Decision từ PDP.
    Trả hàng của view agent dưới dạng danh sách dict.
    Deny hoặc không có vùng trả danh sách rỗng và không thực thi SQL.
    Khi cho phép: con.execute(_QUERY, [vùng]) trả cursor; cursor.description cho tên cột
    và cursor.fetchall() cho các hàng.
    Trong fixture, một allow NORTH trả 1 hàng 240.000 VND, một deny thực hiện 0 truy vấn.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s67–s82 và s97.
    """
    if not decision.allow or not decision.region: return []
    cur=con.execute(_QUERY,[decision.region])
    return [dict(zip((d[0] for d in cur.description),row)) for row in cur.fetchall()]
