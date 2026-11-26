"""Synthetic but realistic customer-churn table with a KNOWN generating process.

Used as the running example of the classical-ml chapter. Because the true churn probability of every customer is
known, the chapter can quote the Bayes ceiling (the best AUC any model could reach) and check whether SHAP recovers
the true drivers. Run directly to print the summary numbers quoted in Section 1.2.
"""
import numpy as np
import pandas as pd

FEATURES_NUM = ['tenure_months', 'monthly_charges', 'support_calls_90d', 'days_since_login', 'num_products',
                'age', 'price_increase_pct', 'account_hash']
FEATURES_CAT = ['contract', 'payment', 'region']


def make_churn(n=50_000, seed=7, prevalence_shift=0.0):
    r = np.random.default_rng(seed)
    contract = r.choice(['monthly', 'one_year', 'two_year'], n, p=[0.55, 0.25, 0.20])
    tenure = np.clip(r.gamma(1.4, 18, n), 0, 72).round()
    tenure = np.where(contract == 'two_year', np.clip(tenure + 12, 0, 72), tenure)
    charges = np.clip(r.normal(65, 25, n), 18, 130).round(2)
    calls = r.poisson(0.9, n)
    login = np.clip(r.exponential(9, n), 0, 120).round()
    products = r.choice([1, 2, 3, 4], n, p=[0.45, 0.30, 0.17, 0.08])
    age = np.clip(r.normal(44, 14, n), 18, 85).round()
    payment = r.choice(['card_auto', 'bank_auto', 'manual'], n, p=[0.45, 0.25, 0.30])
    region = r.choice([f'R{i:02d}' for i in range(12)], n)
    price_inc = r.choice([0, 0, 0, 5, 10, 15], n).astype(float)
    acct = r.uniform(0, 1, n)            # an ID-like number with no signal at all
    month = r.integers(0, 24, n)         # snapshot month, used for the time split

    # True log-odds: non-linear, with interactions, as in real churn data.
    z = -3.75 + prevalence_shift
    z += np.where(contract == 'monthly', 1.25, np.where(contract == 'one_year', 0.0, -1.1))
    z += 1.9 * np.exp(-tenure / 8.0)                               # new customers leave; effect fades
    z += 0.025 * (charges - 65) * (contract == 'monthly')          # price matters only without a contract
    z += np.where(calls >= 3, 1.5, 0.15 * calls)                   # threshold: the third complaint call
    z += 1.4 * (1 - np.exp(-login / 14.0))                         # disengagement saturates
    z += -0.35 * (products - 1)
    z += np.where(payment == 'manual', 0.45, 0.0)
    z += 0.045 * price_inc * (tenure < 24)                         # price increases hit young accounts
    z += 0.004 * (age - 44)
    p = 1 / (1 + np.exp(-z))
    y = (r.uniform(0, 1, n) < p).astype(int)

    # A leaky feature: a retention offer is sent AFTER the customer asks to cancel.
    offer = np.where(y == 1, r.uniform(0, 1, n) < 0.62, r.uniform(0, 1, n) < 0.03).astype(int)

    df = pd.DataFrame(dict(tenure_months=tenure, monthly_charges=charges, support_calls_90d=calls,
                           days_since_login=login, num_products=products, age=age, price_increase_pct=price_inc,
                           account_hash=acct, contract=contract, payment=payment, region=region,
                           snapshot_month=month, retention_offer_sent=offer))
    return df, y, p


if __name__ == '__main__':
    from sklearn.metrics import roc_auc_score, average_precision_score, log_loss
    df, y, p = make_churn()
    print(f'n={len(y)} churn rate={y.mean():.4f}')
    print(f'Bayes ceiling (true p as score): ROC-AUC={roc_auc_score(y, p):.4f} PR-AUC={average_precision_score(y, p):.4f}'
          f' logloss={log_loss(y, p):.4f}')
    for c in ['monthly', 'one_year', 'two_year']:
        m = df.contract == c
        print(f'  churn {c}: {y[m].mean():.3f} share {m.mean():.2f}')
    print('  churn calls>=3:', round(y[df.support_calls_90d >= 3].mean(), 3), 'share', round((df.support_calls_90d >= 3).mean(), 3))
    print('  churn tenure<6:', round(y[df.tenure_months < 6].mean(), 3))
