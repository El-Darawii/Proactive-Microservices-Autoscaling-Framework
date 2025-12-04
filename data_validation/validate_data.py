#!/usr/bin/env python3
"""
Data Validator - Comprehensive validation for microservice metrics
Detects duplicates, measures variance, computes similarity, and validates ML-readiness
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime
from collections import Counter
import hashlib
from scipy.spatial.distance import cosine
from scipy.stats import pearsonr, entropy
from sklearn.preprocessing import StandardScaler


class MetricsValidator:
    """Validates collected metrics data for ML training readiness"""
    
    def __init__(self, logs_dir: str = "logs"):
        self.logs_dir = Path(logs_dir)
        self.sessions = []
        self.dataframes = {}
        self.validation_results = {}
        
    def load_sessions(self) -> List[Path]:
        """Load all session files from logs directory"""
        session_files = sorted(self.logs_dir.glob("session_*.jsonl"))
        
        if not session_files:
            raise ValueError(f"No session files found in {self.logs_dir}")
        
        print(f"\n{'='*80}")
        print(f"📂 LOADING SESSIONS")
        print(f"{'='*80}")
        
        for file in session_files:
            print(f"   📄 {file.name} ({file.stat().st_size / 1024:.1f} KB)")
            
            # Load JSONL file
            metrics = []
            with open(file, 'r') as f:
                for line in f:
                    try:
                        metrics.append(json.loads(line.strip()))
                    except json.JSONDecodeError:
                        continue
            
            if metrics:
                df = pd.DataFrame(metrics)
                self.dataframes[file.name] = df
                self.sessions.append(file.name)
                print(f"      ✓ Loaded {len(df)} records")
            else:
                print(f"      ⚠️  Empty or invalid file")
        
        print(f"\n✅ Loaded {len(self.sessions)} sessions with {sum(len(df) for df in self.dataframes.values())} total records\n")
        return session_files
    
    def detect_duplicates(self) -> Dict:
        """Detect duplicate records within and across sessions"""
        print(f"{'='*80}")
        print(f"🔍 DUPLICATE DETECTION")
        print(f"{'='*80}\n")
        
        results = {
            'within_session': {},
            'across_sessions': {},
            'exact_duplicates': 0,
            'near_duplicates': 0
        }
        
        # Check duplicates within each session
        for session_name, df in self.dataframes.items():
            # Create hash of relevant columns (exclude timestamp)
            feature_cols = [col for col in df.columns if col not in ['timestamp']]
            df['record_hash'] = df[feature_cols].apply(
                lambda row: hashlib.md5(str(row.values).encode()).hexdigest(), 
                axis=1
            )
            
            duplicates = df['record_hash'].duplicated().sum()
            dup_percentage = (duplicates / len(df)) * 100
            
            results['within_session'][session_name] = {
                'count': int(duplicates),
                'percentage': float(dup_percentage),
                'total_records': len(df)
            }
            
            print(f"📊 {session_name}")
            print(f"   Total records: {len(df)}")
            print(f"   Duplicates: {duplicates} ({dup_percentage:.2f}%)")
            
            if dup_percentage > 10:
                print(f"   ⚠️  WARNING: High duplicate rate (>10%)")
            elif dup_percentage > 0:
                print(f"   ℹ️  Minor duplicates detected")
            else:
                print(f"   ✅ No duplicates found")
            print()
        
        # Check duplicates across sessions
        if len(self.sessions) > 1:
            print("🔄 Cross-session duplicate analysis...")
            all_hashes = {}
            for session_name, df in self.dataframes.items():
                all_hashes[session_name] = set(df['record_hash'].values)
            
            # Compare each pair
            for i, session1 in enumerate(self.sessions):
                for session2 in self.sessions[i+1:]:
                    common = all_hashes[session1] & all_hashes[session2]
                    if common:
                        overlap_pct = (len(common) / min(len(all_hashes[session1]), len(all_hashes[session2]))) * 100
                        results['across_sessions'][f"{session1} ↔ {session2}"] = {
                            'common_records': len(common),
                            'overlap_percentage': float(overlap_pct)
                        }
                        print(f"   {session1} ↔ {session2}: {len(common)} common records ({overlap_pct:.1f}%)")
            
            if not results['across_sessions']:
                print("   ✅ No cross-session duplicates detected\n")
        
        # Summary
        total_dups = sum(r['count'] for r in results['within_session'].values())
        results['exact_duplicates'] = total_dups
        
        print(f"📋 DUPLICATE SUMMARY:")
        print(f"   Exact duplicates: {total_dups}")
        print(f"   Sessions with duplicates: {sum(1 for r in results['within_session'].values() if r['count'] > 0)}/{len(self.sessions)}")
        
        self.validation_results['duplicates'] = results
        return results
    
    def measure_variance(self) -> Dict:
        """Measure statistical variance within and across sessions"""
        print(f"\n{'='*80}")
        print(f"📊 VARIANCE ANALYSIS")
        print(f"{'='*80}\n")
        
        results = {
            'within_session': {},
            'across_sessions': {},
            'feature_variance': {}
        }
        
        # Numeric columns only
        numeric_cols = ['rps', 'latency_p50_ms', 'latency_p95_ms', 'latency_p99_ms', 
                       'latency_mean_ms', 'error_rate', 'success_rate']
        
        # Variance within each session
        for session_name, df in self.dataframes.items():
            session_variance = {}
            for col in numeric_cols:
                if col in df.columns:
                    variance = df[col].var()
                    std_dev = df[col].std()
                    mean = df[col].mean()
                    cv = (std_dev / mean * 100) if mean > 0 else 0  # Coefficient of variation
                    
                    session_variance[col] = {
                        'variance': float(variance),
                        'std_dev': float(std_dev),
                        'mean': float(mean),
                        'cv_percent': float(cv)
                    }
            
            results['within_session'][session_name] = session_variance
            
            print(f"📊 {session_name}")
            print(f"{'   Metric':<30} {'Mean':>10} {'StdDev':>10} {'CV%':>8}")
            print(f"   {'-'*60}")
            for col in numeric_cols:
                if col in session_variance:
                    v = session_variance[col]
                    print(f"   {col:<30} {v['mean']:>10.2f} {v['std_dev']:>10.2f} {v['cv_percent']:>7.1f}%")
            print()
        
        # Variance across sessions (compare distributions)
        if len(self.sessions) > 1:
            print("🔄 Cross-session variance comparison...")
            for col in numeric_cols:
                session_means = []
                session_stds = []
                
                for session_name in self.sessions:
                    df = self.dataframes[session_name]
                    if col in df.columns:
                        session_means.append(df[col].mean())
                        session_stds.append(df[col].std())
                
                if session_means:
                    mean_variance = np.var(session_means)
                    std_variance = np.var(session_stds)
                    
                    results['feature_variance'][col] = {
                        'mean_variance_across_sessions': float(mean_variance),
                        'std_variance_across_sessions': float(std_variance),
                        'session_means': [float(x) for x in session_means],
                        'session_stds': [float(x) for x in session_stds]
                    }
                    
                    print(f"   {col}: mean_var={mean_variance:.2f}, std_var={std_variance:.2f}")
            print()
        
        # Check for low variance (potential issue)
        print("⚠️  LOW VARIANCE WARNINGS:")
        warnings = []
        for session_name, variance_data in results['within_session'].items():
            for col, stats in variance_data.items():
                if stats['cv_percent'] < 5 and stats['mean'] > 0:  # Less than 5% variation
                    warnings.append(f"   {session_name} - {col}: Very low variance (CV={stats['cv_percent']:.1f}%)")
        
        if warnings:
            for w in warnings:
                print(w)
        else:
            print("   ✅ All metrics show healthy variance\n")
        
        self.validation_results['variance'] = results
        return results
    
    def compute_similarity(self) -> Dict:
        """Compute similarity metrics between sessions"""
        print(f"\n{'='*80}")
        print(f"🔗 SIMILARITY ANALYSIS")
        print(f"{'='*80}\n")
        
        if len(self.sessions) < 2:
            print("⚠️  Need at least 2 sessions for similarity analysis\n")
            return {}
        
        results = {
            'pairwise_similarity': {},
            'correlation_matrix': {},
            'cosine_similarity': {}
        }
        
        # Prepare feature vectors for each session
        feature_cols = ['rps', 'latency_p50_ms', 'latency_p95_ms', 'latency_p99_ms', 
                       'latency_mean_ms', 'error_rate']
        
        session_vectors = {}
        for session_name, df in self.dataframes.items():
            # Aggregate metrics per service
            agg_dict = {col: 'mean' for col in feature_cols if col in df.columns}
            if agg_dict:
                service_means = df.groupby('service')[list(agg_dict.keys())].mean()
                # Flatten to single vector
                session_vectors[session_name] = service_means.values.flatten()
        
        # Compute pairwise similarities
        print("📊 PAIRWISE SIMILARITY MATRIX")
        print(f"{'Session Pair':<50} {'Cosine':>10} {'Pearson':>10} {'Status':>12}")
        print(f"{'-'*85}")
        
        for i, session1 in enumerate(self.sessions):
            for session2 in self.sessions[i+1:]:
                if session1 in session_vectors and session2 in session_vectors:
                    vec1 = session_vectors[session1]
                    vec2 = session_vectors[session2]
                    
                    # Ensure same length
                    min_len = min(len(vec1), len(vec2))
                    vec1 = vec1[:min_len]
                    vec2 = vec2[:min_len]
                    
                    # Cosine similarity (1 = identical, 0 = orthogonal, -1 = opposite)
                    cosine_sim = 1 - cosine(vec1, vec2) if len(vec1) > 0 else 0
                    
                    # Pearson correlation
                    if len(vec1) > 1 and np.std(vec1) > 0 and np.std(vec2) > 0:
                        pearson_corr, _ = pearsonr(vec1, vec2)
                    else:
                        pearson_corr = 0
                    
                    pair_key = f"{session1} ↔ {session2}"
                    results['pairwise_similarity'][pair_key] = {
                        'cosine_similarity': float(cosine_sim),
                        'pearson_correlation': float(pearson_corr)
                    }
                    
                    # Status assessment
                    if cosine_sim > 0.98:
                        status = "⚠️ TOO SIMILAR"
                    elif cosine_sim < 0.70:
                        status = "✅ DIVERSE"
                    else:
                        status = "✓ GOOD"
                    
                    print(f"{pair_key:<50} {cosine_sim:>10.4f} {pearson_corr:>10.4f} {status:>12}")
        
        print()
        
        # Overall similarity assessment
        avg_cosine = np.mean([v['cosine_similarity'] for v in results['pairwise_similarity'].values()])
        avg_pearson = np.mean([v['pearson_correlation'] for v in results['pairwise_similarity'].values()])
        
        print(f"📋 SIMILARITY SUMMARY:")
        print(f"   Average cosine similarity: {avg_cosine:.4f}")
        print(f"   Average Pearson correlation: {avg_pearson:.4f}")
        
        if avg_cosine > 0.95:
            print(f"   ⚠️  WARNING: Sessions are very similar (may lack diversity)")
        elif avg_cosine < 0.75:
            print(f"   ✅ EXCELLENT: Sessions show good diversity")
        else:
            print(f"   ✓ GOOD: Reasonable diversity between sessions")
        
        results['avg_cosine_similarity'] = float(avg_cosine)
        results['avg_pearson_correlation'] = float(avg_pearson)
        
        self.validation_results['similarity'] = results
        return results
    
    def compute_entropy(self) -> Dict:
        """Compute entropy to measure data diversity"""
        print(f"\n{'='*80}")
        print(f"🎲 ENTROPY ANALYSIS (Data Diversity)")
        print(f"{'='*80}\n")
        
        results = {}
        
        for session_name, df in self.dataframes.items():
            session_entropy = {}
            
            # Compute entropy for each numeric feature
            numeric_cols = ['rps', 'latency_p50_ms', 'latency_p95_ms', 'error_rate']
            
            for col in numeric_cols:
                if col in df.columns and len(df[col].dropna()) > 0:
                    # Bin the data into 20 bins for entropy calculation
                    counts, _ = np.histogram(df[col].dropna(), bins=20)
                    # Remove zero counts
                    counts = counts[counts > 0]
                    # Calculate entropy
                    probabilities = counts / counts.sum()
                    ent = entropy(probabilities)
                    
                    session_entropy[col] = float(ent)
            
            results[session_name] = session_entropy
            
            print(f"📊 {session_name}")
            for col, ent in session_entropy.items():
                status = "✅ High" if ent > 2.0 else "⚠️ Low" if ent < 1.0 else "✓ Good"
                print(f"   {col:<25} {ent:>6.3f} {status}")
            print()
        
        print("📋 ENTROPY INTERPRETATION:")
        print("   High entropy (>2.0) = Diverse, varied data ✅")
        print("   Medium entropy (1-2) = Moderate diversity ✓")
        print("   Low entropy (<1.0) = Limited diversity ⚠️\n")
        
        self.validation_results['entropy'] = results
        return results
    
    def detect_anomalies(self) -> Dict:
        """Detect anomalous data points using statistical methods"""
        print(f"\n{'='*80}")
        print(f"⚡ ANOMALY DETECTION")
        print(f"{'='*80}\n")
        
        results = {}
        
        for session_name, df in self.dataframes.items():
            anomalies = {}
            numeric_cols = ['rps', 'latency_p50_ms', 'latency_p95_ms', 'latency_p99_ms']
            
            for col in numeric_cols:
                if col in df.columns:
                    # Use IQR method for outlier detection
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    
                    lower_bound = Q1 - 3 * IQR
                    upper_bound = Q3 + 3 * IQR
                    
                    outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
                    
                    if len(outliers) > 0:
                        anomalies[col] = {
                            'count': len(outliers),
                            'percentage': float((len(outliers) / len(df)) * 100),
                            'lower_bound': float(lower_bound),
                            'upper_bound': float(upper_bound)
                        }
            
            results[session_name] = anomalies
            
            if anomalies:
                print(f"⚠️  {session_name}")
                for col, info in anomalies.items():
                    print(f"   {col}: {info['count']} outliers ({info['percentage']:.2f}%)")
                    print(f"      Valid range: [{info['lower_bound']:.2f}, {info['upper_bound']:.2f}]")
            else:
                print(f"✅ {session_name}: No significant anomalies detected")
            print()
        
        self.validation_results['anomalies'] = results
        return results
    
    def generate_report(self, output_file: str = None) -> Dict:
        """Generate comprehensive validation report"""
        print(f"\n{'='*80}")
        print(f"📄 FINAL VALIDATION REPORT")
        print(f"{'='*80}\n")
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'sessions_analyzed': len(self.sessions),
            'total_records': sum(len(df) for df in self.dataframes.values()),
            'validation_results': self.validation_results,
            'ml_readiness_score': self._calculate_ml_readiness()
        }
        
        # Print ML readiness assessment
        score = report['ml_readiness_score']
        print(f"🎯 ML READINESS SCORE: {score['overall_score']:.1f}/100")
        print(f"\n   Component Scores:")
        print(f"   - Data Quality:     {score['data_quality']:.1f}/100 {self._score_emoji(score['data_quality'])}")
        print(f"   - Diversity:        {score['diversity']:.1f}/100 {self._score_emoji(score['diversity'])}")
        print(f"   - Variance:         {score['variance']:.1f}/100 {self._score_emoji(score['variance'])}")
        print(f"   - Uniqueness:       {score['uniqueness']:.1f}/100 {self._score_emoji(score['uniqueness'])}")
        
        print(f"\n   Overall Assessment: {score['assessment']}")
        print(f"\n   Recommendations:")
        for rec in score['recommendations']:
            print(f"   - {rec}")
        
        # Save report to file
        if output_file:
            output_path = Path(output_file)
            with open(output_path, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"\n💾 Report saved to: {output_path}")
        
        print(f"\n{'='*80}\n")
        return report
    
    def _calculate_ml_readiness(self) -> Dict:
        """Calculate overall ML readiness score"""
        scores = {}
        
        # 1. Data Quality Score (based on duplicates and anomalies)
        dup_results = self.validation_results.get('duplicates', {})
        within_session = dup_results.get('within_session', {})
        avg_dup_pct = np.mean([s['percentage'] for s in within_session.values()]) if within_session else 0
        quality_score = max(0, 100 - (avg_dup_pct * 5))  # Penalize duplicates
        scores['data_quality'] = quality_score
        
        # 2. Diversity Score (based on similarity)
        sim_results = self.validation_results.get('similarity', {})
        avg_cosine = sim_results.get('avg_cosine_similarity', 0.85)
        diversity_score = max(0, 100 - ((avg_cosine - 0.5) * 200))  # Prefer lower similarity
        scores['diversity'] = diversity_score
        
        # 3. Variance Score (based on coefficient of variation)
        var_results = self.validation_results.get('variance', {})
        within_session_var = var_results.get('within_session', {})
        cv_values = []
        for session_data in within_session_var.values():
            for metric_data in session_data.values():
                cv_values.append(metric_data['cv_percent'])
        avg_cv = np.mean(cv_values) if cv_values else 0
        variance_score = min(100, avg_cv * 2)  # Higher variance is better, cap at 100
        scores['variance'] = variance_score
        
        # 4. Uniqueness Score (inverse of duplication)
        exact_dups = dup_results.get('exact_duplicates', 0)
        total_records = sum(len(df) for df in self.dataframes.values())
        uniqueness_pct = ((total_records - exact_dups) / total_records * 100) if total_records > 0 else 100
        scores['uniqueness'] = uniqueness_pct
        
        # Overall score (weighted average)
        overall = (
            scores['data_quality'] * 0.3 +
            scores['diversity'] * 0.25 +
            scores['variance'] * 0.25 +
            scores['uniqueness'] * 0.2
        )
        scores['overall_score'] = overall
        
        # Assessment
        if overall >= 85:
            assessment = "✅ EXCELLENT - Ready for ML training"
        elif overall >= 70:
            assessment = "✓ GOOD - Suitable for ML training"
        elif overall >= 50:
            assessment = "⚠️ FAIR - May need more data or diversity"
        else:
            assessment = "❌ POOR - Significant improvements needed"
        
        scores['assessment'] = assessment
        
        # Recommendations
        recommendations = []
        if scores['data_quality'] < 80:
            recommendations.append("Investigate and reduce duplicate records")
        if scores['diversity'] < 70:
            recommendations.append("Run sessions with different load patterns to increase diversity")
        if scores['variance'] < 60:
            recommendations.append("Increase load duration or vary load intensity")
        if scores['uniqueness'] < 90:
            recommendations.append("Review data collection process for duplicate capture")
        if not recommendations:
            recommendations.append("Data quality is excellent - proceed with ML training")
        
        scores['recommendations'] = recommendations
        
        return scores
    
    def _score_emoji(self, score: float) -> str:
        """Get emoji for score"""
        if score >= 85:
            return "✅"
        elif score >= 70:
            return "✓"
        elif score >= 50:
            return "⚠️"
        else:
            return "❌"
    
    def run_full_validation(self, output_report: str = None):
        """Run complete validation pipeline"""
        print(f"\n{'#'*80}")
        print(f"# DATA VALIDATION PIPELINE")
        print(f"# {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'#'*80}\n")
        
        # Load sessions
        self.load_sessions()
        
        # Run all validation checks
        self.detect_duplicates()
        self.measure_variance()
        self.compute_similarity()
        self.compute_entropy()
        self.detect_anomalies()
        
        # Generate final report
        report = self.generate_report(output_report)
        
        return report


def main():
    """CLI interface for data validator"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Validate microservice metrics data for ML training'
    )
    parser.add_argument(
        '--logs-dir',
        type=str,
        default='logs',
        help='Directory containing session logs (default: logs/)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='validation_report.json',
        help='Output file for validation report (default: validation_report.json)'
    )
    
    args = parser.parse_args()
    
    validator = MetricsValidator(logs_dir=args.logs_dir)
    
    try:
        validator.run_full_validation(output_report=args.output)
    except Exception as e:
        print(f"\n❌ Validation failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
