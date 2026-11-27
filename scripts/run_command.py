import sys

from core.agent import DuoAgent
from core.commands import CommandRouter


def main() -> int:
    text = " ".join(sys.argv[1:]).strip()

    if not CommandRouter.is_command(text):
        print("Chỉ nhận lệnh bắt đầu bằng '/'. Ví dụ: /help")
        return 1

    agent = DuoAgent()
    try:
        print(agent.ask(text))
    finally:
        agent.memory.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
