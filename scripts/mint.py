import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DuoAgent  # noqa: E402
from core.automint import AutoMint  # noqa: E402

USAGE = (
    "Cách dùng: python scripts/mint.py <hợp_đồng> [tên_hàm] [--send]\n"
    "  Mặc định chỉ chạy thử, không gửi gì.\n"
    "  --send: gửi thật, vẫn phải gõ YES ở bước cuối."
)


def parse_args(argv):
    send = False
    rest = []
    for arg in argv:
        if arg == "--send":
            send = True
        elif arg.startswith("--"):
            raise ValueError(f"Tùy chọn không hợp lệ: {arg}")
        else:
            rest.append(arg)
    if not rest or len(rest) > 2:
        raise ValueError("Cần 1 hợp đồng và tối đa 1 tên hàm.")
    return rest[0], (rest[1] if len(rest) > 1 else None), send


def main() -> int:
    try:
        contract, function, send = parse_args(sys.argv[1:])
    except ValueError as exc:
        print(f"Lỗi: {exc}")
        print(USAGE)
        return 1

    agent = DuoAgent()
    try:
        if send:
            agent.permissions.grant("execute")
            print("CHẾ ĐỘ GỬI THẬT: chỉ gửi nếu bạn gõ YES ở bước cuối.")
        else:
            print("CHẾ ĐỘ THỬ: không gửi gì.")

        auto = AutoMint(agent.explorer, agent.simulator, agent.mint_flow)
        try:
            result = auto.run(contract, function)
        except (ValueError, PermissionError, RuntimeError) as exc:
            print(f"Lỗi: {exc}")
            return 1

        for key, value in result.items():
            print(f"{key}: {value}")
        return 0 if result.get("ket_qua") in ("ĐÃ GỬI", "CHƯA GỬI") else 2
    finally:
        agent.memory.close()


if __name__ == "__main__":
    sys.exit(main())
