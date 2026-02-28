"""Backtest models and generate performance metrics."""
import sys
from pathlib import Path
import json
from typing import Dict, List
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt

# Add API path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.config import settings
from feature_engineering import build_training_dataset
from train_models import BaselineModel


def backtest_model(
    model: BaselineModel,
    test_df: pd.DataFrame
) -> Dict:
    """
    Backtest a model on test data.
    
    Args:
        model: Trained model
        test_df: Test dataframe
    
    Returns:
        Dictionary with metrics and predictions
    """
    # Make predictions
    predictions = model.predict(test_df)
    
    # Get actuals
    if model.target == "yards":
        actuals = test_df["target_yards"].values
    else:
        actuals = test_df["target_fantasy"].values
    
    # Remove missing values
    mask = ~np.isnan(actuals)
    predictions = predictions[mask]
    actuals = actuals[mask]
    
    # Calculate metrics
    mae = mean_absolute_error(actuals, predictions)
    rmse = np.sqrt(mean_squared_error(actuals, predictions))
    r2 = r2_score(actuals, predictions)
    
    # Calculate residuals
    residuals = actuals - predictions
    
    # Calibration: bin predictions and check actual means
    n_bins = 5
    bins = np.linspace(predictions.min(), predictions.max(), n_bins + 1)
    bin_indices = np.digitize(predictions, bins)
    
    calibration = []
    for i in range(1, n_bins + 1):
        mask = bin_indices == i
        if mask.sum() > 0:
            pred_mean = predictions[mask].mean()
            actual_mean = actuals[mask].mean()
            count = mask.sum()
            calibration.append({
                "bin": i,
                "predicted_mean": float(pred_mean),
                "actual_mean": float(actual_mean),
                "count": int(count)
            })
    
    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "n_samples": len(actuals),
        "mean_prediction": float(predictions.mean()),
        "mean_actual": float(actuals.mean()),
        "std_residual": float(residuals.std()),
        "calibration": calibration,
        "predictions": predictions.tolist(),
        "actuals": actuals.tolist(),
        "residuals": residuals.tolist(),
    }


def plot_backtest_results(
    backtest_results: Dict,
    model_id: str,
    output_path: Path
):
    """
    Create visualization of backtest results.
    
    Args:
        backtest_results: Results from backtest_model
        model_id: Model identifier
        output_path: Path to save plot
    """
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle(f"Model Performance: {model_id}", fontsize=16)
    
    predictions = np.array(backtest_results["predictions"])
    actuals = np.array(backtest_results["actuals"])
    residuals = np.array(backtest_results["residuals"])
    
    # 1. Predicted vs Actual scatter
    ax = axes[0, 0]
    ax.scatter(predictions, actuals, alpha=0.5, s=10)
    ax.plot([actuals.min(), actuals.max()], [actuals.min(), actuals.max()], 'r--', lw=2)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Predicted vs Actual")
    ax.grid(True, alpha=0.3)
    
    # Add metrics text
    mae = backtest_results["mae"]
    rmse = backtest_results["rmse"]
    r2 = backtest_results["r2"]
    ax.text(
        0.05, 0.95,
        f"MAE: {mae:.2f}\nRMSE: {rmse:.2f}\nR²: {r2:.3f}",
        transform=ax.transAxes,
        verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
    )
    
    # 2. Residual plot
    ax = axes[0, 1]
    ax.scatter(predictions, residuals, alpha=0.5, s=10)
    ax.axhline(y=0, color='r', linestyle='--', lw=2)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Residual (Actual - Predicted)")
    ax.set_title("Residual Plot")
    ax.grid(True, alpha=0.3)
    
    # 3. Residual distribution
    ax = axes[1, 0]
    ax.hist(residuals, bins=30, edgecolor='black', alpha=0.7)
    ax.axvline(x=0, color='r', linestyle='--', lw=2)
    ax.set_xlabel("Residual")
    ax.set_ylabel("Frequency")
    ax.set_title("Residual Distribution")
    ax.grid(True, alpha=0.3)
    
    # 4. Calibration plot
    ax = axes[1, 1]
    calibration = backtest_results["calibration"]
    if calibration:
        pred_means = [c["predicted_mean"] for c in calibration]
        actual_means = [c["actual_mean"] for c in calibration]
        ax.scatter(pred_means, actual_means, s=100, alpha=0.7)
        ax.plot([min(pred_means), max(pred_means)], [min(pred_means), max(pred_means)], 'r--', lw=2)
        ax.set_xlabel("Predicted Mean (binned)")
        ax.set_ylabel("Actual Mean")
        ax.set_title("Calibration Plot")
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Saved plot to {output_path}")


def run_backtests(
    test_season: int = 2023,
    test_weeks: tuple = (10, 17),
    model_dir: str = "models",
    output_dir: str = "backtest_results"
):
    """
    Run backtests on all trained models.
    
    Args:
        test_season: Season to test on
        test_weeks: (min_week, max_week) tuple
        model_dir: Directory with trained models
        output_dir: Output directory for results
    """
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    model_path = Path(__file__).parent / model_dir
    output_path = Path(__file__).parent / output_dir
    output_path.mkdir(exist_ok=True)
    
    print(f"\n{'='*60}")
    print(f"Running Backtests")
    print(f"Test Season: {test_season}, Weeks: {test_weeks[0]}-{test_weeks[1]}")
    print(f"{'='*60}\n")
    
    # Find all trained models
    model_files = list(model_path.glob("*_metadata.json"))
    
    if not model_files:
        print("❌ No trained models found. Run train_models.py first.")
        return
    
    all_results = {}
    
    for meta_file in model_files:
        model_id = meta_file.stem.replace("_metadata", "")
        
        # Extract position from model_id
        position = model_id.split("_")[0]
        
        print(f"\n--- Testing {model_id} ---")
        
        # Load model
        try:
            model = BaselineModel.load(model_id, model_path)
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            continue
        
        # Build test dataset
        print("Building test dataset...")
        test_df = build_training_dataset(
            season=test_season,
            min_week=test_weeks[0],
            max_week=test_weeks[1],
            position=position,
            session=session
        )
        
        if len(test_df) < 10:
            print(f"⚠️  Insufficient test data (only {len(test_df)} samples)")
            continue
        
        print(f"✓ Built test dataset with {len(test_df)} samples")
        
        # Run backtest
        results = backtest_model(model, test_df)
        
        print(f"✓ Backtest complete:")
        print(f"  - Test MAE: {results['mae']:.2f}")
        print(f"  - Test RMSE: {results['rmse']:.2f}")
        print(f"  - Test R²: {results['r2']:.3f}")
        print(f"  - Samples: {results['n_samples']}")
        
        # Save results
        results_file = output_path / f"{model_id}_backtest.json"
        with open(results_file, 'w') as f:
            # Save without predictions/actuals/residuals (too large)
            summary = {
                k: v for k, v in results.items()
                if k not in ["predictions", "actuals", "residuals"]
            }
            json.dump(summary, f, indent=2)
        
        # Create plot
        plot_file = output_path / f"{model_id}_backtest.png"
        plot_backtest_results(results, model_id, plot_file)
        
        all_results[model_id] = results
    
    # Create summary
    summary_file = output_path / "backtest_summary.json"
    summary = {}
    for model_id, results in all_results.items():
        summary[model_id] = {
            "mae": results["mae"],
            "rmse": results["rmse"],
            "r2": results["r2"],
            "n_samples": results["n_samples"]
        }
    
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    session.close()
    
    print(f"\n{'='*60}")
    print(f"✓ Backtests complete. Results saved to {output_path}")
    print(f"{'='*60}\n")
    
    return all_results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Backtest prediction models")
    parser.add_argument("--test-season", type=int, default=2023, help="Test season year")
    parser.add_argument("--min-week", type=int, default=10, help="Minimum test week")
    parser.add_argument("--max-week", type=int, default=17, help="Maximum test week")
    parser.add_argument("--model-dir", type=str, default="models", help="Model directory")
    parser.add_argument("--output-dir", type=str, default="backtest_results", help="Output directory")
    
    args = parser.parse_args()
    
    run_backtests(
        test_season=args.test_season,
        test_weeks=(args.min_week, args.max_week),
        model_dir=args.model_dir,
        output_dir=args.output_dir
    )

