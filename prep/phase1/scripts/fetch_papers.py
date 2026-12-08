"""Download arXiv PDFs for the Phase 1 literature pass and extract text.

Every paper gets: papers/<ref>.pdf, text/<ref>.txt with page markers.
Run:  .venv\\Scripts\\python.exe prep\\phase1\\scripts\\fetch_papers.py
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[3]
PAPERS = ROOT / "prep" / "phase1" / "papers"
TEXT = ROOT / "prep" / "phase1" / "text"
META = ROOT / "prep" / "phase1" / "paper_meta.json"

# ref id -> arXiv id (verified against the arXiv abs page title)
ARXIV = {
    "ref04_understanding_bugs": "2604.08906",
    "ref05_silent_failures": "2606.14589",
    "ref06_harnessfix": "2606.06324",
    "ref10_camel": "2503.18813",
    "ref11_fides": "2505.23643",
    "ref12_progent": "2504.11703",
    "ref13_pact": "2605.11039",
    "ref14_ppmf": "2607.29167",
    "ref15_agentspec": "2503.18666",
    "ref16_agentdojo": "2406.13352",
    "ref17_injecagent": "2403.02691",
    "ref18_asb": "2410.02644",
    "ref19_harnessrisk": "2608.17597",
    "ref20_harnesssafe": "2608.06984",
    "ref21_harnesssecuritybench": "2610.07639",
    "ref22_harnessmatters": "2611.11971",
    "ref23_statetransfer": "2611.23346",
    "ref24_portableharness": "2610.40917",
    "ref25_compositional": "2609.33123",
    "ref26_privilegeescalation": "2608.27299",
    "ref27_configexposures": "2609.07360",
    "ref28_skcc": "2605.03353",
    "ref29_multiagentsok": "2609.00595",
}

UA = {"User-Agent": "Mozilla/5.0 (research literature pass; thesis prep)"}


def fetch(arxiv_id: str) -> bytes:
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def extract(pdf_path: Path) -> tuple[str, int]:
    doc = fitz.open(pdf_path)
    parts = []
    for i, page in enumerate(doc, start=1):
        parts.append(f"\n\n===== PAGE {i} =====\n")
        parts.append(page.get_text("text"))
    n = doc.page_count
    doc.close()
    return "".join(parts), n


def main() -> int:
    PAPERS.mkdir(parents=True, exist_ok=True)
    TEXT.mkdir(parents=True, exist_ok=True)
    meta = {}
    if META.exists():
        meta = json.loads(META.read_text(encoding="utf-8"))

    for name, aid in ARXIV.items():
        pdf = PAPERS / f"{name}.pdf"
        txt = TEXT / f"{name}.txt"
        if pdf.exists() and pdf.stat().st_size > 10_000 and txt.exists():
            print(f"skip {name} (cached)")
            continue
        try:
            data = fetch(aid)
            if not data.startswith(b"%PDF"):
                print(f"FAIL {name}: not a PDF ({len(data)} bytes)", file=sys.stderr)
                continue
            pdf.write_bytes(data)
            body, pages = extract(pdf)
            txt.write_text(body, encoding="utf-8")
            meta[name] = {"arxiv": aid, "pages": pages, "bytes": len(data)}
            print(f"ok   {name}  arXiv:{aid}  {pages}p  {len(data)//1024}KB")
        except Exception as exc:  # noqa: BLE001 - report and continue
            print(f"FAIL {name}: {exc}", file=sys.stderr)
        time.sleep(2.0)

    META.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\n{len(meta)} papers in {PAPERS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
