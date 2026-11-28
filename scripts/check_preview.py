import os
import sys

from core.preview import PreviewChecker


def main() -> int:
    raw = os.environ.get("PREVIEW_JSON", "").strip()
    owner = os.environ.get("PREVIEW_OWNER", "").strip()
    contract = os.environ.get("PREVIEW_CONTRACT", "").strip()
    selector = os.environ.get("PREVIEW_SELECTOR", "").strip() or None
    expect = os.environ.get("PREVIEW_EXPECT_RECEIVE", "true").strip().lower()
    expect_receive = expect != "false"

    if not raw:
        print("LỖI: Chưa có JSON preview.")
        return 1

    try:
        result = PreviewChecker().check(
            raw, owner, contract, selector, expect_receive
        )
    except ValueError as exc:
        print(f"LỖI: {exc}")
        return 1

    for key, value in result.items():
        print(f"{key}: {value}")
    return 0 if result["ket_luan"] == "AN TOÀN" else 2


if __name__ == "__main__":
    sys.exit(main())
