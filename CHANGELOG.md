# Changelog

## v0.4 (2026-12)
- Fixed gross climb fuel displaced decomposition so the residual is not an algebraic zero identity.
- Extended sweep to 4,000 Wh/kg and 80% split; documented saturation (~1% at 800 Wh/kg, ~3% at 1,200 Wh/kg, ~4% at 2,000 Wh/kg, ~7-8% at 3,000-4,000 Wh/kg) and corrected flight times (1.64 h airborne / 1.79 h block).
- Added `PARAMETERS.md`, mass-scaled reserves, peak battery kW & convergence logging, `CHARGE_GRID_EFF` loss check, and List C SE artifacts (FHA, preliminary ARP4761-style FMEA with detection means, separated V&V, interfaces, and traceability matrix).
- Added `METHODS.md`, `tests/test_hep70_v4.py`, and `.gitattributes`.
