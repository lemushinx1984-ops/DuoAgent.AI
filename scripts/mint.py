import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DuoAgent  # noqa: E402
from core.automint import AutoMint  # noqa: E402
from core.mint import MintFlow  # noqa: E402
from core.powmint import PowMint, make_reader  # noqa: E402

USAGE = (
    "Cách dùng: python scripts/mint.py <hợp_đồng> [tên_hàm] [--send]\n"
    "  Mặc định chỉ chạy thử, không gửi gì.\n"
    "  --send: gửi thật, vẫn phải gõ YES ở bước cuối."
)
REDUNDANT = ("tx_hash", "trang_thai", "nft_chuyen", "so_xac_nhan")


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


def show_progress(tried: int) -> None:
    print(f"  đã thử {tried:,} nonce...", flush=True)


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

        flow = MintFlow(
            explorer=agent.explorer,
            simulator=agent.simulator,
            runner=agent.runner,
            tx_reader=agent.txreader,
            permissions=agent.permissions,
            nft=agent.nft,
        )

        try:
            abi = agent.explorer.get_abi(contract)
            if function is None and PowMint.detect(abi):
                print("Phát hiện mint dạng PoW, đang đọc trạng thái và đào nonce...")
                miner = PowMint(
                    agent.explorer,
                    make_reader(agent.explorer),
                    flow,
                    progress=show_progress,
                )
                result = miner.run(contract, abi=abi)
            else:
                auto = AutoMint(agent.explorer, agent.simulator, flow)
                result = auto.run(contract, function)
        except (ValueError, PermissionError, RuntimeError) as exc:
            print(f"Lỗi: {exc}")
            return 1

        report = result.get("bao_cao")
        for key, value in result.items():
            if key == "bao_cao" or (report and key in REDUNDANT):
                continue
            print(f"{key}: {value}")
        if report:
            print()
            print(report)
        return 0 if result.get("ket_qua") in ("ĐÃ GỬI", "CHƯA GỬI") else 2
    finally:
        agent.memory.close()


if __name__ == "__main__":
    sys.exit(main())
