#!/usr/bin/env python3
"""
Migration script to transition from the original implementation to the refactored one.
This script:
1. Backs up the original files
2. Renames the refactored files to replace the originals
3. Runs basic tests to verify functionality
"""
import os
import shutil
import subprocess
import sys
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def backup_file(filename):
    """Create a backup of a file with timestamp."""
    if not os.path.exists(filename):
        logger.warning(f"File {filename} does not exist, skipping backup")
        return False
    
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_name = f"{filename}.{timestamp}.bak"
    shutil.copy2(filename, backup_name)
    logger.info(f"Created backup: {backup_name}")
    return True

def run_tests():
    """Run the test script to verify functionality."""
    logger.info("Running tests...")
    try:
        result = subprocess.run(
            [sys.executable, "test_refactored.py"],
            check=True,
            capture_output=True,
            text=True
        )
        logger.info("Tests completed successfully")
        logger.info(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        logger.error("Tests failed")
        logger.error(e.stdout)
        logger.error(e.stderr)
        return False

def main():
    """Execute the migration process."""
    logger.info("Starting migration process")
    
    # 1. Backup original files
    files_to_backup = ["main.py", "api.py"]
    for file in files_to_backup:
        backup_file(file)
    
    # 2. Run tests before migration
    logger.info("Running tests before migration")
    if not run_tests():
        logger.error("Pre-migration tests failed, aborting")
        return False
    
    # 3. Rename refactored files to replace originals
    try:
        shutil.move("main_refactored.py", "main.py")
        shutil.move("api_refactored.py", "api.py")
        logger.info("Refactored files moved to replace originals")
    except Exception as e:
        logger.error(f"Error during file replacement: {e}")
        return False
    
    # 4. Run tests after migration
    logger.info("Running tests after migration")
    if not run_tests():
        logger.error("Post-migration tests failed")
        logger.warning("Consider restoring from backups")
        return False
    
    logger.info("Migration completed successfully")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)