import sys

from core.chain import BscReader

# Hợp đồng WBNB trên BSC, dùng làm địa chỉ mẫu để thử đọc dữ liệu
DEFAULT_ADDRESS = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"


def main() -> int:
    address = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ADDRESS
    reader = BscReader()

    if not reader.is_connected():
        print("LỖI: Không kết nối được tới BSC RPC.")
        return 1

    print(f"Chain ID: {reader.get_chain_id()}")
    print(f"Block hiện tại: {reader.get_block_number()}")
    print(f"Địa chỉ: {BscReader.validate_address(address)}")
    print(f"Số dư BNB: {reader.get_bnb_balance(address)}")
    print(f"Là hợp đồng thông minh: {reader.is_contract(address)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
