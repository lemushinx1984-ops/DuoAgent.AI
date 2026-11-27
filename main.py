from rich.console import Console

from config.settings import settings
from core.agent import DuoAgent

console = Console()


def main() -> None:
    agent = DuoAgent()

    console.print(f"[bold green]{settings.app_name}[/bold green]")
    console.print(f"Môi trường: {settings.app_env}")
    console.print(f"Local AI: {settings.local_ai_model} ({settings.local_ai_url})")

    tools = agent.tools.list_tools()
    console.print(f"Số công cụ đã đăng ký: {len(tools)}")
    console.print(
        "Quyền chuyển tiền: "
        + ("BẬT" if agent.permissions.is_allowed("transfer") else "TẮT")
    )
    console.print("[yellow]Nền tảng đã khởi tạo. Chưa chạy chức năng blockchain.[/yellow]")


if __name__ == "__main__":
    main()
