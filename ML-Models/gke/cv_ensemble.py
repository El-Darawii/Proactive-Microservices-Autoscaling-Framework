"""
5-Fold Cross-Validation for Ensemble (Majority Voting)
Uses the three selected models: Logistic Regression, SVM, Random Forest
"""

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import warnings
warnings.filterwarnings('ignore')

OUTPUT_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(OUTPUT_DIR, "gke_mixed_dataset.csv")

print("=" * 80)
print("ENSEMBLE 5-FOLD CROSS-VALIDATION (MAJORITY VOTING)")
print("=" * 80)
print("\nModels: Logistic Regression, SVM, Random Forest")
print("Strategy: Majority voting (2 out of 3)")

# Load data
df = pd.read_csv(DATA_PATH)
print(f"\nLoaded {len(df)} samples")

# Drop pattern column
if 'pattern' in df.columns:
    df = df.drop(columns=['pattern'])

# One-hot encode service feature
service_dummies = pd.get_dummies(df['service'], prefix='service', dtype=int)
df = df.drop(columns=['service'])
df = pd.concat([df, service_dummies], axis=1)

# Prepare X and y
X = df.drop(columns=['sla_violated'])
y = df['sla_violated']

# Handle NaN/inf values
X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

print(f"Dataset shape: {X.shape}")
print(f"Class distribution: 0={(y==0).sum()}, 1={(y==1).sum()}")

# Create models
lr_pipeline = Pipeline([
    ('scaler', StandardScaler()),
    ('lr', LogisticRegression(class_weight='balanced', max_iter=1000, random_state=42))
])

svm_pipeline = Pipeline([
    ('scaler', StandardScaler()),
    ('svm', SVC(kernel='rbf', class_weight='balanced', probability=True, random_state=42))
])

rf_model = RandomForestClassifier(n_estimators=200, max_depth=8, class_weight='balanced', random_state=42)

# 5-fold cross-validation
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

print("\n" + "-" * 80)
print("Running 5-Fold Cross-Validation...")
print("-" * 80)

fold_results = []

for fold_idx, (train_idx, test_idx) in enumerate(cv.split(X, y), 1):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    
    print(f"\nFold {fold_idx}:")
    print(f"  Train: {len(X_train)} samples, Test: {len(X_test)} samples")
    
    # Train all three models
    lr_pipeline.fit(X_train, y_train)
    svm_pipeline.fit(X_train, y_train)
    rf_model.fit(X_train, y_train)
    
    # Get predictions
    lr_pred = lr_pipeline.predict(X_test)
    svm_pred = svm_pipeline.predict(X_test)
    rf_pred = rf_model.predict(X_test)
    
    # Get probabilities for ROC-AUC
    lr_proba = lr_pipeline.predict_proba(X_test)[:, 1]
    svm_proba = svm_pipeline.predict_proba(X_test)[:, 1]
    rf_proba = rf_model.predict_proba(X_test)[:, 1]
    
    # Majority voting
    votes = np.column_stack([lr_pred, svm_pred, rf_pred])
    ensemble_pred = (votes.sum(axis=1) >= 2).astype(int)
    
    # Average probabilities for ROC-AUC
    ensemble_proba = (lr_proba + svm_proba + rf_proba) / 3
    
    # Calculate metrics
    acc = accuracy_score(y_test, ensemble_pred)
    prec = precision_score(y_test, ensemble_pred)
    rec = recall_score(y_test, ensemble_pred)
    f1 = f1_score(y_test, ensemble_pred)
    roc = roc_auc_score(y_test, ensemble_proba)
    
    # Count violations
    tp = ((y_test == 1) & (ensemble_pred == 1)).sum()
    fn = ((y_test == 1) & (ensemble_pred == 0)).sum()
    fp = ((y_test == 0) & (ensemble_pred == 1)).sum()
    tn = ((y_test == 0) & (ensemble_pred == 0)).sum()
    
    print(f"  Accuracy:  {acc:.4f}")
    print(f"  Precision: {prec:.4f}")
    print(f"  Recall:    {rec:.4f}")
    print(f"  F1-Score:  {f1:.4f}")
    print(f"  ROC-AUC:   {roc:.4f}")
    print(f"  Confusion: TP={tp}, FN={fn}, FP={fp}, TN={tn}")
    print(f"  Missed violations: {fn}/{tp+fn}")
    
    fold_results.append({
        'fold': fold_idx,
        'accuracy': acc,
        'precision': prec,
        'recall': rec,
        'f1': f1,
        'roc_auc': roc,
        'tp': tp,
        'fn': fn,
        'fp': fp,
        'tn': tn
    })

# Calculate overall statistics
print("\n" + "=" * 80)
print("ENSEMBLE CROSS-VALIDATION RESULTS")
print("=" * 80)

accuracies = [r['accuracy'] for r in fold_results]
precisions = [r['precision'] for r in fold_results]
recalls = [r['recall'] for r in fold_results]
f1s = [r['f1'] for r in fold_results]
rocs = [r['roc_auc'] for r in fold_results]

print(f"\nAccuracy:  {np.mean(accuracies):.4f} ± {np.std(accuracies):.4f}")
print(f"Precision: {np.mean(precisions):.4f} ± {np.std(precisions):.4f}")
print(f"Recall:    {np.mean(recalls):.4f} ± {np.std(recalls):.4f}")
print(f"F1-Score:  {np.mean(f1s):.4f} ± {np.std(f1s):.4f}")
print(f"ROC-AUC:   {np.mean(rocs):.4f} ± {np.std(rocs):.4f}")

total_violations = sum(r['tp'] + r['fn'] for r in fold_results)
total_missed = sum(r['fn'] for r in fold_results)
print(f"\nTotal violations across all folds: {total_violations}")
print(f"Total missed violations: {total_missed}")
print(f"Overall recall: {(total_violations - total_missed) / total_violations:.4f}")

print("\n" + "=" * 80)
print("COMPARISON WITH INDIVIDUAL MODELS")
print("=" * 80)

print("\nRecall Comparison (from CV results):")
print(f"  Logistic Regression: 0.975 ± 0.011")
print(f"  SVM:                 0.956 ± 0.012")
print(f"  Random Forest:       0.928 ± 0.014")
print(f"  Ensemble (Majority): {np.mean(recalls):.3f} ± {np.std(recalls):.3f}")

if np.mean(recalls) > 0.975:
    print("\n✓ Ensemble achieves higher recall than best individual model!")
elif np.mean(recalls) > 0.956:
    print("\n✓ Ensemble achieves recall between LR and SVM")
else:
    print("\n⚠ Ensemble recall is lower than expected")

# Save results
import json
results = {
    'accuracy_mean': float(np.mean(accuracies)),
    'accuracy_std': float(np.std(accuracies)),
    'precision_mean': float(np.mean(precisions)),
    'precision_std': float(np.std(precisions)),
    'recall_mean': float(np.mean(recalls)),
    'recall_std': float(np.std(recalls)),
    'f1_mean': float(np.mean(f1s)),
    'f1_std': float(np.std(f1s)),
    'roc_auc_mean': float(np.mean(rocs)),
    'roc_auc_std': float(np.std(rocs)),
    'fold_results': fold_results
}

output_path = os.path.join(OUTPUT_DIR, 'ensemble_cv_results.json')
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\n✓ Results saved to: {output_path}")
print("\n" + "=" * 80)
