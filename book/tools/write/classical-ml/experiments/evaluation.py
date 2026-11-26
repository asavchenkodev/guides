"""Chapters 2, 5, 7, 8 and 9: learning curves, curse of dimensionality, CV and search optimism, the confusion matrix at
several thresholds, ROC vs PR under rarer positives, imbalance handling, leakage demos, importance and SHAP.
Writes out/eval.json; prints every number quoted in the text."""
import json, time, warnings
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold, KFold, RandomizedSearchCV, GridSearchCV, learning_curve
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix
import lightgbm as lgb
import shap
from churn_data import make_churn, FEATURES_NUM, FEATURES_CAT

warnings.filterwarnings('ignore')
OUT = Path(__file__).resolve().parent / 'out'
J = {}
df, y, p = make_churn()
X = df[FEATURES_NUM + FEATURES_CAT].copy()
for c in FEATURES_CAT: X[c] = X[c].astype('category')
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
LGB = dict(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.8, verbose=-1, random_state=0)

# ---- confusion matrix at three thresholds (worked example, Section 8.1) ----------------------------------------
m = lgb.LGBMClassifier(**LGB).fit(Xtr, ytr); s = m.predict_proba(Xte)[:, 1]
print(f'LightGBM native categoricals: test AUC {roc_auc_score(yte, s):.4f} PR-AUC {average_precision_score(yte, s):.4f}')
for t in (0.5, 0.3, 0.2, 0.1):
    tn, fp, fn, tp = confusion_matrix(yte, s >= t).ravel()
    print(f't={t}: TP {tp} FP {fp} FN {fn} TN {tn} | precision {tp/(tp+fp):.3f} recall {tp/(tp+fn):.3f} FPR {fp/(fp+tn):.3f} '
          f'accuracy {(tp+tn)/len(yte):.3f} flagged {tp+fp}')
print(f'always "stay": accuracy {1 - yte.mean():.3f}')
# Cost view: a retention call costs 5, a saved churner is worth 100 * 0.3 (30% of called churners stay)
for t in np.arange(0.05, 0.6, 0.05):
    tn, fp, fn, tp = confusion_matrix(yte, s >= t).ravel()
    print(f'  cost-view t={t:.2f}: value {tp*30 - (tp+fp)*5:7.0f}', end='')
print()

# ---- ROC vs PR when positives get rarer (same scores, negatives reweighted) ---------------------------------------
for prev in (yte.mean(), 0.05, 0.005):
    w = np.where(yte == 1, 1.0, (1 - prev) / prev * yte.sum() / (1 - yte).sum())
    print(f'prevalence {prev:.4f}: ROC-AUC {roc_auc_score(yte, s, sample_weight=w):.4f} PR-AUC {average_precision_score(yte, s, sample_weight=w):.4f}')

# ---- imbalance: class weights vs threshold moving (fraud-like 1% version of the table) --------------------------
dfr, yr, _ = make_churn(n=100_000, seed=11, prevalence_shift=-3.0)
Xr = dfr[FEATURES_NUM + FEATURES_CAT].copy()
for c in FEATURES_CAT: Xr[c] = Xr[c].astype('category')
a, b, ya, yb = train_test_split(Xr, yr, test_size=0.3, stratify=yr, random_state=0)
print(f'rare version: prevalence {yr.mean():.4f}, test positives {yb.sum()}')
for name, kw in [('plain', {}), ('scale_pos_weight=prevalence ratio', {'scale_pos_weight': (1 - ya.mean()) / ya.mean()})]:
    mm = lgb.LGBMClassifier(**LGB, **kw).fit(a, ya); sb = mm.predict_proba(b)[:, 1]
    tn, fp, fn, tp = confusion_matrix(yb, sb >= 0.5).ravel()
    print(f'  {name:34s} AUC {roc_auc_score(yb, sb):.4f} PR-AUC {average_precision_score(yb, sb):.4f} mean score {sb.mean():.4f} '
          f'@0.5: TP {tp} FP {fp} recall {tp/(tp+fn):.3f}')

# ---- learning curve (Section 2.3) --------------------------------------------------------------------------------
sizes = [500, 1000, 2000, 5000, 10000, 20000, 40000]
for name, est in [('LightGBM', lgb.LGBMClassifier(**LGB)), ('Logistic', make_pipeline(
        ColumnTransformer([('n', StandardScaler(), FEATURES_NUM), ('c', OneHotEncoder(handle_unknown='ignore'), FEATURES_CAT)]),
        LogisticRegression(max_iter=2000)))]:
    rows = []
    for n in sizes:
        idx = np.random.default_rng(0).choice(len(ytr), n, replace=False)
        est.fit(Xtr.iloc[idx], ytr[idx])
        rows.append((n, roc_auc_score(ytr[idx], est.predict_proba(Xtr.iloc[idx])[:, 1]), roc_auc_score(yte, est.predict_proba(Xte)[:, 1])))
    print(name, ' '.join(f'n={n}: train {a_:.3f} test {b_:.3f}' for n, a_, b_ in rows))
    J.setdefault('lc', {})[name] = rows

# ---- CV spread and the optimism of picking the best of many configurations (Section 7.3/7.4) ---------------------
Xs, ys_ = Xtr.iloc[:4000], ytr[:4000]
cv = StratifiedKFold(5, shuffle=True, random_state=0)
sc = cross_val_score(lgb.LGBMClassifier(**LGB), Xs, ys_, cv=cv, scoring='roc_auc')
print('5-fold AUC on 4000 rows:', sc.round(4), 'mean', sc.mean().round(4), 'sd', sc.std().round(4))
space = {'num_leaves': [4, 8, 15, 31, 63, 127], 'learning_rate': [0.01, 0.03, 0.1, 0.3], 'min_child_samples': [5, 20, 50, 100, 200],
         'n_estimators': [100, 300, 600], 'colsample_bytree': [0.5, 0.8, 1.0], 'reg_lambda': [0, 1, 10]}
t0 = time.time()
rs = RandomizedSearchCV(lgb.LGBMClassifier(verbose=-1, random_state=0, subsample=0.8, subsample_freq=1), space, n_iter=40,
                        cv=cv, scoring='roc_auc', random_state=0, n_jobs=1).fit(Xs, ys_)
print(f'random search 40 configs on 4000 rows: best CV {rs.best_score_:.4f} -> test {roc_auc_score(yte, rs.predict_proba(Xte)[:, 1]):.4f} '
      f'({time.time()-t0:.0f}s) params {rs.best_params_}')
res = rs.cv_results_['mean_test_score']; print(f'  CV scores range {np.nanmin(res):.4f}..{np.nanmax(res):.4f}, median {np.nanmedian(res):.4f}')

# ---- leakage 1: selecting features on all data before CV, on pure noise -------------------------------------------
rng = np.random.default_rng(0)
Xn = rng.normal(size=(100, 5000)); yn = rng.integers(0, 2, 100)
wrong = SelectKBest(f_classif, k=20).fit(Xn, yn).transform(Xn)
acc_w = cross_val_score(LogisticRegression(max_iter=1000), wrong, yn, cv=KFold(5, shuffle=True, random_state=0)).mean()
acc_r = cross_val_score(make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression(max_iter=1000)), Xn, yn,
                        cv=KFold(5, shuffle=True, random_state=0)).mean()
print(f'noise data 100x5000: CV accuracy with selection outside CV {acc_w:.3f}, inside the pipeline {acc_r:.3f}')

# ---- leakage 2: the retention-offer feature -----------------------------------------------------------------------
Xl = Xtr.copy(); Xl['retention_offer_sent'] = df.loc[Xtr.index, 'retention_offer_sent'].values
Xlt = Xte.copy(); Xlt['retention_offer_sent'] = df.loc[Xte.index, 'retention_offer_sent'].values
ml = lgb.LGBMClassifier(**LGB).fit(Xl, ytr)
print(f'with retention_offer_sent: test AUC {roc_auc_score(yte, ml.predict_proba(Xlt)[:, 1]):.4f} PR-AUC '
      f'{average_precision_score(yte, ml.predict_proba(Xlt)[:, 1]):.4f}; at prediction time the flag is 0 for everyone -> '
      f'AUC {roc_auc_score(yte, ml.predict_proba(Xlt.assign(retention_offer_sent=0))[:, 1]):.4f}')

# ---- leakage 3: target encoding of a high-cardinality ID without folds --------------------------------------------
ids = np.random.default_rng(3).integers(0, 20000, len(y))          # e.g. a postcode with no real signal
tr_idx, te_idx = Xtr.index.values, Xte.index.values
te_map = pd.Series(y[tr_idx]).groupby(ids[tr_idx]).mean()
naive_tr = pd.Series(ids[tr_idx]).map(te_map).values
print(f'naive target encoding of a random ID: train AUC of the encoding alone {roc_auc_score(y[tr_idx], naive_tr):.3f}, '
      f'test AUC {roc_auc_score(y[te_idx], pd.Series(ids[te_idx]).map(te_map).fillna(y[tr_idx].mean()).values):.3f}')

# ---- importances: impurity vs permutation vs SHAP ------------------------------------------------------------------
Xd = pd.get_dummies(X, columns=FEATURES_CAT, dtype=float)
dtr, dte = Xd.loc[Xtr.index], Xd.loc[Xte.index]
rf = RandomForestClassifier(300, min_samples_leaf=1, max_features='sqrt', n_jobs=-1, random_state=0).fit(dtr, ytr)
imp = pd.Series(rf.feature_importances_, dtr.columns).sort_values(ascending=False)
print('RF impurity importance top 6:', imp.head(6).round(3).to_dict(), ' rank of account_hash:', list(imp.index).index('account_hash') + 1)
pi = permutation_importance(rf, dte, yte, scoring='roc_auc', n_repeats=3, random_state=0, n_jobs=1)
pim = pd.Series(pi.importances_mean, dtr.columns).sort_values(ascending=False)
print('RF permutation importance (AUC drop) top 6:', pim.head(6).round(4).to_dict(), ' account_hash:', round(pim['account_hash'], 4))
J['imp'] = {'impurity': imp.head(10).round(4).to_dict(), 'perm': pim.head(10).round(4).to_dict(),
            'imp_hash': round(float(imp['account_hash']), 4), 'perm_hash': round(float(pim['account_hash']), 4)}

expl = shap.TreeExplainer(m)
sv = expl.shap_values(Xte.iloc[:3000])
sv = sv[1] if isinstance(sv, list) else sv
mean_abs = pd.Series(np.abs(sv).mean(0), Xte.columns).sort_values(ascending=False)
print('SHAP mean |value| (log-odds):', mean_abs.round(3).to_dict())
base = float(np.ravel(expl.expected_value)[-1])
# one customer: a high-risk example for the waterfall
s3 = m.predict_proba(Xte.iloc[:3000])[:, 1]
i = int(np.argsort(-s3)[40])
row = Xte.iloc[i]
contrib = pd.Series(sv[i], Xte.columns).sort_values(key=np.abs, ascending=False)
print(f'customer #{i}: base log-odds {base:.3f} (p {1/(1+np.exp(-base)):.3f}); sum {base + sv[i].sum():.3f} -> p {s3[i]:.3f}')
print('  features:', row.to_dict())
print('  contributions:', contrib.round(3).to_dict())
J['shap'] = {'base': round(base, 3), 'p': round(float(s3[i]), 3), 'row': {k: (str(v) if not isinstance(v, (int, float, np.number)) else float(v)) for k, v in row.items()},
             'contrib': contrib.round(3).to_dict(), 'mean_abs': mean_abs.round(3).to_dict()}
# dependence: SHAP of tenure vs tenure (shows the learned shape)
tv = Xte.iloc[:3000]['tenure_months'].values; tsv = sv[:, list(Xte.columns).index('tenure_months')]
bins = [0, 3, 6, 9, 12, 18, 24, 36, 48, 73]
dep = [(bins[k], bins[k + 1], round(float(tsv[(tv >= bins[k]) & (tv < bins[k + 1])].mean()), 3)) for k in range(len(bins) - 1)]
print('tenure dependence (mean SHAP per bin):', dep)
J['dep'] = dep

# ---- curse of dimensionality (Section 5.3) -----------------------------------------------------------------------
for dim in (2, 10, 100, 1000):
    Z = np.random.default_rng(0).uniform(size=(1000, dim)); q = Z[0]; dd = np.sqrt(((Z[1:] - q) ** 2).sum(1))
    print(f'dim {dim:5d}: nearest/farthest distance ratio {dd.min()/dd.max():.3f}')

(OUT / 'eval.json').write_text(json.dumps(J, default=float))
