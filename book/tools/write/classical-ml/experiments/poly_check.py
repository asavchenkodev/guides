"""Section 3.2: degree-3 polynomial features on 1,000 housing rows (inputs rank-transformed so no test row extrapolates):
OLS vs ridge vs lasso, train vs test RMSE and number of non-zero weights."""
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer, PolynomialFeatures, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.metrics import mean_squared_error
d = pd.read_csv(Path(__file__).resolve().parent / 'data' / 'housing.csv')
d['rooms_per_household'] = d.total_rooms / d.households; d['bedrooms_per_room'] = d.total_bedrooms / d.total_rooms
d['people_per_household'] = d.population / d.households
y = d.pop('median_house_value').values; d = d.drop(columns='ocean_proximity')
Xtr, Xte, ytr, yte = train_test_split(d, y, test_size=0.2, random_state=42)
Xs, ys = Xtr.iloc[:1000], ytr[:1000]
for deg in (1, 3):
  for name, est in [('OLS', LinearRegression()), ('Ridge a=3', Ridge(3)), ('Lasso a=300', Lasso(300, max_iter=50000))]:
    m = make_pipeline(SimpleImputer(strategy='median'), QuantileTransformer(n_quantiles=200, output_distribution='normal'),
                      PolynomialFeatures(deg, include_bias=False), StandardScaler(), est).fit(Xs, ys)
    c = m[-1].coef_
    print(f'deg{deg} {name:12s} train {mean_squared_error(ys, m.predict(Xs))**.5/1000:6.1f}k test {mean_squared_error(yte, m.predict(Xte))**.5/1000:6.1f}k nonzero {np.sum(np.abs(c)>1e-6)}/{c.size} max|w| {np.abs(c).max()/1000:.0f}k')
from sklearn.linear_model import RidgeCV, LassoCV
for name, est in [('RidgeCV', RidgeCV(alphas=np.logspace(-2, 4, 25))), ('LassoCV', LassoCV(alphas=40, max_iter=50000, cv=5))]:
    m = make_pipeline(SimpleImputer(strategy='median'), QuantileTransformer(n_quantiles=200, output_distribution='normal'),
                      PolynomialFeatures(3, include_bias=False), StandardScaler(), est).fit(Xs, ys)
    c = m[-1].coef_
    print(f'deg3 {name:9s} alpha {m[-1].alpha_:.1f} train {mean_squared_error(ys, m.predict(Xs))**.5/1000:6.1f}k test {mean_squared_error(yte, m.predict(Xte))**.5/1000:6.1f}k nonzero {np.sum(np.abs(c)>1e-6)}/{c.size}')
