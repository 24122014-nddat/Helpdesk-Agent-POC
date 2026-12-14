"""Bộ phân loại ý định khách hàng dùng Structured Output + kiểm chứng Pydantic."""

import json
from typing import Optional

from pydantic import ValidationError

from src.llm_client import chat
from src.schemas import IntentClassification

SYSTEM_PROMPT = """Bạn là bộ phân loại ý định tin nhắn CSKH của chuỗi nhà hàng Vị Việt.
Phân loại tin nhắn khách hàng vào đúng 1 trong các nhóm `intent` sau:
- track_order: hỏi trạng thái giao hàng, vị trí, tiến độ đơn hàng.
- check_inventory: hỏi món ăn/thức uống còn hay hết, tồn kho tại chi nhánh.
- complaint_refund: khiếu nại chất lượng món ăn, giao thiếu/sai món, yêu cầu đổi món hoặc hoàn tiền.
- modify_cancel_order: yêu cầu đổi món, đổi địa chỉ, thay đổi ghi chú hoặc hủy đơn hàng.
- menu_store_info: hỏi thực đơn, giá bán, khuyến mãi, giờ mở cửa hoặc danh sách chi nhánh.
- other: các nội dung ngoài phạm vi trên.

Quy tắc:
- Chỉ trả về JSON hợp lệ theo schema đã cung cấp, không thêm lời giải thích.
- Không tự bịa `order_id` hoặc `phone` nếu khách không nhắc tới (trả về null)."""


def parse_intent_response(raw_text: str) -> IntentClassification:
    """Tách đoạn JSON từ phản hồi của model và kiểm chứng bằng Pydantic."""
    start, end = raw_text.find("{"), raw_text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("Không tìm thấy đối tượng JSON trong phản hồi")
    payload = json.loads(raw_text[start : end + 1])
    return IntentClassification.model_validate(payload)


def validate_intent_response(
    raw_text: str,
) -> tuple[Optional[IntentClassification], Optional[str]]:
    """Trả về (IntentClassification, None) nếu hợp lệ, ngược lại trả (None, lỗi ngắn)."""
    try:
        return parse_intent_response(raw_text), None
    except (ValidationError, ValueError) as exc:
        if isinstance(exc, ValidationError):
            details = "; ".join(
                f"{err['loc'][0] if err['loc'] else 'json'}: {err['msg']}"
                for err in exc.errors()
            )
            return None, details
        return None, f"JSON không hợp lệ: {exc}"


def classify_intent(user_message: str, max_attempts: int = 3) -> IntentClassification:
    """Phân loại ý định khách hàng với vòng lặp validate + retry khi sai schema."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    schema = IntentClassification.model_json_schema()

    for _attempt in range(1, max_attempts + 1):
        reply = chat(
            messages,
            json_schema=schema,
            schema_name="intent_classification",
        )
        raw = reply["content"] or ""
        parsed, error = validate_intent_response(raw)
        if parsed is not None:
            return parsed
        messages.extend(
            [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        f"Lỗi kiểm chứng dữ liệu: {error}. "
                        "Hãy trả về duy nhất JSON đúng schema."
                    ),
                },
            ]
        )

    raise ValueError(
        f"Không thể phân loại ý định hợp lệ sau {max_attempts} lần thử."
    )


if __name__ == "__main__":
    sample_queries = [
        "Đơn dh1001 của mình giao tới đâu rồi? SĐT 0909 123 456",
        "Chi nhánh Phường Sài Gòn còn Phở bò đặc biệt với Bún bò Huế không shop?",
        "Đơn DH1002 giao thiếu gỏi cuốn và nước dùng bị nguội, cho mình đổi hoặc hoàn tiền",
        "Quán mở cửa tới mấy giờ? Cơm tấm sườn bì chả bao nhiêu tiền?",
    ]
    for idx, query in enumerate(sample_queries, start=1):
        result = classify_intent(query)
        print(f"[{idx}] Input : {query}")
        print(f"    Output: {result.model_dump()}")
