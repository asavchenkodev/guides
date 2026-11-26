"""Two-dimensional data for the pictures: decision boundaries per model family (Fig 5.4), tree splits on the churn
table (Fig 4.1), boosting steps (Fig 4.3), k-means iterations (Fig 6.1), clustering comparison (Fig 6.2), PCA (Fig 6.3).
Writes out/toy2d.json and prints the numbers quoted in the text."""
import json, warnings
from pathlib import Path
import numpy as np
from sklearn.datasets import make_moons, make_blobs, load_digits
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.cluster import KMeans, DBSCAN
from sklearn.mixture import GaussianMixture
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score
from churn_data import make_churn

warnings.filterwarnings('ignore')
OUT = Path(__file__).resolve().parent / 'out'
J = {}
r2 = lambda a: np.round(a, 3).tolist()

# ---- decision boundaries on moons -------------------------------------------------------------------------------
X, y = make_moons(600, noise=0.32, random_state=3)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.5, random_state=0)
G = 48
xs = np.linspace(-1.6, 2.6, G); ys = np.linspace(-1.2, 1.7, G)
gx, gy = np.meshgrid(xs, ys); grid = np.c_[gx.ravel(), gy.ravel()]
fams = [('Logistic regression', make_pipeline(StandardScaler(), LogisticRegression())),
        ('Naive Bayes', GaussianNB()),
        ('k-NN, k = 15', make_pipeline(StandardScaler(), KNeighborsClassifier(15))),
        ('k-NN, k = 1', KNeighborsClassifier(1)),
        ('Decision tree, depth 4', DecisionTreeClassifier(max_depth=4, random_state=0)),
        ('Random forest', RandomForestClassifier(300, min_samples_leaf=3, random_state=0)),
        ('Gradient boosting', GradientBoostingClassifier(n_estimators=150, max_depth=2, learning_rate=0.1, random_state=0)),
        ('SVM, RBF kernel', make_pipeline(StandardScaler(), SVC(C=1, gamma=1, probability=True, random_state=0)))]
J['db'] = {'xs': r2(xs), 'ys': r2(ys), 'Xtr': r2(Xtr[:200]), 'ytr': ytr[:200].tolist(), 'models': []}
for name, m in fams:
    m.fit(Xtr, ytr)
    acc_tr, acc_te = m.score(Xtr, ytr), m.score(Xte, yte)
    P = m.predict_proba(grid)[:, 1].reshape(G, G)
    J['db']['models'].append({'name': name, 'p': np.round(P, 2).tolist(), 'tr': round(acc_tr, 3), 'te': round(acc_te, 3)})
    print(f'moons {name:24s} train acc {acc_tr:.3f} test acc {acc_te:.3f}')

# ---- a tree on the churn table, two features ----------------------------------------------------------------------
df, yc, _ = make_churn()
m = df.contract == 'monthly'
X2 = df.loc[m, ['tenure_months', 'support_calls_90d']].values; y2 = yc[m.values]
t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=200, random_state=0).fit(X2, y2)
print(export_text(t, feature_names=['tenure', 'calls'], show_weights=True))
tr = t.tree_
nodes = []
for i in range(tr.node_count):
    v = tr.value[i][0]; n = int(tr.n_node_samples[i])
    nodes.append({'f': int(tr.feature[i]), 'thr': float(tr.threshold[i]), 'l': int(tr.children_left[i]), 'r': int(tr.children_right[i]),
                  'n': n, 'rate': round(float(v[1] / v.sum()), 3)})
print('monthly-contract customers', m.sum(), 'churn', round(y2.mean(), 3))
gini0 = 1 - (y2.mean() ** 2 + (1 - y2.mean()) ** 2)
L = X2[:, 0] <= nodes[0]['thr']
gl = 1 - (y2[L].mean() ** 2 + (1 - y2[L].mean()) ** 2); gr = 1 - (y2[~L].mean() ** 2 + (1 - y2[~L].mean()) ** 2)
print(f'root gini {gini0:.4f}; left n={L.sum()} rate {y2[L].mean():.3f} gini {gl:.4f}; right n={(~L).sum()} rate {y2[~L].mean():.3f} gini {gr:.4f}; '
      f'weighted {(L.mean()*gl + (~L).mean()*gr):.4f}')
rs = np.random.default_rng(1); idx = rs.choice(len(y2), 400, replace=False)
J['tree'] = {'nodes': nodes, 'pts': X2[idx].tolist(), 'y': y2[idx].tolist(), 'n': int(m.sum()), 'rate': round(float(y2.mean()), 3)}

# ---- boosting steps on 1-D regression ------------------------------------------------------------------------------
rs = np.random.default_rng(5)
x1 = np.sort(rs.uniform(0, 10, 80)); y1 = np.sin(x1) * 2 + 0.25 * x1 + rs.normal(0, 0.45, 80)
gb = GradientBoostingRegressor(n_estimators=100, max_depth=1, learning_rate=0.3, random_state=0).fit(x1[:, None], y1)
xg = np.linspace(0, 10, 200)
stages = list(gb.staged_predict(xg[:, None])); st_tr = list(gb.staged_predict(x1[:, None]))
J['boost'] = {'x': r2(x1), 'y': r2(y1), 'xg': r2(xg), 'f0': round(float(y1.mean()), 3),
              'steps': {k: r2(stages[k - 1]) for k in (1, 2, 3, 10, 100)},
              'resid1': r2(y1 - y1.mean()), 'resid_k': {k: r2(y1 - st_tr[k - 1]) for k in (1, 3, 10, 100)}}
for k in (1, 2, 3, 10, 30, 100):
    print(f'boost stumps lr 0.3: after {k:3d} trees train RMSE {np.sqrt(((y1 - st_tr[k-1])**2).mean()):.3f}')
print(f'start (mean only) RMSE {y1.std():.3f}, noise sd 0.45')

# ---- k-means iterations -------------------------------------------------------------------------------------------
Xb, yb = make_blobs(240, centers=[[-2, -1], [2, -1.2], [0, 2]], cluster_std=[0.8, 0.9, 0.7], random_state=2)
C = np.array([[-2.6, 2.8], [-1.6, 2.2], [3.2, 2.6]])   # a poor start, to make the iterations visible
km_steps = []
for it in range(6):
    d = ((Xb[:, None, :] - C[None]) ** 2).sum(-1); a = d.argmin(1)
    km_steps.append({'C': r2(C), 'a': a.tolist(), 'inertia': round(float(d.min(1).sum()), 1)})
    Cn = np.array([Xb[a == k].mean(0) for k in range(3)])
    if np.allclose(Cn, C): break
    C = Cn
for i, s in enumerate(km_steps): print(f'k-means iter {i}: inertia {s["inertia"]}')
J['km'] = {'X': r2(Xb), 'steps': km_steps}
for k in range(1, 7):
    print(f'  k={k} inertia {KMeans(k, n_init=10, random_state=0).fit(Xb).inertia_:.1f}')

# ---- clustering comparison ---------------------------------------------------------------------------------------
sets = {}
Xa, ya = make_blobs(300, centers=3, random_state=170); Xa = Xa @ np.array([[0.6, -0.64], [-0.41, 0.85]]); sets['Stretched blobs'] = (Xa, ya, 3)
Xm, ym = make_moons(300, noise=0.06, random_state=0); sets['Two moons'] = (Xm, ym, 2)
Xn, yn = make_blobs(270, centers=[[0, 0], [4, 0.5]], cluster_std=[0.6, 0.6], random_state=4)
noise = np.random.default_rng(0).uniform([-2.5, -2.5], [6.5, 3.5], (30, 2)); Xn = np.r_[Xn, noise]; yn = np.r_[yn, -np.ones(30, int)]
sets['Blobs plus noise'] = (Xn, yn, 2)
J['cl'] = []
for name, (Xs_, ys_, k) in sets.items():
    Z = StandardScaler().fit_transform(Xs_)
    eps = {'Stretched blobs': 0.3, 'Two moons': 0.3, 'Blobs plus noise': 0.3}[name]
    labs = {'k-means': KMeans(k, n_init=10, random_state=0).fit_predict(Z),
            'GMM': GaussianMixture(k, covariance_type='full', random_state=0).fit(Z).predict(Z),
            'DBSCAN': DBSCAN(eps=eps, min_samples=6).fit_predict(Z)}
    row = {'name': name, 'X': r2(Z), 'labels': {a: l.tolist() for a, l in labs.items()}}
    J['cl'].append(row)
    print(name, {a: round(adjusted_rand_score(ys_, l), 3) for a, l in labs.items()}, 'DBSCAN noise pts', int((labs['DBSCAN'] == -1).sum()))

# ---- PCA ---------------------------------------------------------------------------------------------------------
D = load_digits().data
pca = PCA().fit(StandardScaler().fit_transform(D)); ev = np.cumsum(pca.explained_variance_ratio_)
print('digits: dims', D.shape, 'components for 80/90/95/99%:', [int(np.searchsorted(ev, q) + 1) for q in (0.8, 0.9, 0.95, 0.99)],
      'first two', ev[1].round(3))
pr = PCA().fit(D); evr = np.cumsum(pr.explained_variance_ratio_)
print('digits unscaled: for 90/95%:', [int(np.searchsorted(evr, q) + 1) for q in (0.9, 0.95)])
J['pca'] = {'cum': r2(ev)}
rs = np.random.default_rng(11)
P2 = rs.multivariate_normal([0, 0], [[3.0, 1.9], [1.9, 1.6]], 160)
p2 = PCA().fit(P2)
print('2-D cloud: explained', p2.explained_variance_ratio_.round(3), 'components', p2.components_.round(3))
J['pca2'] = {'X': r2(P2), 'comp': r2(p2.components_), 'sd': r2(np.sqrt(p2.explained_variance_))}

(OUT / 'toy2d.json').write_text(json.dumps(J))
print('toy2d.json', (OUT / 'toy2d.json').stat().st_size // 1024, 'KB')
