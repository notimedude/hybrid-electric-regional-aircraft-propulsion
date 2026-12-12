from pathlib import Path
import pandas as pd

summary_path = Path("se_outputs/portfolio_summary.md")
reqs_path = Path("se_outputs/derived_requirements.csv")

summary = summary_path.read_text(encoding="utf-8").strip()
reqs_df = pd.read_csv(reqs_path)

lines = [summary, "", "## Derived Requirements Traceability", ""]
for _, r in reqs_df.iterrows():
    lines.append(f"- **{r['req_id']} ({r['level']}):** {r['statement']} *Target:* `{r['metric']}` | *Verification:* {r['verification']}.")

Path("README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Wrote README.md")
