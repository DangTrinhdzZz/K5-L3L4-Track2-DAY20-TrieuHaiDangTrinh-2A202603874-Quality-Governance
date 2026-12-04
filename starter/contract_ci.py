from typing import Literal

from lib.contracts import (contract_columns, contract_primary_key, enum, fixture_valid, logical_type,
                           migration_matches, valid_contract, version)
from lib.types import Approval, Change, CiResult, Contract, Migration, Ownership


def classify_changes(base: Contract, proposed: Contract) -> list[Change]:
    """Nhận hợp đồng ODCS base và candidate đã đọc.
    Trả danh sách Change có trường, dạng thay đổi và mức tương thích.
    Đổi tên được biểu diễn bằng hai thay đổi. Xét cả enum, khóa chính và mô tả.
    Đổi status thành order_status từ 1.4.0 lên 1.5.0 tạo 2 thay đổi phá tương thích.
    kind thuộc REMOVE, ADD, TYPE, REQUIRED, ENUM, DESCRIPTION, CLASSIFICATION, PRIMARY_KEY.
    classification là BREAKING hoặc COMPATIBLE theo docs/CONTRACT_RULES.md.
    Phần cột mất và cột thêm đã cấp sẵn. Cần bổ sung cột chung và khóa chính.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    old, new = contract_columns(base), contract_columns(proposed)
    changes = []
    for field in sorted(old.keys() - new.keys()):
        changes.append(Change(field, "REMOVE", "BREAKING", old[field]))
    for field in sorted(new.keys() - old.keys()):
        classification = "BREAKING" if new[field].get("required") else "COMPATIBLE"
        changes.append(Change(field, "ADD", classification, after=new[field]))
    # Cột chung: dùng logical_type, enum, required, description, classification.
    # Khóa chính: so contract_primary_key(base) với contract_primary_key(proposed).
    for field in sorted(old.keys() & new.keys()):
        a,b=old[field],new[field]
        for kind,before,after in (("TYPE",logical_type(a),logical_type(b)),("REQUIRED",a.get("required",False),b.get("required",False)),("ENUM",enum(a),enum(b)),("DESCRIPTION",a.get("description"),b.get("description")),("CLASSIFICATION",a.get("classification"),b.get("classification"))):
            if before != after:
                breaking=(kind=="TYPE" and not (before=="int" and after=="bigint")) or (kind=="REQUIRED" and after) or (kind=="ENUM" and before is not None and set(after or []) < set(before or []))
                changes.append(Change(field,kind,"BREAKING" if breaking else "COMPATIBLE",before,after))
    if contract_primary_key(base)!=contract_primary_key(proposed): changes.append(Change("__primary_key__","PRIMARY_KEY","BREAKING",contract_primary_key(base),contract_primary_key(proposed)))
    return changes


def required_bump(changes: list[Change]) -> Literal["major", "minor", "patch"]:
    """Nhận danh sách Change từ phép so hợp đồng.
    Trả major, minor hoặc patch tối thiểu theo thay đổi nghiêm trọng nhất.
    Danh sách rỗng có mức tối thiểu patch.
    Thêm 1 cột optional và sửa 1 mô tả yêu cầu minor, ví dụ 1.4.0 lên 1.5.0.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if any(c.classification=="BREAKING" for c in changes): return "major"
    return "minor" if changes else "patch"


def contract_gate(base: Contract, proposed: Contract, migration: Migration | None,
                  trusted_approvals: list[Approval], ownership: Ownership,
                  rows: list[dict[str, object]]) -> CiResult:
    """Nhận base, candidate, migration tùy chọn, registry phê duyệt tin cậy, ownership và các hàng fixture.
    Trả CiResult(decision, reason, fixture_check, changes). decision là PASS hoặc BLOCK.
    reason theo bảng "Thứ tự quyết định" trong docs/CONTRACT_RULES.md. Hai reason khi PASS là
    COMPATIBLE_CHANGE (không tăng major) và MIGRATION_VERIFIED (tăng major).
    fixture_check là SKIPPED khi chưa chạy fixture, PASS hoặc FAIL khi đã chạy.
    version(contract) trả bộ số (major, minor, patch). migration_matches và fixture_valid
    được cấp sẵn trong lib/contracts.py.
    Kiểm hình dạng và phiên bản trước khi kiểm phê duyệt, migration và fixture. Fixture rỗng không xác nhận migration.
    Đổi cột ở 1.5.0 bị BLOCK. Candidate 2.0.0 cần đủ phê duyệt khớp digest và fixture đạt.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if (not valid_contract(base) or not valid_contract(proposed)
            or base.document["id"] != proposed.document["id"]):
        return CiResult("BLOCK", "INVALID_CONTRACT")
    changes = classify_changes(base, proposed)
    changes = classify_changes(base, proposed)
    bump=required_bump(changes); bv,pv=version(base),version(proposed)
    needed=(bv[0]+1,0,0) if bump=="major" else ((bv[0],bv[1]+1,0) if bump=="minor" else (bv[0],bv[1],bv[2]+1))
    if pv < needed: return CiResult("BLOCK", "BREAKING_REQUIRES_MAJOR" if bump=="major" else "VERSION_NOT_INCREMENTED", changes=changes)
    if bump=="major":
        ids={a.consumer_id for a in trusted_approvals if a.to_version==proposed.document["version"] and a.candidate_sha256==proposed.sha256}
        if not ownership.required_consumers <= ids: return CiResult("BLOCK","MISSING_CONSUMER_APPROVAL",changes=changes)
        if migration is None or not migration_matches(base,proposed,migration): return CiResult("BLOCK","MIGRATION_MISMATCH",changes=changes)
        ok=fixture_valid(proposed,rows,migration)
        return CiResult("PASS" if ok else "BLOCK","MIGRATION_VERIFIED" if ok else "FIXTURE_INVALID","PASS" if ok else "FAIL",changes)
    return CiResult("PASS","COMPATIBLE_CHANGE","PASS" if rows and fixture_valid(proposed,rows) else "SKIPPED",changes)
