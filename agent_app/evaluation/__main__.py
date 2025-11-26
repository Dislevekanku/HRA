"""
CLI entry point for evaluation runner.
Allows running: python -m agent_app.evaluation --config path/to/config.yaml
"""
import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent_app.evaluation.eval_runner import run_evaluation_from_config


def main():
    """CLI entry point for evaluation."""
    parser = argparse.ArgumentParser(
        description="Run agent evaluation suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m agent_app.evaluation --config eval_configs/baseline.yaml
  python -m agent_app.evaluation --config eval_configs/production.yaml --save-results
  python -m agent_app.evaluation --config eval_configs/baseline.yaml --output results.json
        """
    )
    
    parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Path to evaluation config YAML file"
    )
    
    parser.add_argument(
        "--save-results",
        action="store_true",
        help="Save results to Supabase database"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Path to output JSON file for results"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without actually calling agents (for testing config)"
    )
    
    args = parser.parse_args()
    
    # Run evaluation
    try:
        results = run_evaluation_from_config(
            config_path=args.config,
            save_results=args.save_results,
            output_path=args.output,
            dry_run=args.dry_run
        )
        
        if results:
            print("\n[OK] Evaluation completed successfully")
            sys.exit(0)
        else:
            print("\n[ERROR] Evaluation failed")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n[ERROR] Evaluation error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

