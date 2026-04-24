"""
5-Fold Cross-Validation for SVM on GKE Mixed Dataset
"""

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import cross_val_score, StratifiedKFold, cross_validate
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings('ignore')

OUTPUT_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(OUTPUT_DIR, "gke_mixed_dataset.csv")

print("=" * 80)
print("SVM 5-FOLD CROSS-VALIDATION")
print("=" * 80)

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

# Create SVM pipeline with scaling
svm_pipeline = Pipeline([
    ('scaler', StandardScaler()),
    ('svm', SVC(kernel='rbf', class_weight='balanced', probability=True, random_state=42))
])

# 5-fold cross-validation
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

print("\n" + "-" * 80)
print("Running 5-Fold Cross-Validation...")
print("-" * 80)

# Define scoring metrics
scoring = {
    'accuracy': 'accuracy',
    'precision': 'precision',
    'recall': 'recall',
    'f1': 'f1',
    'roc_auc': 'roc_auc'
}

# Perform cross-validation
cv_results = cross_validate(svm_pipeline, X, y, cv=cv, scoring=scoring, return_train_score=False)

print("\nSVM Cross-Validation Results:")
print("-" * 80)
print(f"Accuracy:  {cv_results['test_accuracy'].mean():.4f} ± {cv_results['test_accuracy'].std():.4f}")
print(f"Precision: {cv_results['test_precision'].mean():.4f} ± {cv_results['test_precision'].std():.4f}")
print(f"Recall:    {cv_results['test_recall'].mean():.4f} ± {cv_results['test_recall'].std():.4f}")
print(f"F1-Score:  {cv_results['test_f1'].mean():.4f} ± {cv_results['test_f1'].std():.4f}")
print(f"ROC-AUC:   {cv_results['test_roc_auc'].mean():.4f} ± {cv_results['test_roc_auc'].std():.4f}")

print("\nIndividual Fold Results:")
print("-" * 80)
print(f"{'Fold':<6} {'Accuracy':>10} {'Precision':>10} {'Recall':>10} {'F1':>10} {'ROC-AUC':>10}")
print("-" * 80)
for i in range(5):
    print(f"{i+1:<6} {cv_results['test_accuracy'][i]:>10.4f} {cv_results['test_precision'][i]:>10.4f} "
          f"{cv_results['test_recall'][i]:>10.4f} {cv_results['test_f1'][i]:>10.4f} {cv_results['test_roc_auc'][i]:>10.4f}")

print("\n" + "=" * 80)
print("CROSS-VALIDATION COMPLETE")
print("=" * 80)

# Save results
results = {
    'accuracy_mean': float(cv_results['test_accuracy'].mean()),
    'accuracy_std': float(cv_results['test_accuracy'].std()),
    'precision_mean': float(cv_results['test_precision'].mean()),
    'precision_std': float(cv_results['test_precision'].std()),
    'recall_mean': float(cv_results['test_recall'].mean()),
    'recall_std': float(cv_results['test_recall'].std()),
    'f1_mean': float(cv_results['test_f1'].mean()),
    'f1_std': float(cv_results['test_f1'].std()),
    'roc_auc_mean': float(cv_results['test_roc_auc'].mean()),
    'roc_auc_std': float(cv_results['test_roc_auc'].std())
}

import json
output_path = os.path.join(OUTPUT_DIR, 'svm_cv_results.json')
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2)

print(f"\n✓ Results saved to: {output_path}")
