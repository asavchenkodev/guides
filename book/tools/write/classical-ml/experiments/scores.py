"""Sections 8.1-8.3: the LightGBM churn model with native categorical features (same as evaluation.py). Writes the test-score
histograms (bins of 0.01) to out/scores.json for Figures 8.1 and 8.3 and prints the worked confusion matrices."""
import json, warnings
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix
import lightgbm as lgb
from churn_data import make_churn, FEATURES_NUM, FEATURES_CAT
warnings.filterwarnings('ignore')
df, y, p = make_churn()
X = df[FEATURES_NUM + FEATURES_CAT].copy()
for c in FEATURES_CAT: X[c] = X[c].astype('category')
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
m = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1,
                       colsample_bytree=0.8, verbose=-1, random_state=0).fit(Xtr, ytr)
s = m.predict_proba(Xte)[:, 1]
print(f'test AUC {roc_auc_score(yte, s):.4f} PR-AUC {average_precision_score(yte, s):.4f}')
for t in (0.5, 0.3):
    tn, fp, fn, tp = confusion_matrix(yte, s >= t).ravel(); print(f't={t}: TP {tp} FP {fp} FN {fn} TN {tn}')
bins = np.linspace(0, 1, 101)
hp, _ = np.histogram(s[yte == 1], bins); hn, _ = np.histogram(s[yte == 0], bins)
(Path(__file__).resolve().parent / 'out' / 'scores.json').write_text(json.dumps({'pos': hp.tolist(), 'neg': hn.tolist(), 'n_pos': int(yte.sum()), 'n_neg': int((1 - yte).sum())}))
print('max neg bin', hn.max(), 'max score', s.max().round(3))
