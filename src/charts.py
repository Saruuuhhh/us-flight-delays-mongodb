"""Render the README chart from results/query_results.json."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
res = json.loads((ROOT / "results" / "query_results.json").read_text())
trend = pd.DataFrame(res["q7_yearly_trend"]).query("year > 2003 and year < 2016")  # 2003 & 2016 are partial years

fig, ax1 = plt.subplots(figsize=(10, 4.2))
ax1.plot(trend.year, trend.on_time_rate * 100, marker="o", color="#2a6fdb", label="On-time rate (%)")
ax1.set_ylabel("On-time rate (%)", color="#2a6fdb")
ax2 = ax1.twinx()
ax2.bar(trend.year, trend.cancel_rate * 100, alpha=.25, color="#d9534f", label="Cancellation rate (%)")
ax2.set_ylabel("Cancellation rate (%)", color="#d9534f")
ax1.set_title("29 major US airports: on-time vs cancellation rate, 2004–2015")
ax1.set_zorder(ax2.get_zorder() + 1); ax1.patch.set_visible(False)
plt.tight_layout()
(ROOT / "figures").mkdir(exist_ok=True)
plt.savefig(ROOT / "figures" / "yearly_trend.png", dpi=130)
print("saved figures/yearly_trend.png")
