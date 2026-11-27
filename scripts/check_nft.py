import sys

from core.chain import BscReader
from core.nft import NftReader


def main() -> int:
    if len(sys.argv) < 2:
        print("Cách dùng: python scripts/check_nft.py <địa_chỉ_hợp_đồng> [địa_chỉ_ví]")
        return 1

    contract = BscReader.validate_address(sys.argv[1])
    owner = BscReader.validate_address(sys.argv[2]) if len(sys.argv) > 2 else None

    chain = BscReader()
    if not chain.is_connected():
        print("LỖI: Không kết nối được tới BSC RPC.")
        return 1

    print(f"Hợp đồng: {contract}")

    if not chain.is_contract(contract):
        print("CẢNH BÁO: Địa chỉ này không phải hợp đồng thông minh.")
        return 1

    info = NftReader().get_info(contract)
    print(f"Tên: {info['name']}")
    print(f"Ký hiệu: {info['symbol']}")
    print(f"Tổng cung: {info['total_supply']}")
    print(f"Là ERC-721: {info['is_erc721']}")

    if not info["is_erc721"]:
        print("CẢNH BÁO: Hợp đồng này không xác nhận chuẩn ERC-721.")
        print("(Có thể là ERC-1155 hoặc hợp đồng khác, cần kiểm tra kỹ hơn.)")

    if owner:
        print(f"Ví {owner} đang giữ: {NftReader().balance_of(contract, owner)} NFT")

    return 0


if __name__ == "__main__":
    sys.exit(main())
