"""Vòng lặp Helpdesk Agent có ngân sách bước và bộ phát hiện lặp (dựa trên s1_03 & s1_04)."""

import argparse
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from src.intent_classifier import classify_intent
from src.llm_client import assistant_msg, chat, tool_msg
from src.schemas import IntentClassification
from src.tools import TOOL_REGISTRY, TOOL_SCHEMAS

AGENT_SYSTEM_PROMPT = """Bạn là trợ lý Chăm sóc Khách hàng tuyến đầu của chuỗi nhà hàng Vị Việt.
Thông tin cơ bản của Vị Việt:
- Giờ hoạt động: 07:00 – 22:00 hằng ngày.
- 3 chi nhánh tại TP.HCM: Phường Sài Gòn, Phường Chợ Lớn, Phường Thủ Đức.
- Thực đơn 3 miền: Phở bò đặc biệt, Bún chả Hà Nội, Bánh cuốn nóng, Bún bò Huế, Mì Quảng, Bánh mì heo quay, Cơm tấm sườn bì chả, Bánh xèo miền Tây, Gỏi cuốn tôm thịt, Bún thịt nướng và các thức uống đặc trưng từng miền.

Nguyên tắc bắt buộc:
1. Luôn dùng công cụ `lookup_order` hoặc `check_inventory` để lấy dữ liệu thật trước khi trả lời về đơn hàng, giá bán hoặc tình trạng còn món. Tuyệt đối không tự bịa thông tin.
2. Có thể gọi nhiều công cụ liên tiếp nếu câu hỏi cần kiểm tra cả đơn hàng lẫn tồn kho món ăn. Không lặp lại y hệt một lần gọi công cụ đã thất bại.
3. Với yêu cầu khiếu nại/hoàn tiền (`complaint_refund`) hoặc hủy/chỉnh sửa đơn (`modify_cancel_order`): nếu có mã đơn hoặc SĐT thì tra cứu đơn trước để nắm tình trạng, sau đó phản hồi lịch sự và thông báo sẽ chuyển nhân viên CSKH hỗ trợ trực tiếp.
4. Trả lời bằng tiếng Việt tự nhiên, ngắn gọn, rõ ràng và thân thiện."""


@dataclass
class AgentResult:
    """Kết quả đầy đủ của một lượt chạy Helpdesk Agent."""

    user_message: str
    triage: Optional[IntentClassification]
    steps_used: int
    stop_reason: str
    answer: str
    trace: list[dict[str, Any]] = field(default_factory=list)
    handoff_to_human: bool = False


def run_helpdesk_agent(
    user_message: str,
    max_steps: int = 6,
    max_repeats: Optional[int] = 2,
    chat_fn: Callable[..., dict[str, Any]] = chat,
    tool_registry: Optional[dict[str, Callable[..., dict[str, Any]]]] = None,
    tool_schemas: Optional[list[dict[str, Any]]] = None,
    skip_triage: bool = False,
) -> AgentResult:
    """Chạy vòng lặp Agent với ngân sách bước (max_steps) và phát hiện lặp (max_repeats)."""
    registry = TOOL_REGISTRY if tool_registry is None else tool_registry
    schemas = TOOL_SCHEMAS if tool_schemas is None else tool_schemas

    triage: Optional[IntentClassification] = None
    if not skip_triage:
        try:
            triage = classify_intent(user_message)
        except ValueError as exc:
            return AgentResult(
                user_message=user_message,
                triage=None,
                steps_used=0,
                stop_reason="triage_failed",
                answer=(
                    "Xin lỗi, hệ thống chưa phân loại được yêu cầu của bạn. "
                    f"Yêu cầu sẽ được chuyển cho nhân viên CSKH hỗ trợ ({exc})."
                ),
                handoff_to_human=True,
            )

    user_content = user_message
    if triage is not None:
        triage_json = json.dumps(triage.model_dump(), ensure_ascii=False)
        user_content = (
            f"{user_message}\n\n"
            f"[Phân loại sơ bộ từ hệ thống: {triage_json}]"
        )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    seen_calls: dict[str, int] = {}
    trace: list[dict[str, Any]] = []

    for step in range(1, max_steps + 1):
        reply = chat_fn(messages, tools=schemas)
        messages.append(assistant_msg(reply))

        if not reply["tool_calls"]:
            handoff = bool(
                triage and triage.intent in {"complaint_refund", "modify_cancel_order"}
            )
            return AgentResult(
                user_message=user_message,
                triage=triage,
                steps_used=step,
                stop_reason="completed",
                answer=(reply["content"] or "").strip(),
                trace=trace,
                handoff_to_human=handoff,
            )

        for call in reply["tool_calls"]:
            call_key = call["name"] + json.dumps(
                call["args"], sort_keys=True, ensure_ascii=False
            )
            seen_calls[call_key] = seen_calls.get(call_key, 0) + 1
            repeat_count = seen_calls[call_key]

            if max_repeats is not None and repeat_count > max_repeats:
                trace.append(
                    {
                        "step": step,
                        "tool_name": call["name"],
                        "args": call["args"],
                        "observation": {"blocked": "loop_detected"},
                        "repeat_count": repeat_count,
                    }
                )
                return AgentResult(
                    user_message=user_message,
                    triage=triage,
                    steps_used=step,
                    stop_reason="loop_detected",
                    answer=(
                        f"Phát hiện lặp công cụ '{call['name']}' quá {max_repeats} lần "
                        "(lần thứ "
                        f"{repeat_count}). Đã dừng an toàn và chuyển cho nhân viên CSKH."
                    ),
                    trace=trace,
                    handoff_to_human=True,
                )

            fn = registry.get(call["name"])
            if fn is None:
                observation: dict[str, Any] = {
                    "error": f"Công cụ không tồn tại: {call['name']}"
                }
            else:
                try:
                    observation = fn(**call["args"])
                except TypeError as exc:
                    observation = {"error": f"Tham số không hợp lệ: {exc}"}

            trace.append(
                {
                    "step": step,
                    "tool_name": call["name"],
                    "args": call["args"],
                    "observation": observation,
                    "repeat_count": repeat_count,
                }
            )
            messages.append(tool_msg(call["id"], observation))

    return AgentResult(
        user_message=user_message,
        triage=triage,
        steps_used=max_steps,
        stop_reason="budget_exhausted",
        answer=(
            f"Đã sử dụng hết ngân sách {max_steps} bước nhưng chưa hoàn tất câu trả lời. "
            "Yêu cầu được chuyển cho nhân viên CSKH xử lý tiếp."
        ),
        trace=trace,
        handoff_to_human=True,
    )


def format_agent_result(result: AgentResult) -> str:
    """Định dạng kết quả chạy Agent thành văn bản dễ đọc."""
    lines = [
        f"Khách hàng : {result.user_message}",
        f"Phân loại  : {result.triage.model_dump() if result.triage else None}",
        f"Trạng thái : {result.stop_reason} (số bước: {result.steps_used}, chuyển CSKH: {result.handoff_to_human})",
        "Nhật ký gọi tool:",
    ]
    if not result.trace:
        lines.append("  (không gọi tool)")
    else:
        for item in result.trace:
            obs_text = json.dumps(item["observation"], ensure_ascii=False)
            lines.append(
                f"  - Bước {item['step']} [lần {item['repeat_count']}]: "
                f"{item['tool_name']}({json.dumps(item['args'], ensure_ascii=False)}) -> {obs_text}"
            )
    lines.append(f"Phản hồi   : {result.answer}")
    return "\n".join(lines)


def _demo_stop_conditions() -> None:
    """Minh họa offline 2 điều kiện dừng của Harness (budget & loop detector)."""

    def broken_lookup(**kwargs: Any) -> dict[str, Any]:
        return {"error": "orders service timeout"}

    def stubborn_fake_model(
        messages: list[dict[str, Any]], tools: Optional[list[dict[str, Any]]] = None
    ) -> dict[str, Any]:
        return {
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{len(messages)}",
                    "name": "lookup_order",
                    "args": {"order_id": "DH1001"},
                }
            ],
        }

    broken_registry = {"lookup_order": broken_lookup}
    print("=== Demo offline: không có bộ phát hiện lặp (chạm trần ngân sách) ===")
    res_budget = run_helpdesk_agent(
        "Kiểm tra đơn DH1001",
        max_steps=3,
        max_repeats=None,
        chat_fn=stubborn_fake_model,
        tool_registry=broken_registry,
        skip_triage=True,
    )
    print(format_agent_result(res_budget))

    print("\n=== Demo offline: có bộ phát hiện lặp (max_repeats=2) ===")
    res_loop = run_helpdesk_agent(
        "Kiểm tra đơn DH1001",
        max_steps=8,
        max_repeats=2,
        chat_fn=stubborn_fake_model,
        tool_registry=broken_registry,
        skip_triage=True,
    )
    print(format_agent_result(res_loop))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy thử Helpdesk Agent Vị Việt.")
    parser.add_argument(
        "--query",
        type=str,
        default="Đơn DH1001 của mình giao tới đâu rồi? SĐT 0909123456",
        help="Câu hỏi của khách hàng",
    )
    parser.add_argument("--budget", type=int, default=6, help="Ngân sách số bước tối đa")
    parser.add_argument(
        "--max-repeats",
        type=int,
        default=2,
        help="Số lần lặp tối đa của cùng một tool call giống hệt nhau",
    )
    parser.add_argument(
        "--demo-stops",
        action="store_true",
        help="Chạy demo offline cho điều kiện dừng budget và loop detector",
    )
    args = parser.parse_args()

    if args.demo_stops:
        _demo_stop_conditions()
    else:
        output = run_helpdesk_agent(
            args.query,
            max_steps=args.budget,
            max_repeats=args.max_repeats,
        )
        print(format_agent_result(output))
