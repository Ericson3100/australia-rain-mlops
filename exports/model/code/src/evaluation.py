import matplotlib.pyplot as plt
import numpy as np
from sklearn.calibration import CalibrationDisplay
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
    RocCurveDisplay,
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(y, proba, threshold=0.5, prefix=""):
    pred = (proba >= threshold).astype(int)
    m = {
        "pr_auc": average_precision_score(y, proba),
        "roc_auc": roc_auc_score(y, proba),
        "f1": f1_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred),
        "accuracy": accuracy_score(y, pred),
        "brier": brier_score_loss(y, proba),
    }
    return {prefix + k: float(v) for k, v in m.items()}


def best_f1_threshold(y, proba):
    precision, recall, thresholds = precision_recall_curve(y, proba)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
    i = int(np.argmax(f1[:-1]))
    return float(thresholds[i]), float(f1[i])


def report(y, proba, threshold=0.5):
    return classification_report(y, (proba >= threshold).astype(int), target_names=["No", "Yes"], output_dict=True)


def figures(y, proba, threshold):
    out = {}
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    ConfusionMatrixDisplay.from_predictions(y, (proba >= threshold).astype(int), display_labels=["No", "Yes"], ax=ax, colorbar=False)
    ax.set_title(f"Umbral {threshold:.3f}")
    out["confusion_matrix.png"] = fig
    fig, ax = plt.subplots(figsize=(4.5, 3.8))
    PrecisionRecallDisplay.from_predictions(y, proba, ax=ax)
    out["pr_curve.png"] = fig
    fig, ax = plt.subplots(figsize=(4.5, 3.8))
    RocCurveDisplay.from_predictions(y, proba, ax=ax)
    out["roc_curve.png"] = fig
    fig, ax = plt.subplots(figsize=(4.5, 3.8))
    CalibrationDisplay.from_predictions(y, proba, n_bins=10, ax=ax)
    ax.set_title("Calibración")
    out["calibration.png"] = fig
    precision, recall, thr = precision_recall_curve(y, proba)
    fig, ax = plt.subplots(figsize=(4.8, 3.8))
    ax.plot(thr, precision[:-1], label="precisión")
    ax.plot(thr, recall[:-1], label="recall")
    ax.axvline(threshold, color="gray", ls="--", lw=1)
    ax.set_xlabel("umbral")
    ax.legend()
    out["threshold_curve.png"] = fig
    return out


def model_complexity(model):
    name = type(model).__name__
    if name == "LogisticRegression":
        return model.coef_.size + model.intercept_.size
    if name == "RandomForestClassifier":
        return sum(t.tree_.node_count for t in model.estimators_)
    if name == "HistGradientBoostingClassifier":
        return sum(len(p[0].nodes) for p in model._predictors)
    if name == "MLPClassifier":
        return sum(w.size for w in model.coefs_) + sum(b.size for b in model.intercepts_)
    return -1
