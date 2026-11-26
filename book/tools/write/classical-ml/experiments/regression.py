"""Sections 3.1-3.2 and 8.6: price prediction on California housing (1990 census, 20,640 districts).
Prints test metrics per model, the L1/L2 coefficient paths (out/paths.json) and polynomial overfitting numbers."""
import json, time, warnings
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, PolynomialFeatures
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge, Lasso, lasso_path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, mean_absolute_percentage_error
import lightgbm as lgb

warnings.filterwarnings('ignore')
HERE = Path(__file__).resolve().parent
d = pd.read_csv(HERE / 'data' / 'housing.csv')
d['rooms_per_household'] = d.total_rooms / d.households
d['bedrooms_per_room'] = d.total_bedrooms / d.total_rooms
d['people_per_household'] = d.population / d.households
y = d.pop('median_house_value').values
print(f'n={len(y)} median price {np.median(y):.0f} mean {y.mean():.0f}; capped at 500001: {(y >= 500001).mean():.3f}')
NUM = [c for c in d.columns if c != 'ocean_proximity']
Xtr, Xte, ytr, yte = train_test_split(d, y, test_size=0.2, random_state=42)

lin_pre = ColumnTransformer([('num', make_pipeline(SimpleImputer(strategy='median'), StandardScaler()), NUM),
                             ('cat', OneHotEncoder(handle_unknown='ignore'), ['ocean_proximity'])])
tree_pre = ColumnTransformer([('num', SimpleImputer(strategy='median'), NUM),
                              ('cat', OneHotEncoder(handle_unknown='ignore'), ['ocean_proximity'])])


def report(name, pred, t=None):
    rmse = mean_squared_error(yte, pred) ** 0.5
    print(f'{name:28s} RMSE {rmse/1000:6.1f}k  MAE {mean_absolute_error(yte, pred)/1000:5.1f}k  '
          f'MAPE {100*mean_absolute_percentage_error(yte, pred):5.1f}%  R2 {r2_score(yte, pred):.3f}' + (f'  fit {t:.1f}s' if t else ''))


print(f'{"Predict the mean":28s} RMSE {np.sqrt(((yte - ytr.mean())**2).mean())/1000:6.1f}k  MAE {np.abs(yte - ytr.mean()).mean()/1000:5.1f}k')
for name, m, logt in [
    ('Linear regression', make_pipeline(lin_pre, LinearRegression()), False),
    ('Linear on log(price)', make_pipeline(lin_pre, LinearRegression()), True),
    ('Random forest (300)', make_pipeline(tree_pre, RandomForestRegressor(300, min_samples_leaf=2, n_jobs=-1, random_state=0)), False),
    ('LightGBM', make_pipeline(tree_pre, lgb.LGBMRegressor(n_estimators=1500, learning_rate=0.03, num_leaves=63, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0)), False),
    ('LightGBM on log(price)', make_pipeline(tree_pre, lgb.LGBMRegressor(n_estimators=1500, learning_rate=0.03, num_leaves=63, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0)), True),
]:
    t = time.time(); m.fit(Xtr, np.log(ytr) if logt else ytr); ft = time.time() - t
    pr = m.predict(Xte); pr = np.exp(pr) if logt else pr
    report(name, pr, ft)

# Polynomial features: degree 3 on the numeric columns, OLS vs ridge vs lasso, small training set to show overfitting.
Xs, ys = Xtr.iloc[:1000], ytr[:1000]
poly = lambda: ColumnTransformer([('num', make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), PolynomialFeatures(3, include_bias=False), StandardScaler()), NUM)])
for name, est in [('OLS deg3 (1000 rows)', LinearRegression()), ('Ridge a=10 deg3', Ridge(10)), ('Lasso a=500 deg3', Lasso(500, max_iter=20000))]:
    m = make_pipeline(poly(), est).fit(Xs, ys)
    tr = mean_squared_error(ys, m.predict(Xs)) ** 0.5; te = mean_squared_error(yte, m.predict(Xte)) ** 0.5
    coef = m[-1].coef_
    print(f'{name:22s} train RMSE {tr/1000:8.1f}k test RMSE {te/1000:10.1f}k  nonzero {np.sum(np.abs(coef) > 1e-6)}/{coef.size}  max|w| {np.abs(coef).max()/1000:.0f}k')

# Coefficient paths on the 12 standardised numeric features (+ one-hot) for Figure 3.2.
Z = lin_pre.fit_transform(Xtr); Z = Z.toarray() if hasattr(Z, 'toarray') else Z
names = NUM + list(lin_pre.named_transformers_['cat'].get_feature_names_out())
yc = (ytr - ytr.mean()) / 1000
alphas_l, coefs_l, _ = lasso_path(Z, yc, alphas=np.logspace(2, -2, 40))
alphas_r = np.logspace(5, -1, 40)
coefs_r = np.array([Ridge(a, fit_intercept=False).fit(Z, yc).coef_ for a in alphas_r]).T
for a, c in zip(alphas_l[::8], coefs_l.T[::8]):
    print(f'lasso alpha {a:8.3f}: nonzero {np.sum(np.abs(c) > 1e-9)}')
order = np.argsort(-np.abs(coefs_l[:, -1]))
print('largest OLS-like coefs ($k per SD):', [(names[i], round(coefs_l[i, -1], 1)) for i in order[:5]])
first = [names[i] for i in np.argsort([np.argmax(np.abs(c) > 1e-9) if np.any(np.abs(c) > 1e-9) else 99 for c in coefs_l])[:4]]
print('first features to enter lasso:', first)
(HERE / 'out' / 'paths.json').write_text(json.dumps({'names': names, 'lasso_alpha': alphas_l.tolist(), 'lasso': coefs_l.round(2).tolist(),
                                                     'ridge_alpha': alphas_r.tolist(), 'ridge': coefs_r.round(2).tolist()}))
