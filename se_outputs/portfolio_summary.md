# HEP-70 Systems Engineering Sweep Summary (Generated From Simulation)

- **Zero-Battery Baseline (`eng_scale=1.00`, `split=0%`):** `m_TO = 21480.8 kg` (margin `1519.2 kg`), block fuel = `1064.6 kg`, specific fuel = `216.1 g/(t*km)`, total energy = `9.29 MJ/(t*km)`.
- **Feasible Cases Count:** `9` of `27` cases passed both `mtow_ok` and `oei_ok` at fixed `6,650 kg` payload and `400 NM` range.
- **Downsized Engine Cases (`eng_scale=0.85, 0.75`):** All failed `oei_ok` under the zero-electric-credit OEI climb check.
- **Lowest-Fuel Feasible Hybrid Case:** `pack=600.0 Wh/kg`, `eng_scale=1.0`, `split=15.0%` -> fuel delta `-0.35%`, total energy delta `0.43%`.
- **Lowest-Energy Feasible Hybrid Case:** `pack=250.0 Wh/kg`, `eng_scale=1.0`, `split=0.0%` -> fuel delta `0.0%`, total energy delta `0.0%`.
