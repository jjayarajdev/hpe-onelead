"""
Initialize the database with data from Excel files.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.schema import create_tables, DB_PATH
from src.etl.data_loader import load_all_data
from src.recommendation.engine import RecommendationEngine


def initialize_database(reset=True, generate_recommendations=True):
    """Initialize the database with all data and recommendations."""
    print(f"Database path: {DB_PATH}")
    print("=" * 50)

    # Load data from Excel files
    load_all_data(reset=reset)

    # Generate recommendations
    if generate_recommendations:
        print("\nGenerating recommendations...")
        print("-" * 40)
        engine = RecommendationEngine()
        engine.generate_all_recommendations()
        print("Recommendations generated!")

    print("=" * 50)
    print("Database initialization complete!")


if __name__ == "__main__":
    initialize_database()
