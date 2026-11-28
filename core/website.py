import ipaddress
import re
from urllib.parse import urljoin, urlparse

import httpx

from core.chain import BscReader

ADDRESS_PATTERN = re.compile(r"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")
SCRIPT_PATTERN = re.compile(r"<script[^>]+src=[\"']([^\"']+)[\"']", re.IGNORECASE)
IGNORED = {"0x" + "0" * 40, "0x000000000000000000000000000000000000dead"}
MAX_BYTES = 1_500_000
MAX_SCRIPTS = 5
MAX_CANDIDATES = 15


def http_fetch(url: str) -> str:
    try:
        with httpx.stream(
            "GET",
            url,
            timeout=15,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (DuoAgent)"},
        ) as response:
            response.raise_for_status()
            if response.url.scheme != "https":
                raise RuntimeError("Trang chuyển hướng sang kết nối không an toàn.")
            chunks = []
            total = 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > MAX_BYTES:
                    break
                chunks.append(chunk)
    except httpx.HTTPError:
        raise RuntimeError("Không tải được trang.") from None
    return b"".join(chunks).decode("utf-8", errors="ignore")


class SiteScanner:
    """Tìm địa chỉ hợp đồng trong website. Chỉ đọc, không mint, không ký gì."""

    def __init__(self, reader, nft, fetch=http_fetch):
        self._reader = reader
        self._nft = nft
        self._fetch = fetch

    @staticmethod
    def validate_url(url) -> str:
        if not isinstance(url, str):
            raise ValueError("Địa chỉ website không hợp lệ.")
        text = url.strip()
        parsed = urlparse(text)
        host = parsed.hostname or ""
        if parsed.scheme != "https" or not host:
            raise ValueError("Chỉ nhận địa chỉ website dạng https://...")
        if host == "localhost" or host.endswith(".local"):
            raise ValueError("Không nhận địa chỉ nội bộ.")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return text
        raise ValueError("Không nhận địa chỉ IP, hãy dùng tên miền.")

    @staticmethod
    def extract_addresses(text: str) -> dict:
        counts = {}
        for match in ADDRESS_PATTERN.findall(text):
            addr = match.lower()
            if addr in IGNORED:
                continue
            counts[addr] = counts.get(addr, 0) + 1
        return counts

    @staticmethod
    def script_urls(html: str, base_url: str) -> list[str]:
        host = urlparse(base_url).netloc
        urls = []
        for src in SCRIPT_PATTERN.findall(html):
            full = urljoin(base_url, src)
            parsed = urlparse(full)
            if parsed.scheme == "https" and parsed.netloc == host and full not in urls:
                urls.append(full)
            if len(urls) >= MAX_SCRIPTS:
                break
        return urls

    def scan(self, url: str) -> dict:
        page = self.validate_url(url)
        html = self._fetch(page)

        counts = self.extract_addresses(html)
        for script in self.script_urls(html, page):
            try:
                text = self._fetch(script)
            except RuntimeError:
                continue
            for addr, n in self.extract_addresses(text).items():
                counts[addr] = counts.get(addr, 0) + n

        if not counts:
            return {
                "ket_qua": "KHÔNG THẤY",
                "ly_do": (
                    "Không thấy địa chỉ nào trong trang. Trang có thể tải dữ liệu "
                    "bằng JavaScript, hãy dán thẳng địa chỉ hợp đồng."
                ),
            }

        ordered = sorted(counts.items(), key=lambda kv: -kv[1])[:MAX_CANDIDATES]
        found = []
        skipped = 0
        for addr, times in ordered:
            checksum = BscReader.validate_address(addr)
            try:
                if not self._reader.is_contract(checksum):
                    skipped += 1
                    continue
                info = self._nft.get_info(checksum)
            except Exception:
                raise RuntimeError("Không đọc được dữ liệu BSC.") from None
            found.append(
                {
                    "dia_chi": checksum,
                    "is_nft": bool(info.get("is_erc721")),
                    "ten": info.get("name") or "?",
                    "ky_hieu": info.get("symbol") or "?",
                    "lan": times,
                }
            )

        found.sort(key=lambda c: (not c["is_nft"], -c["lan"]))
        lines = [
            f"{c['dia_chi']} | "
            f"{'NFT ERC-721' if c['is_nft'] else 'hợp đồng khác'} | "
            f"{c['ten']} ({c['ky_hieu']}) | xuất hiện {c['lan']} lần"
            for c in found
        ]

        result = {
            "ket_qua": "TÌM THẤY" if lines else "KHÔNG THẤY HỢP ĐỒNG",
            "so_dia_chi_trong_trang": len(counts),
            "bo_qua_khong_phai_hop_dong": skipped,
            "ung_vien": lines,
            "goi_y": "Chạy thử: python scripts/mint.py <địa_chỉ_hợp_đồng>",
            "luu_y": (
                "Nội dung website không đáng tin, hãy đối chiếu địa chỉ với "
                "trang chính thức của dự án."
            ),
        }
        return result
