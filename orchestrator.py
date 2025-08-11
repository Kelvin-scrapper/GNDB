"""
GNGD Data Pipeline Orchestrator

Orchestrates the complete German Natural Gas Data (GNGD) processing pipeline:
1. Downloads data from Bundesnetzagentur using main.py
2. Maps daily data to META codes using map.py
3. Maps weekly data to META codes using map2.py

This script coordinates all components and handles the full data workflow.
"""

import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime
import time


class GNGDOrchestrator:
    """
    Orchestrator for the complete GNGD data processing pipeline
    """
    
    def __init__(self, working_dir=None):
        """
        Initialize orchestrator
        
        Args:
            working_dir: Working directory path (defaults to current directory)
        """
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()
        self.downloads_dir = self.working_dir / "downloads"
        self.downloads_dir.mkdir(exist_ok=True)
        
        # Script paths
        self.main_script = self.working_dir / "main.py"
        self.map_script = self.working_dir / "map.py"
        self.map2_script = self.working_dir / "map2.py"
        
        # Results tracking
        self.results = {
            'download': {'status': 'pending', 'message': '', 'timestamp': None},
            'daily_mapping': {'status': 'pending', 'message': '', 'timestamp': None},
            'weekly_mapping': {'status': 'pending', 'message': '', 'timestamp': None}
        }
        
    def log(self, message):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def run_script(self, script_path, description):
        """
        Run a Python script and capture results
        
        Args:
            script_path: Path to the script
            description: Description for logging
            
        Returns:
            tuple: (success, stdout, stderr)
        """
        if not script_path.exists():
            self.log(f"ERROR: Script not found: {script_path}")
            return False, "", f"Script not found: {script_path}"
            
        self.log(f"Running {description}...")
        
        try:
            # Run the script using the same Python interpreter
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(self.working_dir),
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            success = result.returncode == 0
            
            if success:
                self.log(f"SUCCESS: {description} completed successfully")
            else:
                self.log(f"FAILED: {description} failed with return code {result.returncode}")
                if result.stderr:
                    self.log(f"Error: {result.stderr}")
                    
            return success, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            self.log(f"TIMEOUT: {description} timed out after 10 minutes")
            return False, "", "Script execution timed out"
            
        except Exception as e:
            self.log(f"ERROR: {description} failed with exception: {e}")
            return False, "", str(e)
    
    def check_downloaded_files(self):
        """Check what files were downloaded"""
        csv_files = list(self.downloads_dir.glob("*.csv"))
        
        file_counts = {
            'imports': len(list(self.downloads_dir.glob("*GasImports*"))),
            'exports': len(list(self.downloads_dir.glob("*GasExports*"))),
            'production': len(list(self.downloads_dir.glob("*GasProduction*"))),
            'slp': len(list(self.downloads_dir.glob("*SLP*"))),
            'rlm': len(list(self.downloads_dir.glob("*RLM*")))
        }
        
        self.log(f"Downloaded files summary:")
        for file_type, count in file_counts.items():
            self.log(f"  - {file_type}: {count} files")
            
        return file_counts, csv_files
    
    def check_output_files(self):
        """Check what output files were created"""
        meta_files = list(self.working_dir.glob("GNGD_META_*.csv"))
        
        self.log(f"Generated META files:")
        for meta_file in meta_files:
            file_size = meta_file.stat().st_size
            mod_time = datetime.fromtimestamp(meta_file.stat().st_mtime)
            self.log(f"  - {meta_file.name} ({file_size:,} bytes, {mod_time.strftime('%Y-%m-%d %H:%M:%S')})")
            
        return meta_files
    
    def run_download_phase(self):
        """Execute the download phase"""
        self.log("=== PHASE 1: DATA DOWNLOAD ===")
        
        success, stdout, stderr = self.run_script(
            self.main_script,
            "Data download from Bundesnetzagentur"
        )
        
        self.results['download'] = {
            'status': 'success' if success else 'failed',
            'message': stderr if not success else 'Download completed',
            'timestamp': datetime.now()
        }
        
        if success:
            file_counts, csv_files = self.check_downloaded_files()
            total_files = sum(file_counts.values())
            self.results['download']['files_downloaded'] = total_files
            self.results['download']['file_breakdown'] = file_counts
        
        return success
    
    def run_daily_mapping_phase(self):
        """Execute the daily data mapping phase"""
        self.log("\n=== PHASE 2: DAILY DATA MAPPING ===")
        
        success, stdout, stderr = self.run_script(
            self.map_script,
            "Daily data mapping to META codes"
        )
        
        self.results['daily_mapping'] = {
            'status': 'success' if success else 'failed',
            'message': stderr if not success else 'Daily mapping completed',
            'timestamp': datetime.now()
        }
        
        return success
    
    def run_weekly_mapping_phase(self):
        """Execute the weekly data mapping phase"""
        self.log("\n=== PHASE 3: WEEKLY DATA MAPPING ===")
        
        success, stdout, stderr = self.run_script(
            self.map2_script,
            "Weekly data mapping to META codes"
        )
        
        self.results['weekly_mapping'] = {
            'status': 'success' if success else 'failed',
            'message': stderr if not success else 'Weekly mapping completed',
            'timestamp': datetime.now()
        }
        
        return success
    
    def run_full_pipeline(self):
        """Execute the complete data pipeline"""
        start_time = datetime.now()
        self.log("=" * 60)
        self.log("GNGD DATA PIPELINE ORCHESTRATOR")
        self.log("=" * 60)
        self.log(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.log(f"Working directory: {self.working_dir}")
        self.log(f"Downloads directory: {self.downloads_dir}")
        
        # Phase 1: Download data
        download_success = self.run_download_phase()
        
        # Phase 2: Map daily data (run regardless of download success)
        daily_mapping_success = self.run_daily_mapping_phase()
        
        # Phase 3: Map weekly data (run regardless of previous phases)
        weekly_mapping_success = self.run_weekly_mapping_phase()
        
        # Final summary
        end_time = datetime.now()
        duration = end_time - start_time
        
        self.log("\n" + "=" * 60)
        self.log("PIPELINE EXECUTION SUMMARY")
        self.log("=" * 60)
        
        for phase, result in self.results.items():
            status_icon = "SUCCESS" if result['status'] == 'success' else "FAILED"
            self.log(f"{status_icon}: {phase.replace('_', ' ').title()}: {result['status']}")
            if result['message'] and result['status'] == 'failed':
                self.log(f"   Error: {result['message']}")
        
        # Check output files
        meta_files = self.check_output_files()
        
        self.log(f"\nTotal execution time: {duration}")
        self.log(f"Completed at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Return overall success status
        overall_success = all(result['status'] == 'success' for result in self.results.values())
        return overall_success
    
    def run_download_only(self):
        """Execute only the download phase"""
        self.log("GNGD DATA DOWNLOADER")
        self.log("=" * 30)
        return self.run_download_phase()
    
    def run_mapping_only(self):
        """Execute only the mapping phases"""
        self.log("GNGD DATA MAPPER")
        self.log("=" * 30)
        
        daily_success = self.run_daily_mapping_phase()
        weekly_success = self.run_weekly_mapping_phase()
        
        return daily_success and weekly_success


def main():
    """Main execution function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="GNGD Data Pipeline Orchestrator")
    parser.add_argument('--mode', choices=['full', 'download', 'mapping'], 
                       default='full', help='Execution mode (default: full)')
    parser.add_argument('--working-dir', type=str, 
                       help='Working directory (default: current directory)')
    
    args = parser.parse_args()
    
    # Initialize orchestrator
    orchestrator = GNGDOrchestrator(working_dir=args.working_dir)
    
    # Run based on mode
    if args.mode == 'full':
        success = orchestrator.run_full_pipeline()
    elif args.mode == 'download':
        success = orchestrator.run_download_only()
    elif args.mode == 'mapping':
        success = orchestrator.run_mapping_only()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()