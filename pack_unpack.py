#!/usr/bin/env python3
"""
pack_unpack.py — 単一HTMLゲームのBase64アセット一時退避・復元＆シンボル索引生成ツール

Claude Code でのコンテキスト消費を削減するため、HTML内の巨大な Base64 データURI
(音声・画像など) を外部JSONへ一時退避して軽量な dev.html を作成し、
ビルド時に 100% 可逆（バイト一致）で単一HTMLへ再結合します。

使い方:
  1. 退避（初回のみ）:
     python3 pack_unpack.py unpack "迷宮探索RPG_-_酒場拠点_古びた地下道_3Dダンジョン.html"
     ※ ファイル名を省略するとカレントディレクトリの対象HTMLを自動検出します。

  2. シンボル索引の再生成（各Phase完了後など）:
     python3 pack_unpack.py index

  3. 整合性チェック（プレースホルダー欠損・タグ崩れ確認）:
     python3 pack_unpack.py verify

  4. 単一HTMLへ復元（テスト・完成ビルド時）:
     python3 pack_unpack.py pack -o "迷宮探索RPG_Dungeon2.html"
"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

BASE64_URI_RE = re.compile(r"data:[a-zA-Z0-9/+.-]+;base64,[A-Za-z0-9+/=]{200,}")
PLACEHOLDER_RE = re.compile(r"__B64_ASSET_\d{4}__")

DEFAULT_DEV_HTML = "dev.html"
DEFAULT_STORE_JSON = "assets_store.json"
DEFAULT_SYMBOLS_TXT = "symbols.txt"

SYMBOL_PATTERNS = [
    re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\("),
    re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z_$][\w$]*)"),
    re.compile(r"^\s*(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\(|function|\{|\[)"),
    re.compile(r"^\s*window\.([A-Za-z_$][\w$]*)\s*="),
    re.compile(r"^\s*//\s*={3,}.*"),
    re.compile(r"^\s*/\*\s*={3,}.*"),
    re.compile(r"^\s*<!--\s*={3,}.*"),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_utf8_exact(path: Path) -> str:
    """改行コード (CRLF/LF) を変換せずに UTF-8 テキストを読み込む。"""
    return path.read_bytes().decode("utf-8")


def write_utf8_exact(path: Path, text: str) -> None:
    """改行コード (CRLF/LF) を保持したまま UTF-8 で書き込む。"""
    path.write_bytes(text.encode("utf-8"))


def find_source_html(specified: str | None) -> Path:
    if specified:
        p = Path(specified)
        if p.exists():
            return p
        # macOS NFD / NFC 正規化の違いを吸収して探索
        target_nfc = unicodedata.normalize("NFC", specified)
        for cand in Path(".").glob("*.html"):
            if unicodedata.normalize("NFC", cand.name) == target_nfc:
                return cand
        sys.exit(f"[ERROR] 指定されたHTMLが見つかりません: {specified}")

    excluded = {DEFAULT_DEV_HTML.lower()}
    candidates = [
        p for p in sorted(Path(".").glob("*.html"))
        if p.name.lower() not in excluded
        and not p.stem.endswith("_built")
        and not p.stem.endswith("_dungeon2")
    ]
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        sys.exit("[ERROR] カレントディレクトリに対象のHTMLファイルが見つかりません。パスを引数で指定してください。")
    names = ", ".join(c.name for c in candidates)
    sys.exit(f"[ERROR] HTMLファイルが複数あります。対象を引数で指定してください: {names}")


def generate_symbols(dev_path: Path, symbols_path: Path) -> int:
    text = read_utf8_exact(dev_path)
    lines = text.splitlines()
    entries: list[str] = [
        f"# Symbol Index for {dev_path.name} (total {len(lines):,} lines)",
        "# Claude Code: 必要な関数・定数の行番号を確認し、Read(offset, limit)で局所読み込みしてください。",
        "",
    ]

    in_script = False
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if re.search(r"<style\b", stripped, re.IGNORECASE):
            entries.append(f"L{idx}: [TAG] {stripped[:100]}")
        elif re.search(r"</style>", stripped, re.IGNORECASE):
            entries.append(f"L{idx}: [TAG] {stripped[:100]}")
        elif re.search(r"<script\b", stripped, re.IGNORECASE):
            in_script = True
            entries.append(f"L{idx}: [TAG] {stripped[:100]}")
        elif re.search(r"</script>", stripped, re.IGNORECASE):
            in_script = False
            entries.append(f"L{idx}: [TAG] {stripped[:100]}")
        elif in_script:
            for pat in SYMBOL_PATTERNS:
                if pat.match(line):
                    preview = stripped[:120] + ("..." if len(stripped) > 120 else "")
                    entries.append(f"L{idx}: {preview}")
                    break

    symbols_path.write_text("\n".join(entries) + "\n", encoding="utf-8")
    return len(entries) - 3


def cmd_unpack(args: argparse.Namespace) -> None:
    src_path = find_source_html(args.input)
    dev_path = Path(args.dev)
    store_path = Path(args.store)
    symbols_path = Path(args.symbols)

    raw_bytes = src_path.read_bytes()
    orig_hash = sha256_bytes(raw_bytes)
    text = raw_bytes.decode("utf-8")

    assets: dict[str, str] = {}
    reverse: dict[str, str] = {}
    counter = 0

    def replacer(match: re.Match[str]) -> str:
        nonlocal counter
        uri = match.group(0)
        if uri in reverse:
            return reverse[uri]
        counter += 1
        key = f"__B64_ASSET_{counter:04d}__"
        assets[key] = uri
        reverse[uri] = key
        return key

    dev_text = BASE64_URI_RE.sub(replacer, text)

    # メモリ上で即座に往復整合性（完全一致）を検証
    restored_text = PLACEHOLDER_RE.sub(lambda m: assets[m.group(0)], dev_text)
    restored_hash = sha256_bytes(restored_text.encode("utf-8"))
    if restored_hash != orig_hash:
        sys.exit("[ERROR] 往復整合性チェックに失敗しました。処理を中止します。")

    write_utf8_exact(dev_path, dev_text)

    store_data = {
        "source_file": src_path.name,
        "source_sha256": orig_hash,
        "asset_count": len(assets),
        "assets": assets,
    }
    store_path.write_text(json.dumps(store_data, ensure_ascii=False, indent=2), encoding="utf-8")

    sym_count = generate_symbols(dev_path, symbols_path)

    orig_size = len(raw_bytes)
    dev_size = dev_path.stat().st_size
    reduction = (1 - dev_size / orig_size) * 100 if orig_size else 0.0

    print("=== unpack 完了 ===")
    print(f"元HTML      : {src_path.name} ({orig_size:,} bytes)")
    print(f"作業用HTML  : {dev_path.name} ({dev_size:,} bytes / {reduction:.1f}% 削減)")
    print(f"退避アセット: {len(assets)} 件 -> {store_path.name}")
    print(f"シンボル索引: {sym_count} 件 -> {symbols_path.name}")
    print(f"往復検証    : OK (SHA-256 完全一致: {orig_hash[:16]}...)")


def cmd_verify(args: argparse.Namespace) -> None:
    dev_path = Path(args.dev)
    store_path = Path(args.store)

    if not dev_path.exists():
        sys.exit(f"[ERROR] {dev_path} が見つかりません。先に unpack を実行してください。")
    if not store_path.exists():
        sys.exit(f"[ERROR] {store_path} が見つかりません。先に unpack を実行してください。")

    dev_text = read_utf8_exact(dev_path)
    store_data = json.loads(store_path.read_text(encoding="utf-8"))
    assets: dict[str, str] = store_data["assets"]

    found_keys = set(PLACEHOLDER_RE.findall(dev_text))
    expected_keys = set(assets.keys())

    missing = sorted(expected_keys - found_keys)
    unknown = sorted(found_keys - expected_keys)

    errors = []
    if missing:
        errors.append(f"欠損プレースホルダー ({len(missing)}件): {', '.join(missing[:10])}")
    if unknown:
        errors.append(f"未登録プレースホルダー ({len(unknown)}件): {', '.join(unknown[:10])}")

    script_open = len(re.findall(r"<script\b", dev_text, re.IGNORECASE))
    script_close = len(re.findall(r"</script>", dev_text, re.IGNORECASE))
    style_open = len(re.findall(r"<style\b", dev_text, re.IGNORECASE))
    style_close = len(re.findall(r"</style>", dev_text, re.IGNORECASE))

    if script_open != script_close:
        errors.append(f"<script>タグ不一致: 開始={script_open}, 終了={script_close}")
    if style_open != style_close:
        errors.append(f"<style>タグ不一致: 開始={style_open}, 終了={style_close}")

    if errors:
        print("=== verify 失敗 ===")
        for e in errors:
            print(f"  [NG] {e}")
        sys.exit(1)

    print("=== verify OK ===")
    print(f"プレースホルダー: {len(expected_keys)}/{len(expected_keys)} 件すべて正常")
    print(f"タグ整合性      : <script>={script_open}, <style>={style_open} (一致)")


def cmd_pack(args: argparse.Namespace) -> None:
    dev_path = Path(args.dev)
    store_path = Path(args.store)

    if not dev_path.exists() or not store_path.exists():
        sys.exit("[ERROR] dev.html または assets_store.json が見つかりません。先に unpack を実行してください。")

    dev_text = read_utf8_exact(dev_path)
    store_data = json.loads(store_path.read_text(encoding="utf-8"))
    assets: dict[str, str] = store_data["assets"]

    found_keys = set(PLACEHOLDER_RE.findall(dev_text))
    missing = sorted(set(assets.keys()) - found_keys)
    unknown = sorted(found_keys - set(assets.keys()))

    if unknown:
        sys.exit(f"[ERROR] 未登録のプレースホルダーが存在します: {', '.join(unknown[:10])}")
    if missing and not args.allow_missing:
        sys.exit(
            f"[ERROR] {len(missing)} 件のアセットプレースホルダーが dev.html から消えています: "
            f"{', '.join(missing[:10])}\n"
            "意図的な削除であれば --allow-missing を付けて再実行してください。"
        )

    packed_text = PLACEHOLDER_RE.sub(lambda m: assets[m.group(0)], dev_text)

    if args.output:
        out_path = Path(args.output)
    else:
        src_stem = Path(store_data.get("source_file", "game.html")).stem
        out_path = Path(f"{src_stem}_built.html")

    orig_name = store_data.get("source_file", "")
    if out_path.name == orig_name and not args.overwrite_source:
        sys.exit(
            f"[ERROR] 元ファイル ({orig_name}) への上書きは保護されています。"
            "別名を指定するか --overwrite-source を付けてください。"
        )

    write_utf8_exact(out_path, packed_text)

    out_bytes = out_path.read_bytes()
    out_hash = sha256_bytes(out_bytes)
    same_as_orig = out_hash == store_data.get("source_sha256")

    print("=== pack 完了 ===")
    print(f"出力ファイル: {out_path.name} ({len(out_bytes):,} bytes)")
    print(f"復元アセット: {len(found_keys)} 件")
    if same_as_orig:
        print("SHA-256     : 元HTMLと完全一致（未編集状態）")
    else:
        print(f"SHA-256     : {out_hash[:16]}...（編集反映済み）")


def cmd_index(args: argparse.Namespace) -> None:
    dev_path = Path(args.dev)
    symbols_path = Path(args.symbols)
    if not dev_path.exists():
        sys.exit(f"[ERROR] {dev_path} が見つかりません。")
    sym_count = generate_symbols(dev_path, symbols_path)
    print(f"=== index 完了: {sym_count} 件のシンボルを {symbols_path.name} に出力しました ===")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="単一HTMLゲームのBase64一時退避・復元・シンボル索引生成ツール"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_unpack = sub.add_parser("unpack", help="Base64を退避して dev.html と symbols.txt を作成")
    p_unpack.add_argument("input", nargs="?", default=None, help="元の単一HTMLファイルパス（省略時は自動検出）")
    p_unpack.add_argument("--dev", default=DEFAULT_DEV_HTML, help=f"作業用HTML出力先 (既定: {DEFAULT_DEV_HTML})")
    p_unpack.add_argument("--store", default=DEFAULT_STORE_JSON, help=f"退避JSON出力先 (既定: {DEFAULT_STORE_JSON})")
    p_unpack.add_argument("--symbols", default=DEFAULT_SYMBOLS_TXT, help=f"シンボル索引出力先 (既定: {DEFAULT_SYMBOLS_TXT})")
    p_unpack.set_defaults(func=cmd_unpack)

    p_pack = sub.add_parser("pack", help="dev.html と assets_store.json から単一HTMLを復元")
    p_pack.add_argument("-o", "--output", default=None, help="出力HTMLファイルパス")
    p_pack.add_argument("--dev", default=DEFAULT_DEV_HTML)
    p_pack.add_argument("--store", default=DEFAULT_STORE_JSON)
    p_pack.add_argument("--allow-missing", action="store_true", help="プレースホルダー欠損があっても強制出力")
    p_pack.add_argument("--overwrite-source", action="store_true", help="元HTMLへの上書きを許可")
    p_pack.set_defaults(func=cmd_pack)

    p_index = sub.add_parser("index", help="dev.html から symbols.txt を再生成")
    p_index.add_argument("--dev", default=DEFAULT_DEV_HTML)
    p_index.add_argument("--symbols", default=DEFAULT_SYMBOLS_TXT)
    p_index.set_defaults(func=cmd_index)

    p_verify = sub.add_parser("verify", help="dev.html のプレースホルダーとタグ整合性を検証")
    p_verify.add_argument("--dev", default=DEFAULT_DEV_HTML)
    p_verify.add_argument("--store", default=DEFAULT_STORE_JSON)
    p_verify.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()