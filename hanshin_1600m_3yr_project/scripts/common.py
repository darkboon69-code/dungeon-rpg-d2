"""共通ユーティリティ（正規化・変換）。推測補完はしない: 文字列=不明 / 数値=空欄。"""
import csv, json, re, unicodedata
from datetime import date
from pathlib import Path

UNKNOWN = "不明"
JYO = {"札幌": "01", "函館": "02", "福島": "03", "新潟": "04", "東京": "05",
       "中山": "06", "中京": "07", "京都": "08", "阪神": "09", "小倉": "10"}

RACE_COLS = ["race_id", "race_date", "venue", "kaisai_info", "race_no", "race_name", "grade_class",
             "age_sex_cond", "course_type", "rail_position", "kaisai_week", "weather", "going",
             "cushion_value", "moisture_goal", "field_size", "first_3f", "last_3f_race",
             "pace_type", "era_flag", "source_url"]
RACE_STR = ["race_id", "race_date", "venue", "kaisai_info", "race_name", "grade_class", "age_sex_cond",
            "course_type", "rail_position", "weather", "going", "pace_type", "era_flag", "source_url"]
RESULT_COLS = ["race_id", "finish_pos", "finish_pos_num", "bracket_no", "horse_no", "horse_name",
               "sex_age", "weight_carried", "jockey_name", "trainer_name", "stable_area",
               "finish_time_sec", "finish_time_str", "margin", "passing_order", "running_style",
               "last_3f", "last_3f_rank", "win_odds", "popularity", "pop_tier", "horse_weight",
               "weight_diff", "sire", "sire_line", "dam_sire", "dam_sire_line", "family_no",
               "breeder", "breeder_group", "owner", "prev_distance", "dist_change_type", "prev_venue"]
RESULT_STR = ["race_id", "finish_pos", "horse_name", "sex_age", "jockey_name", "trainer_name",
              "stable_area", "finish_time_str", "margin", "passing_order", "running_style",
              "pop_tier", "sire", "sire_line", "dam_sire", "dam_sire_line", "family_no", "breeder",
              "breeder_group", "owner", "dist_change_type", "prev_venue"]


def root_dir(arg=None):
    return Path(arg) if arg else Path(__file__).resolve().parent.parent


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def nfkc(s):
    return unicodedata.normalize("NFKC", "" if s is None else str(s)).strip()


def name(s):
    """名称類: NFKC + 空白(全角含む)除去。空/NaN系 -> 不明"""
    v = re.sub(r"\s+", "", nfkc(s))
    return UNKNOWN if v.lower() in ("", "nan", "none", "null", "-", "不明") else v


def text(s):
    v = nfkc(s)
    return UNKNOWN if v.lower() in ("", "nan", "none", "null") else v


def to_int(s):
    v = nfkc(s).replace(",", "").replace("+", "")
    try:
        return str(int(float(v)))
    except ValueError:
        return ""


def to_float(s):
    v = nfkc(s).replace(",", "")
    try:
        return str(float(v))
    except ValueError:
        return ""


def parse_date(s):
    v = nfkc(s)
    m = re.match(r"^(\d{4})\D?(\d{1,2})\D?(\d{1,2})", v)
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def parse_surface(s):
    v = nfkc(s)
    if v.startswith("芝") or v.upper() in ("T", "TURF"):
        return "芝"
    if v.startswith("ダ") or v.upper() in ("D", "DIRT"):
        return "ダ"
    if v.startswith("障"):
        return "障"
    return UNKNOWN


def parse_time(s):
    """'1:33.4' / '1.33.4' / '93.4' -> (秒文字列, 表示文字列)。解釈不能は ('', 不明)"""
    v = nfkc(s)
    m = re.match(r"^(\d+)[:.](\d{1,2})\.(\d)$", v)
    if m:
        sec = int(m[1]) * 60 + int(m[2]) + int(m[3]) / 10
        return str(round(sec, 1)), f"{m[1]}:{int(m[2]):02d}.{m[3]}"
    m = re.match(r"^(\d+)\.(\d)$", v)
    if m and float(v) >= 60:
        sec = float(v)
        return str(sec), f"{int(sec // 60)}:{sec - 60 * (sec // 60):04.1f}"
    return "", UNKNOWN


def finish_pos(s):
    v = nfkc(s)
    if re.fullmatch(r"\d+", v):
        return str(int(v)), str(int(v))
    for key, out in (("中止", "中止"), ("除外", "除外"), ("取消", "取消")):
        if key in v:
            return out, ""
    return UNKNOWN, ""


def pop_tier(pop, tiers):
    if not pop:
        return UNKNOWN
    p = int(pop)
    for t in tiers:
        if p >= t["min"] and (t["max"] is None or p <= t["max"]):
            return t["label"]
    return UNKNOWN


def load_bloodline(path):
    m = {}
    p = Path(path)
    if p.exists():
        with p.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                n, l = name(r.get("sire_name")), name(r.get("sire_line"))
                if n != UNKNOWN and l != UNKNOWN:
                    m[n] = l
    return m


def breeder_norm(raw, aliases):
    n = name(raw)
    return aliases.get(n, n)


def breeder_group(b, country, groups):
    """外国産=生産国列が日本以外、または名称に(米)等の国名括弧。それ以外の未掲載は その他国内。"""
    if b == UNKNOWN:
        return UNKNOWN
    for g, members in groups.items():
        if b in members:
            return g
    c = name(country)
    if (c not in (UNKNOWN, "日本", "日", "JPN")) or re.search(r"[(（][^)）]{1,3}[)）]$", nfkc(b)):
        return "外国産"
    return "その他国内"


def write_tsv(path, cols, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def read_tsv(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))
