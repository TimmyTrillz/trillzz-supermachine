import pickle, numpy as np, pandas as pd, os
os.environ.setdefault('OMP_NUM_THREADS', '4')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import lightgbm as lgb
FE = ['gap', 'rng', 'vr', 'wait', 'r5', 'r20', 'spx', 'side', 'wd', 'season']
F = pd.read_pickle('out/ml14_sel_base.pkl').dropna(subset=FE)
models = {}
for ex in ('close', 'd2'):
    d = F[F.ex == ex]; X = d[FE].values; y = (d.R > 0).astype(int).values
    lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000)).fit(X, y)
    gb = lgb.LGBMClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, min_child_samples=40, verbose=-1).fit(X, y)
    models[(ex, 'lr')] = lr; models[(ex, 'gb')] = gb
    print(ex, len(d), 'base rate', y.mean().round(3), 'lr coefs', dict(zip(FE, lr[-1].coef_[0].round(2))))
pickle.dump(models, open('out/ml14_models.pkl', 'wb'))
