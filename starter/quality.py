from lib.types import BatchAction, RuleResult, RuleSpec


def summarize_rule(rule: RuleSpec, eligible_count: int, bad_ids: list[str]) -> RuleResult:
    """Nhận đặc tả rule, số đơn vị đủ điều kiện và danh sách ID lỗi có thể lặp.
    Trả RuleResult có ID chuẩn hóa, tỷ lệ đạt, outcome, severity và action.
    Mẫu số 0 cho NO_DATA và tỷ lệ None. Báo lỗi nếu số ID lỗi phân biệt vượt mẫu số.
    Q01 có 2/3 đơn vị lỗi, tỷ lệ đạt là 1/3. Q06 có 1/20 đơn vị lỗi vẫn đạt 0,95.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch2 s9–s19 và Ch3 s20–s31.
    """
    if eligible_count < 0 or len(bad_ids) > eligible_count: raise ValueError("invalid counts")
    if eligible_count == 0:
        rate, outcome = None, "NO_DATA"
        action = "WARN" if rule.severity == "WARN" else "HOLD"
    else:
        rate = (eligible_count - len(bad_ids)) / eligible_count
        outcome = "PASS" if rate * 100 >= rule.threshold else "FAIL"
        action = "PASS" if outcome == "PASS" else rule.action
    return RuleResult(rule.rule_id, eligible_count, list(bad_ids), rate, outcome, rule.severity, action)


def decide_action(results: list[RuleResult]) -> BatchAction:
    """Nhận danh sách RuleResult của cùng lô.
    Trả BatchAction nghiêm trọng nhất theo thứ tự của rule.
    Danh sách rỗng trả PASS.
    Một kết quả WARN và một kết quả QUARANTINE cho action QUARANTINE.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch2 s9–s19 và Ch3 s20–s31.
    """
    rank = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}
    return max((r.action for r in results), key=lambda x: rank[x], default="PASS")
