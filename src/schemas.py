"""Định nghĩa schema Pydantic cho phân loại ý định khách hàng (Tính năng 1)."""

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

IntentType = Literal[
    "track_order",
    "check_inventory",
    "complaint_refund",
    "modify_cancel_order",
    "menu_store_info",
    "other",
]


def _normalize_null(value: Any) -> Optional[str]:
    """Chuyển chuỗi rỗng hoặc 'null'/'none' thành None."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none", "n/a"}:
        return None
    return text


class IntentClassification(BaseModel):
    """Kết quả phân loại ý định và trích xuất thực thể từ tin nhắn khách hàng."""

    intent: IntentType = Field(
        description="Loại ý định chính của khách hàng"
    )
    order_id: Optional[str] = Field(
        default=None,
        description="Mã đơn hàng nếu khách có đề cập, ví dụ DH1001; nếu không có thì để null",
    )
    phone: Optional[str] = Field(
        default=None,
        description=(
            "Số điện thoại khách hàng cung cấp gồm 10 chữ số bắt đầu bằng 0, "
            "ví dụ 0909123456; nếu không có thì để null"
        ),
    )

    @field_validator("order_id", mode="before")
    @classmethod
    def clean_order_id(cls, value: Any) -> Optional[str]:
        text = _normalize_null(value)
        if text is None:
            return None
        return text.lstrip("#").strip().upper()

    @field_validator("phone", mode="before")
    @classmethod
    def clean_and_validate_phone(cls, value: Any) -> Optional[str]:
        text = _normalize_null(value)
        if text is None:
            return None
        cleaned = re.sub(r"[\s\-.]+", "", text)
        if cleaned.startswith("+84"):
            cleaned = "0" + cleaned[3:]
        if not re.fullmatch(r"0\d{9}", cleaned):
            raise ValueError("Số điện thoại phải gồm 10 chữ số và bắt đầu bằng số 0")
        return cleaned
