"""
GNGD Weekly Data Mapper - Complete System

Maps German weekly gas consumption data from Bundesnetzagentur to standardized META codes
Handles SLP (Standard Load Profile) and RLM (Registering Load Management) data with full column mapping

Data Source: Federal Network Agency (Bundesnetzagentur - FNA)
Dataset: GNGD (German Natural Gas Data - Weekly Consumption)
Provider: AfricaAI (as per META file)
Unit: GWh per week
Frequency: Weekly
Customer Types: SLP (smaller consumers), RLM (larger consumers)
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

class GNGDWeeklyDataMapper:
    """
    Complete GNGD Weekly Data Mapping System for Python
    
    Maps German weekly gas consumption data to standardized META codes while preserving
    all metadata and maintaining compatibility with the META file structure.
    """
    
    def __init__(self):
        """Initialize the GNGD Weekly Data Mapper with hardcoded configuration"""
        
        # HARDCODED CONFIGURATION - Complete mapping definitions
        self.config = {
            # Data source metadata
            "source": {
                "provider": "AfricaAI",  # Keep original provider as shown in META file
                "provider_code": "AfricaAI",
                "data_source": "Federal Network Agency (Bundesnetzagentur)",  # Actual data source
                "data_source_code": "FNA",
                "country": "DEU",
                "dataset": "GNGD",
                "base_url": "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung",
                "frequency": "W",  # Weekly
                "unit": "GWh per week",
                "data_type": "FLOW",
                "aggregation": "SUM",
                "seasonally_adjusted": "NSA",
                "annualized": False
            },
            
            # Column translations: German column names -> English names + codes
            "time_periods": {
                "2024": {"english": "2024", "code": "2024"},
                "2025": {"english": "2025", "code": "2025"},
                "2023": {"english": "2023", "code": "2023"},
                "Durchschnittlicher Gasverbrauch 2018-2021": {"english": "Average 2018-2021", "code": "AVG"},
                "Minimum 2018-2021": {"english": "Minimum 2018-2021", "code": "MIN"},
                "Maximum 2018-2021": {"english": "Maximum 2018-2021", "code": "MAX"}
            },
            
            # Customer type definitions
            "customer_types": {
                "SLP": {
                    "english": "Standard Load Profile",
                    "description": "Smaller gas consumers with standardized consumption profiles"
                },
                "RLM": {
                    "english": "Registering Load Management", 
                    "description": "Larger gas consumers with individual metering"
                }
            },
            
            # File definitions with exact structure from source data
            "files": {
                "slp": {
                    "filename_pattern": "GNGD_GasConsumptionSLP_Weekly_*",
                    "source_url": "GasverbrauchSLP_woechentlich/Gasverbrauch_SLP_W.html",
                    "data_type": "GASCON",
                    "customer_type": "SLP",
                    "date_column": ".",
                    "description": "Weekly gas consumption for Standard Load Profile customers",
                    "value_columns": [
                        "2024", "2025", "2023", 
                        "Durchschnittlicher Gasverbrauch 2018-2021",
                        "Minimum 2018-2021", 
                        "Maximum 2018-2021"
                    ]
                },
                "rlm": {
                    "filename_pattern": "GNGD_GasConsumptionRLM_Weekly_*",
                    "source_url": "GasverbrauchRLM_woechentlich/Gasverbrauch_RLM_W.html", 
                    "data_type": "GASCON",
                    "customer_type": "RLM",
                    "date_column": ".",
                    "description": "Weekly gas consumption for Registering Load Management customers",
                    "value_columns": [
                        "2024", "2025", "2023",
                        "Durchschnittlicher Gasverbrauch 2018-2021",
                        "Minimum 2018-2021",
                        "Maximum 2018-2021" 
                    ]
                }
            },
            
            # Data collection schedule (from runbook)
            "collection_schedule": {
                "weekly_files": ["slp", "rlm"],
                "update_frequency": "Weekly", 
                "next_release": "Next Thursday",
                "check_start_time": "08:00 UTC",
                "check_frequency": "Weekly on Thursdays"
            }
        }
        
        # Generate column mappings on initialization
        self.column_mappings = self._create_column_mappings()
    
    def _create_column_mappings(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """
        Creates comprehensive column mappings for all file types
        Maps German column names to META codes with full metadata
        """
        mappings = {}
        
        for file_type, file_config in self.config["files"].items():
            mappings[file_type] = {}
            
            for german_column in file_config["value_columns"]:
                time_period_info = self.config["time_periods"].get(german_column)
                if time_period_info:
                    # Generate META code: GNGD.{DATA_TYPE}.{CUSTOMER_TYPE}.{TIME_PERIOD}.W
                    meta_code = f"GNGD.{file_config['data_type']}.{file_config['customer_type']}.{time_period_info['code']}.W"
                    
                    mappings[file_type][german_column] = {
                        "meta_code": meta_code,
                        "meta_mnemonic": f"GNGD.{file_config['data_type']}.{file_config['customer_type']}.{time_period_info['code']}",
                        "german_name": german_column,
                        "english_name": time_period_info["english"],
                        "time_period_code": time_period_info["code"],
                        "customer_type": file_config["customer_type"],
                        "description": f"Gas consumption {file_config['customer_type']}, {time_period_info['english']}",
                        "unit": self.config["source"]["unit"],
                        "data_type": file_config["data_type"],
                        "frequency": self.config["source"]["frequency"],
                        "provider": self.config["source"]["provider"],  # AfricaAI as per META file
                        "data_source": self.config["source"]["data_source"],  # Bundesnetzagentur
                        "source_url": f"{self.config['source']['base_url']}/_svg/{file_config['source_url']}"
                    }
        
        return mappings
    
    def _parse_week_number(self, week_str: str) -> Optional[str]:
        """Parse week number to standardized format"""
        if not week_str:
            return None
        
        try:
            week_num = int(week_str)
            return f"W{week_num:02d}"  # Format as W01, W02, etc.
        except:
            return None
    
    def parse_file(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """
        Parse and map data from GNGD weekly CSV files
        
        Args:
            file_path: Path to the CSV file
            file_type: Type - 'slp' or 'rlm'
            
        Returns:
            Dictionary with mapped data and metadata
        """
        # Validate file type
        if file_type not in self.config["files"]:
            raise ValueError(f"Unknown file type: {file_type}. Valid types: {list(self.config['files'].keys())}")
        
        # Read CSV with semicolon delimiter (German standard)
        try:
            df = pd.read_csv(file_path, delimiter=';', encoding='utf-8')
        except UnicodeDecodeError:
            # Try with different encoding if UTF-8 fails
            df = pd.read_csv(file_path, delimiter=';', encoding='latin-1')
        
        # Clean column names
        df.columns = df.columns.str.strip()
        
        # Get mappings for this file type
        mappings = self.column_mappings[file_type]
        
        # Transform each row to use META codes
        transformed_data = []
        
        for index, row in df.iterrows():
            # Clean and parse week number
            raw_week = str(row.get('.', '')).replace('\n', '').strip() if '.' in df.columns else None
            
            transformed_row = {
                "record_id": index + 1,
                "week_number": raw_week,
                "week_formatted": self._parse_week_number(raw_week) if raw_week else None,
                "file_type": file_type,
                "customer_type": self.config["files"][file_type]["customer_type"],
                "values": {}
            }
            
            # Map each column to its META code with full metadata
            for german_column, mapping in mappings.items():
                raw_value = row.get(german_column, None)
                
                # Convert to numeric if possible, otherwise keep as string
                try:
                    numeric_value = pd.to_numeric(raw_value) if pd.notna(raw_value) else None
                except:
                    numeric_value = raw_value if pd.notna(raw_value) else None
                
                transformed_row["values"][mapping["meta_code"]] = {
                    "value": numeric_value,
                    "meta_code": mapping["meta_code"],
                    "meta_mnemonic": mapping["meta_mnemonic"],
                    "german_name": mapping["german_name"],
                    "english_name": mapping["english_name"],
                    "time_period_code": mapping["time_period_code"],
                    "customer_type": mapping["customer_type"],
                    "unit": mapping["unit"],
                    "description": mapping["description"],
                    "data_type": mapping["data_type"],
                    "is_null": pd.isna(raw_value)
                }
            
            transformed_data.append(transformed_row)
        
        # Return comprehensive result object
        return {
            # Metadata
            "source_info": self.config["source"],
            "file_info": self.config["files"][file_type],
            "parsing_info": {
                "file_type": file_type,
                "file_path": file_path,
                "total_records": len(transformed_data),
                "week_range": {
                    "start": transformed_data[0]["week_number"] if transformed_data else None,
                    "end": transformed_data[-1]["week_number"] if transformed_data else None
                },
                "columns_mapped": len(mappings),
                "meta_codes_generated": [m["meta_code"] for m in mappings.values()]
            },
            
            # Column mappings used
            "column_mappings": mappings,
            
            # Transformed data
            "data": transformed_data
        }
    
    def parse_all_files(self, file_paths: Dict[str, str]) -> Dict[str, Any]:
        """
        Parse all uploaded GNGD weekly files automatically
        
        Args:
            file_paths: Dictionary with file paths: {'slp': path, 'rlm': path}
            
        Returns:
            Combined results from all files
        """
        results = {}
        summary = {
            "total_records": 0,
            "files_processed": 0,
            "meta_codes_total": 0,
            "week_range": {"earliest": None, "latest": None}
        }
        
        for file_type, file_path in file_paths.items():
            if file_path and Path(file_path).exists():
                try:
                    result = self.parse_file(file_path, file_type)
                    results[file_type] = result
                    
                    # Update summary
                    summary["total_records"] += result["parsing_info"]["total_records"]
                    summary["files_processed"] += 1
                    summary["meta_codes_total"] += len(result["parsing_info"]["meta_codes_generated"])
                    
                    # Track week range
                    start_week = result["parsing_info"]["week_range"]["start"]
                    end_week = result["parsing_info"]["week_range"]["end"]
                    
                    if not summary["week_range"]["earliest"] or (start_week and start_week < summary["week_range"]["earliest"]):
                        summary["week_range"]["earliest"] = start_week
                    if not summary["week_range"]["latest"] or (end_week and end_week > summary["week_range"]["latest"]):
                        summary["week_range"]["latest"] = end_week
                        
                except Exception as error:
                    results[file_type] = {"error": str(error)}
            else:
                results[file_type] = {"error": f"File not found: {file_path}"}
        
        return {
            "summary": summary,
            "results": results,
            "mapping_config": self.config
        }
    
    def get_flattened_data(self, parse_result: Dict[str, Any]) -> pd.DataFrame:
        """
        Get flattened data for analysis - converts nested structure to flat DataFrame
        
        Args:
            parse_result: Result from parse_file()
            
        Returns:
            Pandas DataFrame with META codes as columns
        """
        flat_records = []
        
        for record in parse_result["data"]:
            flat_record = {
                "week_number": record["week_number"],
                "week_formatted": record["week_formatted"],
                "file_type": record["file_type"],
                "customer_type": record["customer_type"]
            }
            
            # Add each META code value as a column
            for meta_code, value_info in record["values"].items():
                flat_record[meta_code] = value_info["value"]
                flat_record[f"{meta_code}_ENGLISH"] = value_info["english_name"]
                flat_record[f"{meta_code}_PERIOD"] = value_info["time_period_code"]
                flat_record[f"{meta_code}_CUSTOMER"] = value_info["customer_type"]
            
            flat_records.append(flat_record)
        
        return pd.DataFrame(flat_records)
    
    def export_meta_structure(self) -> pd.DataFrame:
        """
        Export META structure matching the official weekly META file format
        
        Returns:
            DataFrame with 17 columns matching META file structure
        """
        meta_records = []
        
        for file_type, mappings in self.column_mappings.items():
            for mapping in mappings.values():
                # Create META record in exact format as official META file
                meta_record = {
                    'CODE': mapping['meta_code'],
                    'CODE_MNEMONIC': mapping['meta_mnemonic'],
                    'DESCRIPTION': mapping['description'],
                    'FREQUENCY': mapping['frequency'],
                    'MULTIPLIER': 0,  # From META file
                    'AGGREGATION_TYPE': self.config['source']['aggregation'],
                    'UNIT_TYPE': self.config['source']['data_type'],
                    'DATA_TYPE': 'UNITS',  # From META file
                    'DATA_UNIT': mapping['unit'],
                    'SEASONALLY_ADJUSTED': self.config['source']['seasonally_adjusted'],
                    'ANNUALIZED': self.config['source']['annualized'],
                    'PROVIDER_MEASURE_URL': mapping['source_url'],
                    'PROVIDER': mapping['provider'],
                    'SOURCE': self.config['source']['data_source_code'],
                    'SOURCE_DESCRIPTION': self.config['source']['data_source'],
                    'COUNTRY': self.config['source']['country'],
                    'DATASET': self.config['source']['dataset']
                }
                meta_records.append(meta_record)
        
        # Create DataFrame and sort by CODE to match META file order
        df = pd.DataFrame(meta_records)
        df = df.sort_values('CODE').reset_index(drop=True)
        
        return df
    
    def get_meta_code_registry(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all available META codes with descriptions
        
        Returns:
            Complete META code registry
        """
        registry = {}
        
        for file_type, mappings in self.column_mappings.items():
            for mapping in mappings.values():
                registry[mapping["meta_code"]] = {
                    "meta_code": mapping["meta_code"],
                    "meta_mnemonic": mapping["meta_mnemonic"],
                    "description": mapping["description"],
                    "english_name": mapping["english_name"],
                    "german_name": mapping["german_name"],
                    "time_period_code": mapping["time_period_code"],
                    "customer_type": mapping["customer_type"],
                    "data_type": mapping["data_type"],
                    "unit": mapping["unit"],
                    "frequency": mapping["frequency"],
                    "file_type": file_type,
                    "provider": mapping["provider"],
                    "source_url": mapping["source_url"]
                }
        
        return registry
    
    def export_data(self, parse_result: Dict[str, Any], format_type: str = "json") -> str:
        """
        Export data in various formats
        
        Args:
            parse_result: Result from parse_file()
            format_type: 'json', 'csv', 'meta_only'
            
        Returns:
            Formatted data as string
        """
        if format_type == "json":
            return json.dumps(parse_result, indent=2, default=str)
        elif format_type == "csv":
            df = self.get_flattened_data(parse_result)
            return df.to_csv(index=False)
        elif format_type == "meta_only":
            return json.dumps(parse_result["column_mappings"], indent=2)
        else:
            raise ValueError(f"Unknown export format: {format_type}")
    
    def get_config(self) -> Dict[str, Any]:
        """Get mapping configuration for inspection"""
        return self.config
    
    def get_mappings(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """Get column mappings for inspection"""
        return self.column_mappings


# Automatic processing when run directly
if __name__ == "__main__":
    from pathlib import Path
    
    # Initialize the mapper
    mapper = GNGDWeeklyDataMapper()
    
    # Check for GNGD weekly files in downloads folder and current directory
    current_dir = Path.cwd()
    downloads_dir = current_dir / "downloads"
    
    # Updated patterns to match actual file naming (ignoring dates)
    patterns = {
        'slp': 'GNGD_GasConsumptionSLP_Weekly_*',
        'rlm': 'GNGD_GasConsumptionRLM_Weekly_*'
    }
    
    found_files = {}
    
    # Check downloads folder first
    if downloads_dir.exists():
        for file_type, pattern in patterns.items():
            matches = list(downloads_dir.glob(pattern + '.csv'))
            if matches:
                latest_file = max(matches, key=lambda x: x.stat().st_ctime)
                found_files[file_type] = str(latest_file)
    
    # Check current directory if nothing found in downloads
    if not found_files:
        for file_type, pattern in patterns.items():
            matches = list(current_dir.glob(pattern + '.csv'))
            if matches:
                latest_file = max(matches, key=lambda x: x.stat().st_ctime)
                found_files[file_type] = str(latest_file)
    
    # Generate META structure output (same format as META file)
    if found_files:
        # Export META structure in exact same format as META file
        meta_df = mapper.export_meta_structure()
        
        # Create output filename with current date
        from datetime import datetime
        current_date = datetime.now().strftime("%Y%m%d")
        output_filename = f"GNGD_META_WEEKLY_{current_date}.csv"
        output_path = current_dir / output_filename
        
        # Save META structure CSV (same format as original META file)
        meta_df.to_csv(output_path, index=False)


"""
SUMMARY OF GNGD WEEKLY DATA MAPPER:

1. COMPLETE COLUMN MAPPING:
   - Maps German column names to English names and time period codes
   - Generates standardized META codes (e.g., GNGD.GASCON.SLP.2024.W)
   - Maintains full metadata for each column
   - Preserves original PROVIDER field as "AfricaAI" per META file

2. CUSTOMER TYPE CLASSIFICATION:
   - SLP: Standard Load Profile (smaller consumers)
   - RLM: Registering Load Management (larger consumers)
   - Separate META codes for each customer type

3. TIME PERIOD HANDLING:
   - Current years: 2023, 2024, 2025
   - Historical statistics: Average, Minimum, Maximum (2018-2021)
   - Weekly frequency (W) instead of daily (D)

4. FLEXIBLE PARSING:
   - Handles both SLP and RLM file types
   - Manages German CSV format (semicolon delimiter)
   - Parses week numbers (1-52)
   - Provides error handling and validation

5. OUTPUT META STRUCTURE:
   - 12 META codes total (6 for SLP + 6 for RLM)
   - 17 columns matching META file format
   - Weekly frequency designation
   - Perfect alignment with META file structure

6. HARDCODED RELIABILITY:
   - All mappings are explicitly defined
   - No dependency on external mapping files
   - Consistent with provided META file structure
   - Maintains original PROVIDER attribution (AfricaAI)

USAGE:
Simply run: python weekly_map.py

OUTPUT FILE:
- GNGD_META_WEEKLY_YYYYMMDD.csv (META file format)

EXPECTED FILE PATTERNS:
- GNGD_GasConsumptionSLP_Weekly_YYYYMMDD_YYYYMMDD_HHMMSS.csv (ignores date parts)
- GNGD_GasConsumptionRLM_Weekly_YYYYMMDD_YYYYMMDD_HHMMSS.csv (ignores date parts)

AUTOMATIC FILE DISCOVERY:
- Searches downloads folder first, then current directory
- Uses wildcard patterns to ignore date/time stamps in filenames
- Processes most recent files if multiple versions exist

META CODES GENERATED:
SLP (Standard Load Profile):
- GNGD.GASCON.SLP.2024.W, GNGD.GASCON.SLP.2025.W, GNGD.GASCON.SLP.2023.W
- GNGD.GASCON.SLP.AVG.W, GNGD.GASCON.SLP.MIN.W, GNGD.GASCON.SLP.MAX.W

RLM (Registering Load Management):
- GNGD.GASCON.RLM.2024.W, GNGD.GASCON.RLM.2025.W, GNGD.GASCON.RLM.2023.W  
- GNGD.GASCON.RLM.AVG.W, GNGD.GASCON.RLM.MIN.W, GNGD.GASCON.RLM.MAX.W

This system processes German weekly gas consumption data into standardized
META codes with full metadata preservation and traceability.
"""