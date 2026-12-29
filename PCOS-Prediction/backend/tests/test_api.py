import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import sklearn
from fastapi.testclient import TestClient
from sklearn.base import clone
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

BACKEND = Path(__file__).parents[1]
sys.path[:0] = [str(BACKEND), str(BACKEND.parent / "ML")]

import main  # noqa: E402
import prepare  # noqa: E402

client = TestClient(main.app)

NO_SIGNS = {"age": 30, "cycle_irregular": 0, "weight_gain": 0, "hair_growth": 0, "skin_darkening": 0, "pimples": 0}
ALL_SIGNS = {**NO_SIGNS, **{s: 1 for s in prepare.YES_NO}}
FEW_FOLLICLES = {"follicles_left": 4, "follicles_right": 4}
MANY_FOLLICLES = {"follicles_left": 16, "follicles_right": 16}


NO_SIGNS_PK = {"cycle_irregular": 0, "hair_growth": 0, "family_pcos": 0, "bmi": 21}
ALL_SIGNS_PK = {"cycle_irregular": 1, "hair_growth": 1, "family_pcos": 1, "bmi": 30}


def ask(body, path="/predict"):
    response = client.post(path, json=body)
    assert response.status_code == 200, response.text
    return response.json()


# ---- predictions

@pytest.mark.parametrize("scan", [{}, FEW_FOLLICLES])
def test_different_answers_get_different_results(scan):
    """The first version of the API returned 1 and 0.78 for everyone."""
    low, high = ask({**NO_SIGNS, **scan}), ask({**ALL_SIGNS, **scan})
    assert low["prediction"] == 0 and high["prediction"] == 1
    assert high["score"] - low["score"] > 0.5


def test_pakistan_answers_get_different_results():
    low, high = ask(NO_SIGNS_PK, "/predict/pakistan"), ask(ALL_SIGNS_PK, "/predict/pakistan")
    assert low["model"] == high["model"] == "pakistan"
    assert low["prediction"] == 0 and high["prediction"] == 1
    assert high["score"] - low["score"] > 0.5


@pytest.mark.parametrize("sign", ["cycle_irregular", "hair_growth", "family_pcos"])
def test_every_pakistan_sign_raises_the_score(sign):
    others = [s for s in ("cycle_irregular", "hair_growth", "family_pcos") if s != sign]
    for a, b, bmi in product((0, 1), (0, 1), (16, 21, 27, 35)):
        body = {**NO_SIGNS_PK, "bmi": bmi, others[0]: a, others[1]: b}
        assert ask({**body, sign: 1}, "/predict/pakistan")["score"] > ask({**body, sign: 0}, "/predict/pakistan")["score"]


def test_a_typical_pakistani_student_gets_a_low_score():
    """The Indian model scores students in Pakistan far too high, which is why they have their own."""
    X, y = prepare.load_pakistan()
    average = main.models["pakistan"].predict_proba(X)[:, 1].mean()
    assert average == pytest.approx(y.mean(), abs=0.02)


def everyone():
    """Every combination of signs, at several ages."""
    combos = product((18, 25, 35, 50), *[(0, 1)] * len(prepare.YES_NO))
    return pd.DataFrame(combos, columns=["age", *prepare.YES_NO], dtype=float)


@pytest.mark.parametrize("name", ["answers", "scan"])
@pytest.mark.parametrize("sign", prepare.YES_NO)
def test_every_sign_raises_the_score_for_everyone(name, sign):
    people = everyone().assign(**FEW_FOLLICLES)[main.info[name]["features"]]
    score = lambda value: main.models[name].predict_proba(people.assign(**{sign: value}))[:, 1]  # noqa: E731
    assert (score(1.0) > score(0.0)).all()


@pytest.mark.parametrize("side", ["follicles_left", "follicles_right"])
def test_more_follicles_raise_the_score(side):
    scores = [ask({**NO_SIGNS, **FEW_FOLLICLES, side: n})["score"] for n in (0, 5, 10, 20, 40)]
    assert scores == sorted(scores) and scores[-1] > scores[0]


def test_scan_model_is_used_only_when_follicles_are_sent():
    assert ask(NO_SIGNS)["model"] == "answers"
    assert ask({**NO_SIGNS, **MANY_FOLLICLES})["model"] == "scan"
    assert ask({**NO_SIGNS, "follicles_left": 0, "follicles_right": 0})["model"] == "scan"


@pytest.mark.parametrize("body", [NO_SIGNS, ALL_SIGNS, {**ALL_SIGNS, **MANY_FOLLICLES}, {**NO_SIGNS, "age": 50}])
def test_the_response_agrees_with_itself(body):
    r = ask(body)
    assert r["prediction"] == int(r["score"] >= r["threshold"])
    assert r["similar"]["from"] <= r["score"] * 100 <= r["similar"]["to"]
    effects = [f["effect"] for f in r["factors"]]
    assert effects == sorted(effects, reverse=True)


def test_factors_show_what_one_answer_changed():
    r = ask({**NO_SIGNS, "hair_growth": 1})
    effect = {f["name"]: f["effect"] for f in r["factors"]}
    assert effect["hair_growth"] == pytest.approx(r["score"] - ask(NO_SIGNS)["score"], abs=0.001)
    assert effect["pimples"] == 0


# ---- answers that must be refused

@pytest.mark.parametrize("change", [
    {"age": 17}, {"age": 51}, {"age": None}, {"pimples": 2}, {"pimples": None},
    {"follicles_left": 5}, {"follicles_right": 5}, {**FEW_FOLLICLES, "follicles_left": -1},
    {**FEW_FOLLICLES, "follicles_left": 41}, {"blood_group": "A+"}, {"bmi": 24},
])
def test_answers_the_model_cannot_use_are_refused(change):
    assert client.post("/predict", json={**NO_SIGNS, **change}).status_code == 422


@pytest.mark.parametrize("change", [{"bmi": 5}, {"bmi": 61}, {"bmi": None}, {"family_pcos": 2}, {"age": 22}])
def test_pakistan_answers_the_model_cannot_use_are_refused(change):
    assert client.post("/predict/pakistan", json={**NO_SIGNS_PK, **change}).status_code == 422


def test_a_missing_answer_is_refused():
    for name in NO_SIGNS:
        body = {k: v for k, v in NO_SIGNS.items() if k != name}
        assert client.post("/predict", json=body).status_code == 422, name


# ---- the data and the saved models

def test_cleaning_keeps_the_signs():
    """The first notebook turned every sign into an empty column."""
    X, y = prepare.load_india()
    assert len(X) == 541 and y.sum() == 177
    assert X[prepare.YES_NO].isin([0, 1]).all().all()
    assert (X[prepare.YES_NO].nunique() == 2).all()


def test_pakistan_data_leaves_out_students_who_were_not_sure():
    X, y = prepare.load_pakistan()
    assert len(X) == 570 and y.sum() == 61
    assert list(X.columns) == main.info["pakistan"]["features"]


@pytest.mark.parametrize("damage", [np.nan, 1.0, 3.0])
def test_a_damaged_column_stops_the_training(damage):
    X, _ = prepare.load_india()
    X["pimples"] = damage if damage != 3.0 else X["pimples"] * 3
    with pytest.raises(ValueError, match="pimples"):
        prepare.check(X)


@pytest.mark.parametrize("name", ["answers", "scan", "pakistan"])
def test_the_reported_accuracy_can_be_repeated(name):
    X, y = prepare.load_pakistan() if name == "pakistan" else prepare.load_india()
    about = main.info[name]
    folds = StratifiedKFold(5, shuffle=True, random_state=123)  # a shuffle the notebook doesn't use
    unseen = cross_val_predict(clone(main.models[name]), X[about["features"]], y, cv=folds, method="predict_proba")[:, 1]
    assert roc_auc_score(y, unseen) == pytest.approx(about["roc_auc"], abs=0.03)
    assert (unseen >= about["threshold"])[y == 1].mean() > (0.65 if name == "pakistan" else 0.8)


def test_the_chart_counts_everyone_once():
    details = client.get("/model").json()
    for name, people, with_pcos in (("answers", 541, 177), ("scan", 541, 177), ("pakistan", 570, 61)):
        groups = details[name]["groups"]
        assert sum(g["pcos"] for g in groups) == details[name]["people_with_pcos"] == with_pcos
        assert sum(g["pcos"] + g["no_pcos"] for g in groups) == details[name]["people"] == people


def test_scikit_learn_version_matches_the_saved_models():
    info = json.loads((BACKEND / "models" / "model_info.json").read_text())
    assert sklearn.__version__ == info["scikit_learn"]
    assert f"scikit-learn=={info['scikit_learn']}" in (BACKEND / "requirements.txt").read_text()
