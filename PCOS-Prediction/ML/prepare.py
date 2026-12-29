"""Loads and cleans the PCOS data. The notebook and the tests both use this file,
so there is only one version of the cleaning rules."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"  # sources and licences are in data/README.md
CSV = DATA / "PCOS_data.csv"
PAKISTAN_CSV = DATA / "pakistan_students.csv"
TARGET = "PCOS (Y/N)"

# API field name -> column in the CSV. The order here is the order the models expect.
ANSWERS = {
    "age": "Age (yrs)",
    "cycle_irregular": "Cycle(R/I)",
    "weight_gain": "Weight gain(Y/N)",
    "hair_growth": "hair growth(Y/N)",
    "skin_darkening": "Skin darkening (Y/N)",
    "pimples": "Pimples(Y/N)",
}
# Asked by the first version of the app. The notebook shows they don't improve the score.
DROPPED = {
    "bmi": "BMI",
    "period_length": "Cycle length(days)",  # days of bleeding (mostly 2-7), not days between periods
    "hair_loss": "Hair loss(Y/N)",
    "fast_food": "Fast food (Y/N)",
    "reg_exercise": "Reg.Exercise(Y/N)",
}
SCAN = {
    "follicles_left": "Follicle No. (L)",
    "follicles_right": "Follicle No. (R)",
}
PAKISTAN = ["cycle_irregular", "hair_growth", "family_pcos", "bmi"]
YES_NO = [name for name in ANSWERS if name != "age"]

# Answers that can raise the score but never lower it. With a few hundred rows, a model can
# otherwise learn by chance that a symptom makes PCOS less likely.
ONLY_RAISES = {
    "cycle_irregular", "weight_gain", "hair_growth", "skin_darkening", "pimples",
    "follicles_left", "follicles_right", "family_pcos", "bmi",
}


def load_india() -> tuple[pd.DataFrame, pd.Series]:
    raw = pd.read_csv(CSV)
    raw.columns = raw.columns.str.strip()
    names = {**ANSWERS, **DROPPED, **SCAN}
    X = raw[list(names.values())].rename(columns={v: k for k, v in names.items()})

    # 2 is regular, 4 is irregular. One row has 5, which the dataset doesn't explain;
    # it is counted as irregular.
    X["cycle_irregular"] = (X["cycle_irregular"] != 2).astype(int)

    # BMI is recalculated, because four rows don't match their own height and weight.
    X["bmi"] = (raw["Weight (Kg)"] / (raw["Height(Cm)"] / 100) ** 2).round(1)

    # A period of 0 days isn't possible. It becomes a gap that the model fills in.
    X["period_length"] = X["period_length"].replace(0, np.nan)

    check(X)
    return X.astype(float), raw[TARGET].astype(int)


def load_pakistan() -> tuple[pd.DataFrame, pd.Series]:
    raw = pd.read_csv(PAKISTAN_CSV)
    raw = raw[raw["pcos"] != "Maybe"].reset_index(drop=True)  # 68 students weren't sure

    bmi = (raw["weight_kg"] / (raw["height_cm"] / 100) ** 2).round(1)
    X = pd.DataFrame({
        "cycle_irregular": raw["periods"] == "Irregular",  # "I am not sure" counts as no
        "hair_growth": raw["hair_score"] > 15,  # the study's "moderate or severe" group
        "family_pcos": raw["family_pcos"] == "Yes",  # "Maybe" counts as no
        "bmi": bmi.where(bmi >= 12),  # lower than that is a typing mistake
    })[PAKISTAN]
    check(X)
    return X.astype(float), (raw["pcos"] == "Yes").astype(int)


def check(X: pd.DataFrame) -> None:
    """Stop if cleaning has damaged a column, instead of training on it quietly."""
    empty = X.columns[X.isna().mean() > 0.01].tolist()
    if empty:
        raise ValueError(f"Too many missing values in: {empty}")
    flat = X.columns[X.nunique() < 2].tolist()
    if flat:
        raise ValueError(f"Only one value left in: {flat}")
    not_binary = [c for c in X.columns.intersection([*YES_NO, "family_pcos"]) if not set(X[c].dropna()) <= {0, 1}]
    if not_binary:
        raise ValueError(f"Expected only 0 and 1 in: {not_binary}")
