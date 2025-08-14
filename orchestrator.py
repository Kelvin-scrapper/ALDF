#!/usr/bin/env python3
"""
ALDF Data Orchestrator
This script coordinates the end-to-end process:
1.  Downloads the latest "Not in Labour Force" (NILF) data file from the ABS website.
2.  Processes the downloaded file to generate a structured Excel output.
"""

import sys
import os

# Ensure that the necessary modules can be imported.
# This assumes main.py and map.py are in the same directory as orchestrator.py.
try:
    from main import ALDFCollector
    from map import improved_value_mapping
except ImportError as e:
    print(f"Error: Could not import required modules from 'main.py' or 'map.py'.")
    print("Please ensure 'orchestrator.py', 'main.py', and 'map.py' are in the same directory.")
    print(f"Details: {e}")
    sys.exit(1)

def run_orchestration():
    """
    Orchestrates the two-step process:
    1. Download the ALDF data using main.py.
    2. Process the downloaded data and create the output file using map.py.
    
    Returns:
        bool: True if the entire process completes successfully, False otherwise.
    """
    print("==================================================")
    print("===   ALDF Data Orchestration Process Started  ===")
    print("==================================================")
    
    # --- Step 1: Download the raw data file ---
    print("\n>>> STEP 1: DOWNLOADING LATEST ALDF DATA (NM1)...")
    
    collector = None
    download_success = False
    try:
        # The ALDFCollector class handles its own setup, logging, and cleanup.
        collector = ALDFCollector()
        download_success = collector.collect_data()
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred during the download phase: {e}")
        print("The process may have failed to initialize the web driver.")
        print("Please ensure Google Chrome is installed.")
        # Ensure cleanup is attempted even if the main process fails
        if collector:
            collector.cleanup()
        return False

    if not download_success:
        print("\n[FAILED] Step 1: Data download failed. Check 'aldf_collector.log' for details.")
        print("Orchestration stopped.")
        return False
    
    print("\n[SUCCESS] Step 1: Data download completed.")
    
    # --- Step 2: Process the downloaded file and generate output ---
    print("\n>>> STEP 2: MAPPING DATA AND GENERATING 'ALDF OUTPUT.xlsx'...")
    
    processing_success = False
    try:
        # The improved_value_mapping function prints its own detailed progress.
        processing_success = improved_value_mapping()
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred during the data mapping phase: {e}")
        return False

    if not processing_success:
        print("\n[FAILED] Step 2: Data processing failed. Check the console output above for details.")
        print("Orchestration stopped.")
        return False

    print("\n[SUCCESS] Step 2: Data processing and file generation completed.")
    
    print("\n===================================================")
    print("=== Orchestration Process Finished Successfully ===")
    print("===================================================")
    
    return True

if __name__ == "__main__":
    # Note: This script requires an internet connection and Google Chrome to be installed.
    # The Selenium WebDriver will be downloaded and managed automatically.
    # The process uses a headless browser, so no Chrome window will be visible.
    
    is_successful = run_orchestration()
    
    if is_successful:
        final_output_file = "ALDF OUTPUT.xlsx"
        print(f"\nFinal output file '{final_output_file}' is available in the project directory.")
        sys.exit(0)  # Exit with success code
    else:
        print("\nOrchestration failed. Please review the logs and console output for errors.")
        sys.exit(1)  # Exit with error code