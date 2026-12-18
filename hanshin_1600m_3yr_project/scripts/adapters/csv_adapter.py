"""ローカルCSVアダプタ: 1行=1出走馬(レース属性を含むワイド形式)を想定。見出しは csv_column_map.json で内部名へ写像。"""
import csv, io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import nfkc, load_json


def read_dir(input_dir, colmap_path, include_dummy=False):
    cmap = load_json(colmap_path)
    alias = {}
    for internal, cands in cmap.items():
        if internal.startswith("_"):
            continue
        for c in cands:
            alias[nfkc(c).replace(" ", "")] = internal
    rows, info = [], {"files": [], "mapped": {}, "unmapped": []}
    for f in sorted(Path(input_dir).glob("*.csv")):
        if f.name.startswith("DUMMY_") and not include_dummy:
            info.setdefault("skipped_dummy", []).append(f.name); continue
        raw = f.read_bytes()
        for enc in ("utf-8-sig", "cp932"):
            try:
                txt = raw.decode(enc); break
            except UnicodeDecodeError:
                continue
        else:
            info["files"].append({"file": f.name, "error": "decode_failed"}); continue
        rd = csv.reader(io.StringIO(txt))
        header = next(rd, [])
        idx = {}
        for i, h in enumerate(header):
            k = alias.get(nfkc(h).replace(" ", ""))
            if k and k not in idx:
                idx[k] = i
                info["mapped"][nfkc(h)] = k
            elif not k and nfkc(h) not in info["unmapped"]:
                info["unmapped"].append(nfkc(h))
        n = 0
        for r in rd:
            if not any(x.strip() for x in r):
                continue
            row = {k: (r[i].strip() if i < len(r) else "") for k, i in idx.items()}
            row["_source"] = f.name
            rows.append(row); n += 1
        info["files"].append({"file": f.name, "encoding": enc, "rows": n, "dummy": f.name.startswith("DUMMY_")})
    return rows, info
