"""ワンコマンド再実行: python3 asahi_hai_2026_analysis/src/run_all.py
data/real_odds.csv を最新値に差し替えた後に実行すると、全成果物が再生成される。"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
for s in ("build_scores.py", "calc_odds_and_distortion.py", "plot_charts.py", "build_report.py", "export_excel.py"):
    print(f"==> {s}", flush=True)
    subprocess.run([sys.executable, str(HERE / s)], check=True, cwd=HERE)
print("完了: output/final_report.md, summary_table.tsv, dashboard.html, figures/")
