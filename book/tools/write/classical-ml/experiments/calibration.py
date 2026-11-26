"""Sections 3.3, 5.4 and 8.4: reliability of predicted probabilities (expected calibration error, mean prediction vs
observed rate in the top-score decile) for logistic regression, naive Bayes, random forest, LightGBM and class-weighted LightGBM."""
import warnings; warnings.filterwarnings('ignore')
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.ensemble import RandomForestClassifier
import lightgbm as lgb
from churn_data import make_churn, FEATURES_NUM, FEATURES_CAT
df, y, _ = make_churn(); X = df[FEATURES_NUM + FEATURES_CAT]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
lin = ColumnTransformer([('n', StandardScaler(), FEATURES_NUM), ('c', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)])
tre = ColumnTransformer([('n', 'passthrough', FEATURES_NUM), ('c', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)])
L = dict(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0, n_jobs=2)
def ece(p, y, nb=10):
    b = np.minimum((p * nb).astype(int), nb - 1); return sum(abs(p[b == k].mean() - y[b == k].mean()) * (b == k).mean() for k in range(nb) if (b == k).any())
for name, m in [('Logistic', make_pipeline(lin, LogisticRegression(max_iter=2000))), ('Naive Bayes', make_pipeline(lin, GaussianNB())),
                ('Random forest', make_pipeline(tre, RandomForestClassifier(500, min_samples_leaf=20, n_jobs=2, random_state=0))),
                ('LightGBM', make_pipeline(tre, lgb.LGBMClassifier(**L))),
                ('LightGBM class-weighted', make_pipeline(tre, lgb.LGBMClassifier(**L, scale_pos_weight=(1 - ytr.mean()) / ytr.mean())))]:
    p = m.fit(Xtr, ytr).predict_proba(Xte)[:, 1]
    top = p >= np.quantile(p, 0.9); mid = (p >= 0.25) & (p < 0.35)
    print(f'{name:24s} ECE {ece(p, yte):.3f}  mean p {p.mean():.3f} (rate {yte.mean():.3f})  top decile: predicted {p[top].mean():.3f} observed {yte[top].mean():.3f}'
          f'  scored 0.25-0.35: n {mid.sum()} observed {yte[mid].mean():.3f}')
