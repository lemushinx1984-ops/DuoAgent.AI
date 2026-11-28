from types import SimpleNamespace

from core.mint import MintFlow
from core.permissions import Permissions

CONTRACT = "0x69b0b5756671680766d232eb4b0f39a34be5d852"
WALLET = "0xb85658e029A9a4c89511Dda4C71c511Af328A28F"
SELECTOR = "0x8ab53447"
TX_HASH = "0x" + "ab" * 32

ABI = [
    {
        "type": "function",
        "name": "mintFree",
        "stateMutability": "nonpayable",
        "inputs": [],
        "outputs": [],
    }
]

FINAL_OK = {
    "trang_thai": "THÀNH CÔNG",
    "nft_chuyen": "token 4584 -> ví của bạn",
    "so_xac_nhan": 1,
}
PENDING = {"trang_thai": "Đang chờ xác nhận (chưa vào block)."}


def good_plan():
    return {
        "ok": True,
        "ham": "mintFree()",
        "tu_vi": WALLET,
        "gia_tri_wei": 0,
        "gas_du_kien": 133794,
        "phi_gas_bnb": "0.0000066897",
    }


def good_preview(request_id="req1"):
    return {
        "success": True,
        "data": {
            "requestId": request_id,
            "parsedTx": {
                "transactionType": "ContractInteraction",
                "action": SELECTOR,
                "contractAddress": CONTRACT,
            },
            "simulationResult": {
                "balanceChanges": [
                    {
                        "contractAddress": CONTRACT,
                        "change": 1,
                        "owner": WALLET.lower(),
                        "tokenType": "Erc721",
                        "tokenId": "0x11e8",
                    }
                ],
                "simulationErrorDetail": None,
                "authorityChanges": [],
                "allowanceChanges": [],
            },
            "risks": {"addresses": {}, "riskDetails": [], "riskBehaviors": []},
        },
    }


def good_sent():
    return {
        "success": True,
        "data": {"orderId": "1", "status": "BROADCASTED", "txHash": TX_HASH},
    }


class FakeExplorer:
    def __init__(self):
        self.calls = []

    def get_abi(self, address):
        self.calls.append(address)
        return ABI


class FakeSimulator:
    def __init__(self, plan=None):
        self.plan = plan if plan is not None else good_plan()
        self.calls = []

    def simulate(self, contract, abi, function, args, sender, value_wei):
        self.calls.append((contract, abi, function, args, sender, value_wei))
        return dict(self.plan)


class FakeRunner:
    def __init__(self, preview=None, sent=None):
        self.preview = preview if preview is not None else good_preview()
        self.sent = sent if sent is not None else good_sent()
        self.preview_calls = []
        self.execute_calls = []

    def run_preview(self, cmd):
        self.preview_calls.append(cmd)
        return self.preview

    def run_execute(self, request_id):
        self.execute_calls.append(request_id)
        return self.sent


class FakeTx:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.calls = 0

    def status(self, tx_hash):
        self.calls += 1
        if len(self.statuses) == 1:
            item = self.statuses[0]
        else:
            item = self.statuses.pop(0)
        if isinstance(item, Exception):
            raise item
        return dict(item)


class Recorder:
    def __init__(self, answer):
        self.answer = answer
        self.summaries = []

    def __call__(self, summary):
        self.summaries.append(summary)
        return self.answer


class FakeSleep:
    def __init__(self):
        self.calls = []

    def __call__(self, seconds):
        self.calls.append(seconds)


def make_flow(
    execute=True,
    answer=True,
    plan=None,
    preview=None,
    sent=None,
    statuses=None,
    attempts=3,
    wallet=WALLET,
):
    permissions = Permissions()
    if execute:
        permissions.grant("execute")
    parts = SimpleNamespace(
        explorer=FakeExplorer(),
        simulator=FakeSimulator(plan),
        runner=FakeRunner(preview, sent),
        tx=FakeTx(statuses or [FINAL_OK]),
        confirm=Recorder(answer),
        sleep=FakeSleep(),
    )
    flow = MintFlow(
        explorer=parts.explorer,
        simulator=parts.simulator,
        runner=parts.runner,
        tx_reader=parts.tx,
        permissions=permissions,
        confirm=parts.confirm,
        sleep=parts.sleep,
        wallet=wallet,
        attempts=attempts,
        wait=5,
    )
    return flow, parts
