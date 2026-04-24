"""
Generate confusion matrix visualizations for the paper.
Creates a figure with 4 subfigures showing confusion matrices for:
- Logistic Regression
- SVM
- Random Forest
- Ensemble (Majority Vote)
"""

import os
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

# Set style for publication-quality figures
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.size'] = 9
plt.rcParams['axes.labelsize'] = 9
plt.rcParams['axes.titlesize'] = 10
plt.rcParams['xtick.labelsize'] = 8
plt.rcParams['ytick.labelsize'] = 8
plt.rcParams['legend.fontsize'] = 8

# Load results
OUTPUT_DIR = os.path.dirname(__file__)
results_path = os.path.join(OUTPUT_DIR, '../ML-Models/gke/results_mixed_onehot.json')
additional_results_path = os.path.join(OUTPUT_DIR, '../ML-Models/gke/results_additional_models.json')
ensemble_results_path = os.path.join(OUTPUT_DIR, '../ML-Models/gke/ensemble_results.json')

# Load individual model results
with open(results_path, 'r') as f:
    results = json.load(f)

with open(additional_results_path, 'r') as f:
    additional_results = json.load(f)
    results.update(additional_results)

# Load ensemble results
with open(ensemble_results_path, 'r') as f:
    ensemble_results = json.load(f)

# Extract confusion matrices
models_data = {
    'Logistic Regression': {
        'tn': results['LogisticRegression']['tn'],
        'fp': results['LogisticRegression']['fp'],
        'fn': results['LogisticRegression']['fn'],
        'tp': results['LogisticRegression']['tp'],
        'recall': results['LogisticRegression']['recall_1'],
        'precision': results['LogisticRegression']['precision_1']
    },
    'SVM': {
        'tn': results['SVM']['tn'],
        'fp': results['SVM']['fp'],
        'fn': results['SVM']['fn'],
        'tp': results['SVM']['tp'],
        'recall': results['SVM']['recall_1'],
        'precision': results['SVM']['precision_1']
    },
    'Random Forest': {
        'tn': results['RandomForest']['tn'],
        'fp': results['RandomForest']['fp'],
        'fn': results['RandomForest']['fn'],
        'tp': results['RandomForest']['tp'],
        'recall': results['RandomForest']['recall_1'],
        'precision': results['RandomForest']['precision_1']
    },
    'Ensemble': {
        'tn': ensemble_results['tn'],
        'fp': ensemble_results['fp'],
        'fn': ensemble_results['fn'],
        'tp': ensemble_results['tp'],
        'recall': ensemble_results['recall_1'],
        'precision': ensemble_results['precision_1']
    }
}

# Create figure with 2x2 subfigures
fig = plt.figure(figsize=(7, 6))
gs = GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.3)

model_names = ['Logistic Regression', 'SVM', 'Random Forest', 'Ensemble']
positions = [(0, 0), (0, 1), (1, 0), (1, 1)]

for idx, (model_name, pos) in enumerate(zip(model_names, positions)):
    ax = fig.add_subplot(gs[pos[0], pos[1]])
    
    data = models_data[model_name]
    cm = np.array([[data['tn'], data['fp']], 
                   [data['fn'], data['tp']]])
    
    # Normalize for better visualization
    cm_normalized = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
    
    # Create heatmap manually
    im = ax.imshow(cm, cmap='Blues', aspect='auto', vmin=0, vmax=cm.max())
    
    # Add text annotations
    for i in range(2):
        for j in range(2):
            # Main count
            text = ax.text(j, i, str(cm[i, j]),
                          ha="center", va="center", color="black", 
                          fontsize=11, weight='bold')
            # Percentage
            text = ax.text(j, i + 0.3, f'({cm_normalized[i, j]:.1%})',
                          ha="center", va="center", color="gray", fontsize=7)
    
    # Set ticks and labels
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(['No Viol.', 'Violation'])
    ax.set_yticklabels(['No Viol.', 'Violation'])
    
    # Title with metrics
    title = f'{model_name}\nRec={data["recall"]:.3f}, Prec={data["precision"]:.3f}'
    ax.set_title(title, fontsize=9, weight='bold')
    ax.set_xlabel('Predicted', fontsize=9)
    ax.set_ylabel('Actual', fontsize=9)

# Add overall title
fig.suptitle('Confusion Matrices: Individual Models vs Ensemble (Test Set)', 
             fontsize=11, weight='bold', y=0.98)

# Save figure
output_path = os.path.join(OUTPUT_DIR, 'confusion-matrices.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"✓ Saved confusion matrices to: {output_path}")

# Also create a version with error analysis
fig2, axes = plt.subplots(1, 3, figsize=(7.5, 2.5))
fig2.subplots_adjust(wspace=0.4)

# Calculate error overlaps
lr_errors = set()
svm_errors = set()
rf_errors = set()

# For demonstration, we'll show the concept
# In reality, you'd need the actual test indices

metrics = ['False Negatives\n(Missed Violations)', 
           'False Positives\n(Unnecessary Scale-ups)',
           'Recall']

lr_fn = models_data['Logistic Regression']['fn']
svm_fn = models_data['SVM']['fn']
rf_fn = models_data['Random Forest']['fn']
ens_fn = models_data['Ensemble']['fn']

lr_fp = models_data['Logistic Regression']['fp']
svm_fp = models_data['SVM']['fp']
rf_fp = models_data['Random Forest']['fp']
ens_fp = models_data['Ensemble']['fp']

lr_rec = models_data['Logistic Regression']['recall']
svm_rec = models_data['SVM']['recall']
rf_rec = models_data['Random Forest']['recall']
ens_rec = models_data['Ensemble']['recall']

# Plot 1: False Negatives
ax = axes[0]
models = ['LR', 'SVM', 'RF', 'Ens']
fn_values = [lr_fn, svm_fn, rf_fn, ens_fn]
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
bars = ax.bar(models, fn_values, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
ax.set_ylabel('Count', fontsize=9)
ax.set_title('False Negatives\n(Missed Violations)', fontsize=9, weight='bold')
ax.set_ylim(0, max(fn_values) * 1.2)
for bar, val in zip(bars, fn_values):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
            f'{int(val)}', ha='center', va='bottom', fontsize=9, weight='bold')
ax.grid(axis='y', alpha=0.3, linestyle='--')

# Plot 2: False Positives
ax = axes[1]
fp_values = [lr_fp, svm_fp, rf_fp, ens_fp]
bars = ax.bar(models, fp_values, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
ax.set_ylabel('Count', fontsize=9)
ax.set_title('False Positives\n(Unnecessary Scale-ups)', fontsize=9, weight='bold')
ax.set_ylim(0, max(fp_values) * 1.2)
for bar, val in zip(bars, fp_values):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height + 5,
            f'{int(val)}', ha='center', va='bottom', fontsize=9, weight='bold')
ax.grid(axis='y', alpha=0.3, linestyle='--')

# Plot 3: Recall
ax = axes[2]
rec_values = [lr_rec, svm_rec, rf_rec, ens_rec]
bars = ax.bar(models, rec_values, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
ax.set_ylabel('Recall', fontsize=9)
ax.set_title('Recall\n(Higher is Better)', fontsize=9, weight='bold')
ax.set_ylim(0.85, 1.0)
for bar, val in zip(bars, rec_values):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height + 0.002,
            f'{val:.3f}', ha='center', va='bottom', fontsize=8, weight='bold')
ax.axhline(y=0.95, color='red', linestyle='--', linewidth=1, alpha=0.5, label='95% threshold')
ax.grid(axis='y', alpha=0.3, linestyle='--')
ax.legend(fontsize=7, loc='lower right')

fig2.suptitle('Error Analysis: Individual Models vs Ensemble', 
              fontsize=11, weight='bold')

output_path2 = os.path.join(OUTPUT_DIR, 'error-analysis.png')
plt.savefig(output_path2, dpi=300, bbox_inches='tight')
print(f"✓ Saved error analysis to: {output_path2}")

plt.close('all')
print("\n✓ All figures generated successfully!")

