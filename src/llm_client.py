"""Wrapper kết nối LLM API (tương thích OpenAI SDK) đọc cấu hình từ .env."""

import json
import os
from pathlib import Path
from typing import Any, Optional

from openai import OpenAI

DEFAULT_BASE_URL = "https://api-fit.hcmus.edu.vn/v1"
DEFAULT_MODEL = "Qwen-27B"


def _load_env(path: Optional[Path] = None) -> None:
    """Đọc file .env ở thư mục gốc dự án mà không cần cài thêm thư viện."""
    env_path = path or (Path(__file__).resolve().parents[1] / ".env")
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env()


def get_model_name() -> str:
    """Trả về tên model cấu hình trong .env hoặc mặc định."""
    return os.environ.get("FITAI_MODEL", DEFAULT_MODEL)


def get_client() -> OpenAI:
    """Khởi tạo OpenAI client kết nối tới FIT-AI endpoint."""
    api_key = os.environ.get("FITAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "Thiếu biến môi trường FITAI_API_KEY. Hãy tạo file .env từ .env.example."
        )
    base_url = os.environ.get("FITAI_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    return OpenAI(base_url=base_url, api_key=api_key)


def tool_schema(
    name: str,
    description: str,
    properties: dict[str, Any],
    required: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Tạo định nghĩa tool theo chuẩn OpenAI function calling."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required if required is not None else list(properties),
            },
        },
    }


def chat(
    messages: list[dict[str, Any]],
    tools: Optional[list[dict[str, Any]]] = None,
    json_schema: Optional[dict[str, Any]] = None,
    schema_name: str = "response",
    temperature: float = 0,
) -> dict[str, Any]:
    """Gửi hội thoại tới LLM và chuẩn hóa kết quả trả về."""
    kwargs: dict[str, Any] = {
        "model": get_model_name(),
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        kwargs["tools"] = tools
    if json_schema:
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "schema": json_schema},
        }

    msg = get_client().chat.completions.create(**kwargs).choices[0].message
    calls = [
        {
            "id": c.id,
            "name": c.function.name,
            "args": json.loads(c.function.arguments or "{}"),
        }
        for c in (msg.tool_calls or [])
    ]
    return {"content": msg.content, "tool_calls": calls}


def assistant_msg(reply: dict[str, Any]) -> dict[str, Any]:
    """Chuyển phản hồi của model thành message để nối vào lịch sử hội thoại."""
    message: dict[str, Any] = {"role": "assistant", "content": reply["content"]}
    if reply["tool_calls"]:
        message["tool_calls"] = [
            {
                "id": c["id"],
                "type": "function",
                "function": {
                    "name": c["name"],
                    "arguments": json.dumps(c["args"], ensure_ascii=False),
                },
            }
            for c in reply["tool_calls"]
        ]
    return message


def tool_msg(call_id: str, result: Any) -> dict[str, Any]:
    """Đóng gói kết quả thực thi tool thành message gửi lại cho model."""
    return {
        "role": "tool",
        "tool_call_id": call_id,
        "content": json.dumps(result, ensure_ascii=False),
    }
