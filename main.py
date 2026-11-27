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
        "Quyền chuyển tiền: "
        + ("BẬT" if agent.permissions.is_allowed("transfer") else "TẮT")
    )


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


def main() -> None:
    agent = DuoAgent()
    show_status(agent)

    if "--status" in sys.argv:
        console.print("[yellow]Chỉ hiển thị trạng thái.[/yellow]")
        return

    chat(agent)


if __name__ == "__main__":
    main()
