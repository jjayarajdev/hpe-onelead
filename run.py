#!/usr/bin/env python3
"""
OneLead Application Launcher

Usage:
    python run.py          # Start the Streamlit app
    python run.py --init   # Initialize database and start app
"""
import subprocess
import sys
import os
from pathlib import Path

# Change to project directory
PROJECT_DIR = Path(__file__).parent
os.chdir(PROJECT_DIR)

# Add project to path
sys.path.insert(0, str(PROJECT_DIR))


def init_database():
    """Initialize the database."""
    print("Initializing database...")
    from src.database.init_db import initialize_database
    initialize_database()
    print("Database initialized!")


def start_app():
    """Start the Streamlit application."""
    print("Starting OneLead application...")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "app/main.py",
        "--server.headless=true",
        "--browser.gatherUsageStats=false"
    ])


def main():
    """Main entry point."""
    # Check for --init flag
    if "--init" in sys.argv:
        init_database()

    # Check if database exists
    from src.database.schema import DB_PATH
    if not DB_PATH.exists():
        print("Database not found. Initializing...")
        init_database()

    start_app()


if __name__ == "__main__":
    main()
