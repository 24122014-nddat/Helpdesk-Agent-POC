"""Hai công cụ đọc dữ liệu giả JSON cho Helpdesk Agent Vị Việt (Tính năng 2)."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Optional

from src.llm_client import tool_schema

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ORDERS_PATH = DATA_DIR / "orders.json"
INVENTORY_PATH = DATA_DIR / "inventory.json"


def _load_json(path: Path) -> list[dict[str, Any]]:
    """Đọc danh sách bản ghi từ file JSON UTF-8."""
    return json.loads(path.read_text(encoding="utf-8"))


def _normalize_text(text: str) -> str:
    """Chuẩn hóa chuỗi tiếng Việt (bỏ dấu, thường hóa, gom khoảng trắng)."""
    replaced = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", replaced)
    no_marks = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return " ".join(no_marks.lower().split())


def _clean_order_id(order_id: Optional[str]) -> Optional[str]:
    if not order_id:
        return None
    cleaned = str(order_id).strip().lstrip("#").strip().upper()
    return cleaned or None


def _clean_phone(phone: Optional[str]) -> Optional[str]:
    if not phone:
        return None
    cleaned = re.sub(r"[\s\-.]+", "", str(phone).strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    return cleaned or None


def _stock_status(quantity: int) -> str:
    if quantity <= 0:
        return "out_of_stock"
    if quantity <= 5:
        return "low_stock"
    return "in_stock"


def lookup_order(
    order_id: Optional[str] = None,
    phone: Optional[str] = None,
) -> dict[str, Any]:
    """Tra cứu đơn hàng theo mã đơn (order_id) hoặc số điện thoại (phone)."""
    norm_id = _clean_order_id(order_id)
    norm_phone = _clean_phone(phone)

    if not norm_id and not norm_phone:
        return {
            "found": False,
            "error": "Cần cung cấp mã đơn hàng (order_id) hoặc số điện thoại (phone).",
        }

    orders = _load_json(ORDERS_PATH)

    if norm_id:
        match = next((o for o in orders if o["order_id"].upper() == norm_id), None)
        if not match:
            return {
                "found": False,
                "message": f"Không tìm thấy đơn hàng có mã {norm_id}.",
            }
        if norm_phone and match["phone"] != norm_phone:
            return {
                "found": False,
                "error": "Số điện thoại không khớp với mã đơn hàng.",
            }
        return {"found": True, "order": match}

    matches = [o for o in orders if o["phone"] == norm_phone]
    if not matches:
        return {
            "found": False,
            "message": f"Không tìm thấy đơn hàng nào với số điện thoại {norm_phone}.",
        }
    return {"found": True, "count": len(matches), "orders": matches}


def check_inventory(
    item_name: str,
    branch: Optional[str] = None,
) -> dict[str, Any]:
    """Kiểm tra tồn kho món ăn/thức uống theo tên món và tùy chọn chi nhánh."""
    query_item = _normalize_text(item_name or "")
    if not query_item:
        return {"found": False, "error": "Cần cung cấp tên món ăn hoặc thức uống."}

    inventory = _load_json(INVENTORY_PATH)
    matched_items = [
        item
        for item in inventory
        if query_item in _normalize_text(item["item_name"])
        or query_item == item["sku"].lower()
    ]
    if not matched_items:
        return {
            "found": False,
            "message": f"Không tìm thấy món '{item_name}' trong thực đơn Vị Việt.",
        }

    available_branches = list(inventory[0]["stock_by_branch"].keys())
    resolved_branch: Optional[str] = None
    if branch and branch.strip():
        query_branch = _normalize_text(branch)
        resolved_branch = next(
            (b for b in available_branches if query_branch in _normalize_text(b)),
            None,
        )
        if not resolved_branch:
            return {
                "found": False,
                "error": (
                    f"Không tìm thấy chi nhánh '{branch}'. "
                    f"Các chi nhánh hiện có: {', '.join(available_branches)}."
                ),
            }

    results = []
    for item in matched_items:
        stock_map = item["stock_by_branch"]
        if resolved_branch:
            qty = stock_map[resolved_branch]
            availability: Any = {
                resolved_branch: {"quantity": qty, "status": _stock_status(qty)}
            }
        else:
            availability = {
                b: {"quantity": qty, "status": _stock_status(qty)}
                for b, qty in stock_map.items()
            }
        results.append(
            {
                "sku": item["sku"],
                "item_name": item["item_name"],
                "region": item["region"],
                "category": item["category"],
                "price_vnd": item["price_vnd"],
                "availability": availability,
            }
        )

    return {"found": True, "count": len(results), "items": results}


TOOL_REGISTRY = {
    "lookup_order": lookup_order,
    "check_inventory": check_inventory,
}

TOOL_SCHEMAS = [
    tool_schema(
        name="lookup_order",
        description=(
            "Tra cứu thông tin và trạng thái đơn hàng của chuỗi nhà hàng Vị Việt "
            "theo mã đơn hàng (order_id) hoặc số điện thoại (phone)."
        ),
        properties={
            "order_id": {
                "type": "string",
                "description": "Mã đơn hàng, ví dụ DH1001.",
            },
            "phone": {
                "type": "string",
                "description": "Số điện thoại khách hàng gồm 10 chữ số, ví dụ 0909123456.",
            },
        },
        required=[],
    ),
    tool_schema(
        name="check_inventory",
        description=(
            "Kiểm tra số lượng suất còn lại trong ngày và giá bán của món ăn/thức uống "
            "tại các chi nhánh Vị Việt (Phường Sài Gòn, Phường Chợ Lớn, Phường Thủ Đức)."
        ),
        properties={
            "item_name": {
                "type": "string",
                "description": "Tên món ăn hoặc thức uống cần kiểm tra, ví dụ 'Phở bò đặc biệt'.",
            },
            "branch": {
                "type": "string",
                "description": (
                    "Tên chi nhánh (tùy chọn): Phường Sài Gòn, Phường Chợ Lớn, "
                    "hoặc Phường Thủ Đức."
                ),
            },
        },
        required=["item_name"],
    ),
]


if __name__ == "__main__":
    print("1) lookup_order('DH1001'):")
    print(json.dumps(lookup_order(order_id="DH1001"), ensure_ascii=False, indent=2))
    print("\n2) check_inventory('pho bo', branch='Sai Gon'):")
    print(
        json.dumps(
            check_inventory(item_name="pho bo", branch="Sai Gon"),
            ensure_ascii=False,
            indent=2,
        )
    )
