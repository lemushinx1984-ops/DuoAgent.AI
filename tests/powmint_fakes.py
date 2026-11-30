from web3 import Web3

from core.pow import pow_hash
from core.powmint import PowMint

CONTRACT = "0xa74081fd9bc9623a2d9321223c35b41016a7fd65"
WALLET = "0xb85658e029a9a4c89511dda4c71c511af328a28f"
CONTRACT_CS = Web3.to_checksum_address(CONTRACT)
WALLET_CS = Web3.to_checksum_address(WALLET)
CH1 = 71157992383336438734999303203529179775169131031248340470008824278602987354108
CH2 = CH1 + 1
CH3 = CH1 + 2
CH4 = CH1 + 3


def fn(name, inputs=(), mutability="view"):
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": [{"name": "", "type": t} for t in inputs],
        "outputs": [],
    }


ABI = [
    fn("mine", ["uint256"], "nonpayable"),
    fn("workOf", ["bytes32", "address", "uint256"]),
    fn("challenge"),
    fn("effectiveBits"),
    fn("freeUsed", ["address"]),
]
ABI_MINER_VIEW = [
    fn("mine", ["uint256"], "nonpayable"),
    fn("workOf", ["bytes32", "address", "uint256"]),
    fn("minerView", ["address"]),
    fn("bits"),
]


class FakeExplorer:
    def __init__(self, abi=ABI):
        self.abi = abi
        self.calls = []

    def get_abi(self, address):
        self.calls.append(address)
        return self.abi


class FakeRead:
    """Mỗi hàm có một danh sách giá trị, đọc lần lượt, giá trị cuối được giữ lại."""

    def __init__(self, **values):
        self.values = {k: list(v) for k, v in values.items()}
        self.calls = []

    def __call__(self, contract, function, *args):
        self.calls.append((function, args))
        queue = self.values[function]
        value = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(value, Exception):
            raise value
        return value


class FakeSolver:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []

    def solve(self, challenge, wallet, bits, max_seconds=300, start=0, progress=None):
        self.calls.append(
            {"challenge": challenge, "bits": bits, "max": max_seconds, "progress": progress}
        )
        return self.results.pop(0)


class FakeFlow:
    def __init__(self):
        self.calls = []

    def run(self, contract, function, value_wei, *args):
        self.calls.append((contract, function, value_wei, args))
        return {"ket_qua": "CHƯA GỬI", "kiem_tra": "AN TOÀN"}


def found(nonce, tries=10, seconds=1.5):
    return {
        "ket_qua": "TÌM THẤY",
        "nonce": nonce,
        "hash": "x",
        "so_lan_thu": tries,
        "giay": seconds,
    }


def work_of(challenge):
    return ["0x" + pow_hash(challenge, WALLET, 0).hex()]


def make(solver=None, abi=ABI, **read_values):
    values = {
        "challenge": [CH1],
        "effectiveBits": [8],
        "freeUsed": [0],
        "workOf": work_of(CH1),
    }
    values.update(read_values)
    explorer = FakeExplorer(abi)
    read = FakeRead(**values)
    flow = FakeFlow()
    miner = PowMint(explorer, read, flow, solver=solver, wallet=WALLET)
    return miner, explorer, read, flow
