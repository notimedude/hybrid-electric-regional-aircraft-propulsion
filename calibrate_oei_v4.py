from pathlib import Path

path = Path("hep70_study_v4.py")
text = path.read_text(encoding="utf-8")

old_oei_consts = """# Separate OEI aero & gradient/ceiling parameters (verify against AFM/CS-25/ATR data)
L_OVER_D_OEI = 11.5
OEI_CLIMB_KTAS = 140.0
OEI_MIN_GRADIENT_PCT = 2.4
OEI_REF_CEILING_FT = 9800.0
OEI_REF_MASS_FRAC = 0.95"""

new_oei_consts = """# Calibrated against ATR 72-600 published OEI net ceiling (~9,800 ft at 95% MTOW) & 2,750 SHP OEI rating;
# L_OVER_D_OEI and OEI_MIN_GRADIENT_PCT remain provisional model parameters pending AFM OEI polars.
L_OVER_D_OEI = 12.5
OEI_CLIMB_KTAS = 122.0
OEI_MIN_GRADIENT_PCT = 1.2
OEI_REF_CEILING_FT = 9800.0
OEI_REF_MASS_FRAC = 0.95"""

assert old_oei_consts in text, "OEI constants block not found."
text = text.replace(old_oei_consts, new_oei_consts, 1)

path.write_text(text, encoding="utf-8")
print("Updated OEI calibration constants in hep70_study_v4.py")
