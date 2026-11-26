"""Section 4.5 / 10.1: every model family on the churn table. Prints test ROC-AUC, PR-AUC, log loss, train AUC, fit time.
"""
import json, time, warnings
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neural_network import MLPClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss
import lightgbm as lgb, xgboost as xgb
from churn_data import make_churn, FEATURES_NUM, FEATURES_CAT

warnings.filterwarnings('ignore')
OUT = Path(__file__).resolve().parent / 'out'
df, y, p = make_churn()
X = df[FEATURES_NUM + FEATURES_CAT]
Xtr, Xte, ytr, yte, ptr, pte = train_test_split(X, y, p, test_size=0.2, stratify=y, random_state=0)
print(f'train {len(ytr)} test {len(yte)} test churn {yte.mean():.4f}; Bayes test AUC {roc_auc_score(yte, pte):.4f} '
      f'PR-AUC {average_precision_score(yte, pte):.4f} logloss {log_loss(yte, pte):.4f}')

pre_lin = ColumnTransformer([('num', StandardScaler(), FEATURES_NUM),
                             ('cat', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)])


def engineer(d):
    d = d.copy()
    d['new_customer'] = np.exp(-d.tenure_months / 8.0)
    d['calls_ge3'] = (d.support_calls_90d >= 3).astype(float)
    d['login_sat'] = 1 - np.exp(-d.days_since_login / 14.0)
    d['charges_x_monthly'] = (d.monthly_charges - 65) * (d.contract == 'monthly')
    d['inc_x_young'] = d.price_increase_pct * (d.tenure_months < 24)
    return d


ENG = FEATURES_NUM + ['new_customer', 'calls_ge3', 'login_sat', 'charges_x_monthly', 'inc_x_young']
pre_eng = make_pipeline(FunctionTransformer(engineer),
                        ColumnTransformer([('num', StandardScaler(), ENG),
                                           ('cat', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)]))
pre_tree = ColumnTransformer([('num', 'passthrough', FEATURES_NUM),
                              ('cat', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)])

models = {
    'Majority class': make_pipeline(pre_tree, DummyClassifier(strategy='prior')),
    'Logistic regression': make_pipeline(pre_lin, LogisticRegression(max_iter=2000)),
    'Logistic + engineered': make_pipeline(pre_eng, LogisticRegression(max_iter=2000)),
    'Naive Bayes (Gaussian)': make_pipeline(pre_lin, GaussianNB()),
    'k-NN (k=100)': make_pipeline(pre_lin, KNeighborsClassifier(n_neighbors=100)),
    'Decision tree, unlimited': make_pipeline(pre_tree, DecisionTreeClassifier(random_state=0)),
    'Decision tree, depth 6': make_pipeline(pre_tree, DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, random_state=0)),
    'Random forest (500)': make_pipeline(pre_tree, RandomForestClassifier(500, min_samples_leaf=20, n_jobs=-1, random_state=0)),
    'HistGradientBoosting': make_pipeline(pre_tree, HistGradientBoostingClassifier(learning_rate=0.05, max_iter=400, random_state=0)),
    'LightGBM': make_pipeline(pre_tree, lgb.LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0)),
    'XGBoost': make_pipeline(pre_tree, xgb.XGBClassifier(n_estimators=400, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.8, random_state=0)),
    'MLP (64-32)': make_pipeline(pre_lin, MLPClassifier((64, 32), early_stopping=True, random_state=0, max_iter=300)),
}
res = {}
for name, m in models.items():
    t = time.time(); m.fit(Xtr, ytr); ft = time.time() - t
    s = m.predict_proba(Xte)[:, 1]; st = m.predict_proba(Xtr)[:, 1]
    res[name] = s
    print(f'{name:26s} test AUC {roc_auc_score(yte, s):.4f}  PR-AUC {average_precision_score(yte, s):.4f}  '
          f'logloss {log_loss(yte, np.clip(s, 1e-6, 1 - 1e-6)):.4f}  train AUC {roc_auc_score(ytr, st):.4f}  fit {ft:.1f}s')

# SVM: kernel methods scale badly with n; fit on subsamples to show it.
for n in (5000, 10000, 20000):
    m = make_pipeline(pre_lin, SVC(C=1.0, gamma='scale', probability=False))
    t = time.time(); m.fit(Xtr.iloc[:n], ytr[:n]); ft = time.time() - t
    s = m.decision_function(Xte)
    print(f'SVM RBF n={n:6d}            test AUC {roc_auc_score(yte, s):.4f}  PR-AUC {average_precision_score(yte, s):.4f}  fit {ft:.1f}s')

# The score histograms for Figures 8.1 and 8.3 are written by scores.py (same model as the worked example in 8.1).
