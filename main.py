import sys

from rich.console import Console

from config.settings import settings
from core.agent import DuoAgent

console = Console()


def show_status(agent: DuoAgent) -> None:
    console.print(f"[bold green]{settings.app_name}[/bold green]")
    console.print(f"Môi trường: {settings.app_env}")
    console.print(f"Local AI: {settings.local_ai_model} ({settings.local_ai_url})")
    console.print(f"Số công cụ đã đăng ký: {len(agent.tools.list_tools())}")
    console.print(
        "Quyền gửi giao dịch (execute): "
        + ("BẬT" if agent.permissions.is_allowed("execute") else "TẮT (chế độ thử)")
    )
    console.print(
        "Quyền chuyển tiền (transfer): "
        + ("BẬT" if agent.permissions.is_allowed("transfer") else "TẮT")
    )


def enable_live(agent: DuoAgent, ask=input) -> bool:
    console.print(
        "[bold red]CHẾ ĐỘ GỬI THẬT: agent có thể gửi giao dịch "
        "sau khi bạn gõ YES.[/bold red]"
    )
    try:
        answer = ask("Gõ LIVE (viết hoa) để bật, gõ gì khác để giữ chế độ thử: ")
    except (EOFError, KeyboardInterrupt):
        return False
    if answer.strip() == "LIVE":
        agent.permissions.grant("execute")
        return True
    return False


def chat(agent: DuoAgent) -> None:
    console.print("Gõ /help để xem công cụ, /exit để thoát.")
    while True:
        try:
            text = input("Bạn> ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\nTạm biệt.")
            break

        if not text:
            continue
        if text in ("/exit", "/quit"):
            console.print("Tạm biệt.")
            break

        try:
            console.print(agent.ask(text), markup=False)
        except ValueError as exc:
            console.print(f"Lỗi: {exc}", markup=False)
        except RuntimeError as exc:
            console.print(f"Lỗi: {exc}", markup=False)


def main(argv=None) -> None:
    args = sys.argv[1:] if argv is None else argv
    agent = DuoAgent()

    if "--live" in args:
        enable_live(agent)

    show_status(agent)

    if "--status" in args:
        console.print("[yellow]Chỉ hiển thị trạng thái.[/yellow]")
        return

    chat(agent)


if __name__ == "__main__":
    main()
