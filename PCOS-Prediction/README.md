# PCOS Risk Predictor

Answer a few questions and see how closely they match people with PCOS (polycystic ovary syndrome) in two public datasets. It is a learning project. **It can't diagnose PCOS or rule it out.**

- `ML/`: the data, the cleaning rules (`prepare.py`) and the training notebook
- `backend/`: FastAPI app that loads the saved models
- `frontend/`: React form

## Run it

```bash
cd backend
python -m venv ml-env
ml-env\Scripts\activate          # macOS/Linux: source ml-env/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

Tests: `pip install -r requirements-dev.txt`, then `python -m pytest` in `backend/`.

To retrain, install the same file and run `ML/Training/train_model.ipynb` from its own folder. If you change the scikit-learn version, retrain, because the saved models are only sure to load with the version that made them.

## The models

You choose who to be compared with, because the two groups are very different.

| | Pakistan | India | India with ultrasound |
| --- | --- | --- | --- |
| People | 570 students | 541 hospital patients | the same 541 |
| With PCOS | 61 (11%) | 177 (33%) | 177 (33%) |
| Questions | 4: periods, extra hair, family, height and weight | 6: age, periods, weight gain, extra hair, darker skin, pimples | the same 6, plus follicle counts |
| ROC-AUC | 0.84 | 0.88 | 0.96 |
| PCOS cases caught | 74% | 85% | 86% |
| Flags that were right | 29% | 64% | 88% |

All three are logistic regression. Random forest and XGBoost were tried too, and their scores were less accurate. Every number comes from repeated cross-validation, so it describes people the model had not seen.

**Why Pakistan has its own model:** a model trained on two shared answers in India ranked students in Pakistan reasonably well (ROC-AUC 0.74), but gave them an average score of 33% when only 11% said they have PCOS.

**Where the cut-off sits:** missing a real case is the worse mistake, so the cut-off is set to catch 85% of cases in India and 75% in Pakistan. PCOS is less common among the students, so catching more there would flag about a third of everyone else.

## Limits

- The Pakistan data is what students said about themselves in an online survey. Some may have PCOS without knowing.
- With only 61 cases, the Pakistan ROC-AUC could be anywhere from about 0.78 to 0.89.
- The Indian data comes from hospital patients, so its scores are too high for the general public.
- Follicle counts are part of how doctors diagnose PCOS, so the ultrasound model is expected to do well.
- None of this has been tested in a clinic.

Sources and licences are in [ML/data/README.md](ML/data/README.md).
