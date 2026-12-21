"""Spatial evaluation with training-only transforms and data-only model snapshots."""
from hashlib import sha256
import json
import platform

import numpy as np

FAMILIES = ("logistic", "tree", "forest", "extra", "boost", "histogram", "svm")
DEFAULTS = dict(seed=42, depth=4, trees=48, C=1., folds=3, block=4, split="blocks", holdout="")
MAX_ROWS = 2000


def parameters(config):
    if not isinstance(config, dict) or config.keys()-DEFAULTS.keys():
        raise ValueError("unknown parameter")
    p = {**DEFAULTS, **config}
    for key, lo, hi in (("seed",0,2**31-1),("depth",1,8),("trees",5,100),
                        ("folds",2,5),("block",2,40)):
        if type(p[key]) is not int or not lo<=p[key]<=hi:
            raise ValueError(key)
    if type(p["C"]) not in (float,int) or not .001<=p["C"]<=100:
        raise ValueError("C")
    if p["split"] not in ("blocks","groups","holdout") or not isinstance(p["holdout"],str):
        raise ValueError("split")
    if (p["split"]=="holdout") != bool(p["holdout"]) or len(p["holdout"])>40:
        raise ValueError("holdout")
    return p


def partitions(rows, p):
    """Remove the queen-neighbour ring around every validation cell."""
    from sklearn.model_selection import GroupKFold
    xy = np.asarray([r["grid"] for r in rows], dtype=int)
    if len(set(map(tuple,xy)))!=len(rows) or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("duplicate sample")
    groups = np.asarray([r["group"] for r in rows])
    if p["split"]=="blocks":
        groups = np.asarray([f"{x}:{y}" for x,y in xy//p["block"]])
    if p["split"]=="holdout":
        mask = groups==p["holdout"]
        splits = [(np.flatnonzero(~mask), np.flatnonzero(mask))]
    else:
        splits = GroupKFold(n_splits=p["folds"]).split(xy,groups=groups)
    for train, test in splits:
        near = {(x+i,y+j) for x,y in xy[test] for i in (-1,0,1) for j in (-1,0,1)}
        train = np.array([i for i in train if tuple(xy[i]) not in near],dtype=int)
        for part in (train,test):
            if len(part)<4 or {rows[i]["target"] for i in part}!={0,1}:
                raise ValueError("both classes required in each buffered partition")
        yield train,test


def estimator(family,p):
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.ensemble import (RandomForestClassifier, ExtraTreesClassifier,
                                  GradientBoostingClassifier, HistGradientBoostingClassifier)
    from sklearn.svm import SVC
    seed = p["seed"]
    options = dict(max_depth=p["depth"],random_state=seed,min_samples_leaf=2)
    ensemble = dict(**options,n_estimators=p["trees"])
    return dict(logistic=LogisticRegression(C=p["C"],random_state=seed,max_iter=1000),
                tree=DecisionTreeClassifier(**options),forest=RandomForestClassifier(**ensemble,n_jobs=1),
                extra=ExtraTreesClassifier(**ensemble,n_jobs=1),
                boost=GradientBoostingClassifier(**ensemble),
                histogram=HistGradientBoostingClassifier(**options,max_iter=p["trees"],early_stopping=False),
                svm=SVC(C=p["C"],kernel="rbf",cache_size=64,random_state=seed))[family]


def tree_record(t, regression=False):
    tree = t.tree_
    return [tree.children_left.tolist(), tree.children_right.tolist(), tree.feature.tolist(),
            tree.threshold.tolist(), tree.value[:,0,0 if regression else 1].tolist()]


def freeze(model, family, scale):
    """Only numerical arrays. Never deserialize a Python estimator."""
    state = dict(family=family,mean=scale.mean_.tolist(),scale=scale.scale_.tolist())
    if family=="logistic":
        state.update(weights=model.coef_[0].tolist(),bias=float(model.intercept_[0]))
    elif family=="svm":
        state.update(support=model.support_vectors_.tolist(),dual=model.dual_coef_[0].tolist(),
                     gamma=float(model._gamma),bias=float(model.intercept_[0]))
    elif family=="histogram":
        trees = [[t.nodes[k].tolist() for k in ("left","right","feature_idx","num_threshold","value")]
                 for (t,) in model._predictors]
        state.update(trees=trees,bias=float(model._baseline_prediction[0,0]),rate=1.)
    elif family=="boost":
        state.update(trees=[tree_record(t,True) for (t,) in model.estimators_],
                     bias=float(model._raw_predict_init(np.zeros((1,len(scale.mean_))))[0,0]),
                     rate=model.learning_rate)
    else:
        trees = [model] if family=="tree" else model.estimators_
        state["trees"] = [tree_record(t) for t in trees]
    return state


def infer(state, X):
    from scipy.special import expit
    family = state["family"]
    if family not in FAMILIES or len(X)>MAX_ROWS or not np.isfinite(X).all():
        raise ValueError("invalid input")
    z = (np.asarray(X)-state["mean"])/state["scale"]
    if z.ndim!=2 or z.shape[1]!=len(state["mean"]) or not np.isfinite(z).all():
        raise ValueError("feature schema")
    if family=="logistic":
        scores = expit(z@state["weights"]+state["bias"])
    elif family=="svm":
        from scipy.spatial.distance import cdist
        scores = expit(np.exp(-state["gamma"]*cdist(z,state["support"],"sqeuclidean"))
                       @state["dual"]+state["bias"])
    else:
        values = np.zeros(len(X))
        if not 1<=len(state["trees"])<=100:
            raise ValueError("invalid tree count")
        if family!="histogram":
            z=z.astype(np.float32).astype(float)
        for tree in state["trees"]:
            left,right,feature,threshold,leaf = map(np.asarray,tree)
            node = np.zeros(len(X),dtype=int)
            for _ in range(10):
                active = left[node] > 0
                if not active.any():
                    break
                n = node[active]
                node[active]=np.where(z[active,feature[n]]<=threshold[n],left[n],right[n])
            else:
                raise ValueError("tree depth or cycle")
            values += leaf[node]
        scores = (expit(state["bias"]+state["rate"]*values) if family in ("boost","histogram")
                  else values/len(state["trees"]))
    if not np.isfinite(scores).all() or np.any((scores<0)|(scores>1)):
        raise ValueError("invalid score")
    return scores


def diagnostics(y, scores, family):
    from sklearn import metrics as m
    from sklearn.calibration import calibration_curve
    fpr,tpr,_ = m.roc_curve(y,scores)
    precision, recall,_ = m.precision_recall_curve(y,scores)
    pred = scores>=.5
    tn,fp,fn,tp = m.confusion_matrix(y,pred,labels=[0,1]).ravel()
    def points(x,z):
        ix=np.linspace(0,len(x)-1,min(len(x),101),dtype=int)
        return np.column_stack([x[ix],z[ix]]).tolist()
    calibration = brier = None
    if family!="svm":
        observed,estimated=calibration_curve(y,scores,n_bins=8,strategy="quantile")
        calibration=points(estimated,observed)
        brier=float(m.brier_score_loss(y,scores))
    return dict(accuracy=float(m.accuracy_score(y,pred)),balanced_accuracy=float(m.balanced_accuracy_score(y,pred)),
                precision=float(m.precision_score(y,pred,zero_division=0)),recall=float(m.recall_score(y,pred)),
                specificity=float(tn/(tn+fp)),f1=float(m.f1_score(y,pred)),roc_auc=float(m.roc_auc_score(y,scores)),
                pr_auc=float(m.auc(recall,precision)),average_precision=float(m.average_precision_score(y,scores)),
                brier=brier,confusion=[[int(tn),int(fp)],[int(fn),int(tp)]],
                roc=points(fpr,tpr),precision_recall=points(recall,precision),calibration=calibration,
                prevalence=float(y.mean()),n=len(y))


def fit(data, family, config):
    import sklearn, scipy
    from sklearn.preprocessing import StandardScaler
    from sklearn.inspection import permutation_importance
    from threadpoolctl import threadpool_limits
    from .samples import FEATURES, EXTRA
    p = parameters(config)
    rows = [r for r in data["rows"] if r["target"] is not None and None not in r["x"]]
    names = data["features"]
    if (family not in FAMILIES or not 40<=len(rows)<=MAX_ROWS or not names
            or len(set(names))!=len(names) or set(names)-FEATURES.keys()-EXTRA.keys()):
        raise ValueError("training schema or sample size")
    X = np.asarray([r["x"] for r in rows],float)
    y = np.asarray([r["target"] for r in rows])
    if (X.shape!=(len(rows),len(names)) or not np.isfinite(X).all() or set(y)!={0,1}
            or min(np.bincount(y))<10 or (family=="svm" and len(rows)>1000)):
        raise ValueError("invalid values or class support")
    if any(np.array_equal(y,col) or np.array_equal(1-y,col) for col in X.T):
        raise ValueError("target copy")
    folds, indices, predictions, effects = [], [], [], []
    rng=p["seed"]
    with threadpool_limits(limits=1):
        def train(ix):
            scale=StandardScaler().fit(X[ix])
            model=estimator(family,p).fit(scale.transform(X[ix]),y[ix])
            return model,scale
        for a,b in partitions(rows,p):
            model,scale=train(a)
            frozen=freeze(model,family,scale)
            score=infer(frozen,X[b])
            test=scale.transform(X[b])
            from scipy.special import expit
            direct=expit(model.decision_function(test)) if family=="svm" else model.predict_proba(test)[:,1]
            if not np.allclose(score,direct,atol=1e-7,rtol=0):
                raise ValueError("serialization mismatch")
            importance=permutation_importance(model,test,y[b],scoring="balanced_accuracy",
                                             n_repeats=5,random_state=rng,n_jobs=1)
            effects.append(importance.importances_mean)
            folds.append(dict(train=[rows[i]["id"] for i in a],test=[rows[i]["id"] for i in b],
                              balanced_accuracy=diagnostics(y[b],score,family)["balanced_accuracy"]))
            indices.extend(b)
            predictions.extend(score)
        if p["split"]!="holdout":
            a=np.arange(len(rows))
            model,scale=train(a)
        state=freeze(model,family,scale)
        direct=expit(model.decision_function(scale.transform(X))) if family=="svm" else model.predict_proba(scale.transform(X))[:,1]
        if not np.allclose(infer(state,X),direct,atol=1e-7,rtol=0):
            raise ValueError("refit mismatch")
    with np.errstate(invalid="ignore",divide="ignore"):
        corr=np.atleast_2d(np.corrcoef(X[a].T))
    explain=dict(permutation=dict(zip(names,np.mean(effects,axis=0).tolist())),
                 fold_sd=dict(zip(names,np.std(effects,axis=0).tolist())),
                 correlations=[[float(v) if np.isfinite(v) else None for v in line] for line in corr],
                 redundant=[[names[i],names[j]] for i,j in zip(*np.where(np.triu(abs(corr),1)>=.9))])
    if hasattr(model,"feature_importances_"):
        explain["impurity"]=dict(zip(names,model.feature_importances_.tolist()))
    if family=="logistic":
        explain["standardized_log_odds"]=dict(zip(names,state["weights"]))
        explain["local"]=[dict(sample=rows[i]["id"],intercept=state["bias"],
            contributions=dict(zip(names,vals.tolist()))) for i,vals in zip(indices[:10],
            scale.transform(X[indices[:10]])*state["weights"])]
    split_hash=sha256(json.dumps([[f["train"],f["test"]] for f in folds]).encode()).hexdigest()
    return dict(family=family,parameters=p,features=names,folds=folds,partition=split_hash,
                evaluation_threshold=.5,training_count=len(a),
                metrics=diagnostics(y[indices],np.asarray(predictions),family),explanation=explain,
                state=state,versions=dict(python=platform.python_version(),numpy=np.__version__,
                sklearn=sklearn.__version__,scipy=scipy.__version__))
