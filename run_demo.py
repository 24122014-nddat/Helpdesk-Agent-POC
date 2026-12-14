"""Chạy 3 câu hỏi mẫu trên Helpdesk Agent Vị Việt và lưu kết quả vào runs/buoi1.txt."""

from pathlib import Path

from src.agent import format_agent_result, run_helpdesk_agent
from src.llm_client import get_model_name

SAMPLE_QUERIES = [
    (
        "Trường hợp 1: Tra cứu trạng thái đơn hàng (chuẩn hóa mã đơn & SĐT)",
        "Đơn dh1001 của mình giao tới đâu rồi? SĐT 0909 123 456",
    ),
    (
        "Trường hợp 2: Kết hợp tra đơn bị trễ và kiểm tra tồn kho món ăn tại chi nhánh",
        "Đơn DH1004 của mình sao chưa thấy giao? Tiện kiểm tra giúp chi nhánh "
        "Phường Sài Gòn còn Bánh mì heo quay và Bún bò Huế không để mình đặt thêm nhé.",
    ),
    (
        "Trường hợp 3: Khiếu nại chất lượng / thiếu món cần hoàn tiền (chuyển CSKH)",
        "Đơn DH1002 lúc trưa giao bị thiếu 1 phần Gỏi cuốn tôm thịt và nước dùng "
        "Bún bò Huế bị nguội, cho mình đổi món hoặc hoàn tiền nhé.",
    ),
]


def main() -> None:
    max_steps = 6
    max_repeats = 2

    sections = [
        "HELPDESK AGENT (POC) - CHUỖI NHÀ HÀNG VỊ VIỆT",
        f"Model: {get_model_name()} | Cấu hình: max_steps={max_steps}, max_repeats={max_repeats}",
        "=" * 72,
    ]

    for title, query in SAMPLE_QUERIES:
        result = run_helpdesk_agent(query, max_steps=max_steps, max_repeats=max_repeats)
        sections.append(f"\n[{title}]")
        sections.append("-" * 72)
        sections.append(format_agent_result(result))
        sections.append("=" * 72)

    report = "\n".join(sections) + "\n"

    output_path = Path(__file__).resolve().parent / "runs" / "buoi1.txt"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")

    print(report)
    print(f"Đã lưu kết quả vào: {output_path}")


if __name__ == "__main__":
    main()
