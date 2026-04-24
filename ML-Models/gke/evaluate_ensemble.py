"""
Evaluate the ensemble (majority voting) performance on the GKE mixed dataset.
This script loads the three trained models and evaluates their ensemble performance.
"""

import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report, confusion_matrix,
    roc_auc_score, precision_recall_fscore_support, accuracy_score
)
import joblib
import warnings
warnings.filterwarnings('ignore')

OUTPUT_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(OUTPUT_DIR, "gke_mixed_dataset.csv")
MODELS_DIR = os.path.join(OUTPUT_DIR, "models_mixed_onehot")
TARGET_COL = 'sla_violated'

print("=" * 80)
print("ENSEMBLE EVALUATION (MAJORITY VOTING)")
print("=" * 80)
print("\nDataset: GKE Mixed 4-hour")
print("Approach: Majority voting from 3 models (SVM, Random Forest, Logistic Regression)")

# ── Load Data ─────────────────────────────────────────────────────────────────
print("\n" + "-" * 80)
print("LOADING DATA")
print("-" * 80)

df = pd.read_csv(DATA_PATH)
print(f"Loaded {len(df)} rows")

# Drop pattern column
if 'pattern' in df.columns:
    df = df.drop(columns=['pattern'])

# One-hot encode service feature
service_dummies = pd.get_dummies(df['service'], prefix='service', dtype=int)
df = df.drop(columns=['service'])
df = pd.concat([df, service_dummies], axis=1)

# Prepare X and y
FEATURE_COLS = [col for col in df.columns if col != TARGET_COL]
X = df[FEATURE_COLS]
y = df[TARGET_COL]

# Handle NaN/inf values
X = X.replace([np.inf, -np.inf], np.nan)
X = X.fillna(0)

print(f"Dataset shape: {X.shape}")
print(f"Class distribution: 0={(y==0).sum()}  1={(y==1).sum()}  ({round((y==1).sum()/len(y)*100,2)}% violations)")

# ── Split Data ────────────────────────────────────────────────────────────────
print("\n" + "-" * 80)
print("TRAIN/TEST SPLIT (80/20)")
print("-" * 80)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

print(f"Test:  {len(X_test)} samples")
print(f"Test violations:  {y_test.sum()} ({round(y_test.sum()/len(y_test)*100,1)}%)")

# ── Load Models ───────────────────────────────────────────────────────────────
print("\n" + "-" * 80)
print("LOADING MODELS")
print("-" * 80)

# Check if models exist
model_files = {
    'SVM': os.path.join(OUTPUT_DIR, 'models_additional', 'model_svm.joblib'),
    'RandomForest': os.path.join(MODELS_DIR, 'model_rf.joblib'),
    'LogisticRegression': os.path.join(MODELS_DIR, 'model_lr.joblib')
}

models = {}
for name, model_path in model_files.items():
    if os.path.exists(model_path):
        models[name] = joblib.load(model_path)
        print(f"✓ Loaded {name} from {os.path.basename(os.path.dirname(model_path))}")
    else:
        print(f"✗ Model not found: {model_path}")

if len(models) < 3:
    print("\nERROR: Not all models found. Please train models first.")
    print("Expected models: SVM, RandomForest, LogisticRegression")
    exit(1)

# ── Get Individual Predictions ────────────────────────────────────────────────
print("\n" + "-" * 80)
print("GETTING INDIVIDUAL MODEL PREDICTIONS")
print("-" * 80)

predictions = {}
probabilities = {}

for name, model in models.items():
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    predictions[name] = y_pred
    probabilities[name] = y_proba
    print(f"{name}: {y_pred.sum()} positive predictions")

# ── Ensemble: Majority Voting ─────────────────────────────────────────────────
print("\n" + "-" * 80)
print("ENSEMBLE: MAJORITY VOTING")
print("-" * 80)

# Stack predictions
pred_matrix = np.column_stack([predictions[name] for name in ['SVM', 'RandomForest', 'LogisticRegression']])

# Majority voting: predict 1 if at least 2 out of 3 models predict 1
ensemble_pred = (pred_matrix.sum(axis=1) >= 2).astype(int)

print(f"Ensemble positive predictions: {ensemble_pred.sum()}")

# For probability, use average of probabilities
ensemble_proba = np.mean([probabilities[name] for name in ['SVM', 'RandomForest', 'LogisticRegression']], axis=0)

# ── Evaluate Ensemble ─────────────────────────────────────────────────────────
print("\n" + "=" * 80)
print("ENSEMBLE EVALUATION ON TEST SET")
print("=" * 80)

cm = confusion_matrix(y_test, ensemble_pred)
roc = roc_auc_score(y_test, ensemble_proba)
acc = accuracy_score(y_test, ensemble_pred)
prec, rec, f1, _ = precision_recall_fscore_support(y_test, ensemble_pred, average=None)

print("\nClassification Report:")
print(classification_report(y_test, ensemble_pred, target_names=['No Violation', 'Violation']))
print(f"Accuracy: {acc:.4f}")
print(f"ROC-AUC:  {roc:.4f}")
print(f"\nConfusion Matrix:")
print(f"                 Predicted")
print(f"                 No    Yes")
print(f"Actual No    {cm[0,0]:6d} {cm[0,1]:6d}")
print(f"Actual Yes   {cm[1,0]:6d} {cm[1,1]:6d}")

# Calculate metrics
ensemble_results = {
    'precision_1': round(prec[1], 3),
    'recall_1': round(rec[1], 3),
    'f1_1': round(f1[1], 3),
    'roc_auc': round(roc, 3),
    'tn': int(cm[0,0]),
    'fp': int(cm[0,1]),
    'fn': int(cm[1,0]),
    'tp': int(cm[1,1])
}

# ── Compare with Individual Models ────────────────────────────────────────────
print("\n" + "=" * 80)
print("COMPARISON: INDIVIDUAL MODELS vs ENSEMBLE")
print("=" * 80)

# Load individual results
results_path = os.path.join(OUTPUT_DIR, 'results_mixed_onehot.json')
additional_results_path = os.path.join(OUTPUT_DIR, 'results_additional_models.json')

individual_results = {}
if os.path.exists(results_path):
    with open(results_path, 'r') as f:
        individual_results.update(json.load(f))

if os.path.exists(additional_results_path):
    with open(additional_results_path, 'r') as f:
        individual_results.update(json.load(f))

if individual_results:
    print(f"\n  {'Model':<22} {'Prec(1)':>8} {'Rec(1)':>8} {'F1(1)':>8} {'ROC-AUC':>9}")
    print(f"  {'-'*60}")
    
    # Print individual models in the order used in the paper
    for name in ['LogisticRegression', 'SVM', 'RandomForest']:
        if name in individual_results:
            r = individual_results[name]
            print(f"  {name:<22} {r['precision_1']:>8.3f} {r['recall_1']:>8.3f} {r['f1_1']:>8.3f} {r['roc_auc']:>9.3f}")
    
    # Print ensemble
    print(f"  {'-'*60}")
    print(f"  {'Ensemble (Majority)':<22} {ensemble_results['precision_1']:>8.3f} {ensemble_results['recall_1']:>8.3f} {ensemble_results['f1_1']:>8.3f} {ensemble_results['roc_auc']:>9.3f}")

# ── Save Ensemble Results ─────────────────────────────────────────────────────
ensemble_results_path = os.path.join(OUTPUT_DIR, 'ensemble_results.json')
with open(ensemble_results_path, 'w') as f:
    json.dump(ensemble_results, f, indent=2)
print(f"\n✓ Saved ensemble results to: {ensemble_results_path}")

print("\n" + "=" * 80)
print("ENSEMBLE EVALUATION COMPLETE")
print("=" * 80)
print(f"\nKey Findings:")
print(f"  • Ensemble Recall: {ensemble_results['recall_1']:.1%} (missed {ensemble_results['fn']} out of {y_test.sum()} violations)")
print(f"  • Ensemble Precision: {ensemble_results['precision_1']:.1%}")
print(f"  • Ensemble F1-Score: {ensemble_results['f1_1']:.3f}")
print(f"  • Ensemble ROC-AUC: {ensemble_results['roc_auc']:.3f}")
