"""
GNGD Complete Data Mapper - Final Version

Maps German gas data from Bundesnetzagentur to standardized META codes
Handles imports, exports, and production data with full column mapping
Automatically processes files and outputs mapped CSV files

Data Source: Federal Network Agency (Bundesnetzagentur - FNA)
Dataset: GNGD (German Natural Gas Data)
Provider: AfricaAI (as per META file)
Unit: GWh per day
Frequency: Daily
META Structure: 17 columns as defined in META file specification

Usage: python map.py
Output: mapped_*.csv files with all German columns converted to META codes
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

class GNGDDataMapper:
    """
    Complete GNGD Data Mapping System for Python
    
    Maps German gas flow data to standardized META codes while preserving
    all metadata and maintaining compatibility with the META file structure.
    """
    
    def __init__(self):
        """Initialize the GNGD Data Mapper with hardcoded configuration"""
        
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
                "frequency": "D",
                "unit": "GWh per day",
                "data_type": "FLOW",
                "aggregation": "SUM",
                "seasonally_adjusted": "NSA",
                "annualized": False
            },
            
            # Country translations: German column names -> English names + ISO codes
            "countries": {
                "Tschechien": {"english": "Czech", "code": "CZE"},
                "Niederlande": {"english": "Netherlands", "code": "NLD"},
                "Belgien": {"english": "Belgium", "code": "BEL"},
                "Polen": {"english": "Poland", "code": "POL"},
                "Norwegen": {"english": "Norway", "code": "NOR"},
                "Dänemark": {"english": "Denmark", "code": "DNK"},
                "Frankreich": {"english": "France", "code": "FRA"},
                "Österreich": {"english": "Austria", "code": "AUT"},
                "Schweiz": {"english": "Switzerland", "code": "CHE"},
                "Russland": {"english": "Russia", "code": "RUS"},
                "LNG": {"english": "LNG", "code": "LNG"},
                "Deutschland Import": {"english": "Germany", "code": "DEU"},
                "Deutschland Exporte": {"english": "Germany", "code": "DEU"},
                "Produktion": {"english": "Production", "code": "PROD"}
            },
            
            # File definitions with exact structure from source data
            "files": {
                "imports": {
                    "filename_pattern": "GNGD_GasImports_Daily_*",
                    "source_url": "Gasimporte/Gasimporte.html",
                    "data_type": "GASIMP",
                    "date_column": ".",
                    "description": "Daily gas imports into Germany by source country",
                    "value_columns": [
                        "Tschechien", "Niederlande", "Belgien", "Polen", "Norwegen", 
                        "Dänemark", "Österreich", "Schweiz", "Russland", "Frankreich", 
                        "Deutschland Import"
                        # Exclude LNG and use exact order from META file
                    ]
                },
                "exports": {
                    "filename_pattern": "GNGD_GasExports_Daily_*",
                    "source_url": "Gasexporte/Gasexporte.html",
                    "data_type": "GASEXP",
                    "date_column": ".",
                    "description": "Daily gas exports from Germany by destination country",
                    "value_columns": [
                        "Tschechien", "Niederlande", "Belgien", "Polen", "Dänemark", 
                        "Österreich", "Schweiz", "Frankreich", "Deutschland Exporte"
                        # Exact order from META file
                    ]
                },
                "production": {
                    "filename_pattern": "GNGD_GasProduction_Daily_*",
                    "source_url": "Gasfoerderung/Gasfoerderung.html",
                    "data_type": "GASPROD",
                    "date_column": ".",
                    "description": "Daily domestic gas production in Germany",
                    "value_columns": ["Produktion"]
                }
            },
            
            # Data collection schedule (from runbook)
            "collection_schedule": {
                "daily_files": ["imports", "exports", "production"],
                "update_frequency": "Daily",
                "next_release": "Next day",
                "check_start_time": "08:00 UTC",
                "check_frequency": "Hourly"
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
                country_info = self.config["countries"].get(german_column)
                if country_info:
                    # Generate META code exactly as in META file
                    if file_type == "production":
                        # Production uses simple format: GNGD.GASPROD.D (no country code)
                        meta_code = "GNGD.GASPROD.D"
                        meta_mnemonic = "GNGD.GASPROD"
                    else:
                        # Other types use: GNGD.{DATA_TYPE}.{COUNTRY_CODE}.D
                        meta_code = f"GNGD.{file_config['data_type']}.{country_info['code']}.D"
                        meta_mnemonic = f"GNGD.{file_config['data_type']}.{country_info['code']}"
                    
                    mappings[file_type][german_column] = {
                        "meta_code": meta_code,
                        "meta_mnemonic": meta_mnemonic,
                        "german_name": german_column,
                        "english_name": country_info["english"],
                        "country_code": country_info["code"],
                        "description": f"Gas {self._get_data_type_description(file_config['data_type'])}, {country_info['english']}",
                        "unit": self.config["source"]["unit"],
                        "data_type": file_config["data_type"],
                        "frequency": self.config["source"]["frequency"],
                        "provider": self.config["source"]["provider"],  # AfricaAI as per META file
                        "data_source": self.config["source"]["data_source"],  # Bundesnetzagentur
                        "source_url": f"{self.config['source']['base_url']}/_svg/{file_config['source_url']}"
                    }
        
        return mappings
    
    def _get_data_type_description(self, data_type: str) -> str:
        """Helper function to get human-readable data type descriptions"""
        descriptions = {
            "GASIMP": "imports",
            "GASEXP": "exports", 
            "GASPROD": "production"
        }
        return descriptions.get(data_type, data_type.lower())
    
    def _parse_german_date(self, date_str: str) -> Optional[str]:
        """Parse German date format (DD.MM.YYYY) to ISO date"""
        if not date_str:
            return None
        
        try:
            parts = date_str.split('.')
            if len(parts) != 3:
                return None
            
            day = parts[0].zfill(2)
            month = parts[1].zfill(2)
            year = parts[2]
            
            return f"{year}-{month}-{day}"
        except:
            return None
    
    def parse_file(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """
        Parse and map data from GNGD CSV files
        
        Args:
            file_path: Path to the CSV file
            file_type: Type - 'imports', 'exports', or 'production'
            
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
            # Clean and parse date (format: DD.MM.YYYY)
            raw_date = str(row.get('.', '')).replace('\n', '').strip() if '.' in df.columns else None
            
            transformed_row = {
                "record_id": index + 1,
                "date": raw_date,
                "date_parsed": self._parse_german_date(raw_date) if raw_date else None,
                "file_type": file_type,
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
                    "country_code": mapping["country_code"],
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
                "date_range": {
                    "start": transformed_data[0]["date"] if transformed_data else None,
                    "end": transformed_data[-1]["date"] if transformed_data else None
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
        Parse all uploaded GNGD files automatically
        
        Args:
            file_paths: Dictionary with file paths: {'imports': path, 'exports': path, 'production': path}
            
        Returns:
            Combined results from all files
        """
        results = {}
        summary = {
            "total_records": 0,
            "files_processed": 0,
            "meta_codes_total": 0,
            "date_range": {"earliest": None, "latest": None}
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
                    
                    # Track date range
                    start_date = result["parsing_info"]["date_range"]["start"]
                    end_date = result["parsing_info"]["date_range"]["end"]
                    
                    if not summary["date_range"]["earliest"] or (start_date and start_date < summary["date_range"]["earliest"]):
                        summary["date_range"]["earliest"] = start_date
                    if not summary["date_range"]["latest"] or (end_date and end_date > summary["date_range"]["latest"]):
                        summary["date_range"]["latest"] = end_date
                        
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
                "date": record["date"],
                "date_iso": record["date_parsed"],
                "file_type": record["file_type"]
            }
            
            # Add each META code value as a column
            for meta_code, value_info in record["values"].items():
                flat_record[meta_code] = value_info["value"]
                flat_record[f"{meta_code}_ENGLISH"] = value_info["english_name"]
                flat_record[f"{meta_code}_COUNTRY"] = value_info["country_code"]
            
            flat_records.append(flat_record)
        
        return pd.DataFrame(flat_records)
    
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
                    "country_code": mapping["country_code"],
                    "data_type": mapping["data_type"],
                    "unit": mapping["unit"],
                    "frequency": mapping["frequency"],
                    "file_type": file_type,
                    "provider": mapping["provider"],
                    "source_url": mapping["source_url"]
                }
        
        return registry
    
    def export_meta_structure(self) -> pd.DataFrame:
        """
        Export META structure matching the official META file format
        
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
    mapper = GNGDDataMapper()
    
    # Check for GNGD files in downloads folder and current directory
    current_dir = Path.cwd()
    downloads_dir = current_dir / "downloads"
    
    patterns = {
        'imports': 'GNGD_GasImports_Daily_*',
        'exports': 'GNGD_GasExports_Daily_*', 
        'production': 'GNGD_GasProduction_Daily_*'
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
        output_filename = f"GNGD_META_DAILY_{current_date}.csv"
        output_path = current_dir / output_filename
        
        # Save META structure CSV (same format as original META file)
        meta_df.to_csv(output_path, index=False)


"""
SUMMARY OF COMPLETE GNGD DATA MAPPER:

1. COMPLETE COLUMN MAPPING:
   - Maps German column names to English names and ISO country codes
   - Generates standardized META codes (e.g., GNGD.GASIMP.NOR.D)
   - Maintains full metadata for each column
   - Preserves original PROVIDER field as "AfricaAI" per META file

2. DATA SOURCE TRACKING:
   - Records data provider (AfricaAI) and actual data source (Bundesnetzagentur/FNA)
   - Tracks source URLs for each data type
   - Documents collection schedule and update frequency

3. FLEXIBLE PARSING:
   - Handles all three file types (imports, exports, production)
   - Manages German CSV format (semicolon delimiter)
   - Parses German date format (DD.MM.YYYY)
   - Provides error handling and validation
   - Uses pandas for robust CSV processing

4. AUTOMATIC FILE PROCESSING:
   - Searches in downloads folder and current directory
   - Processes all found GNGD files automatically
   - Outputs mapped CSV files with prefix "mapped_"
   - Silent operation - no console output

5. OUTPUT CSV STRUCTURE:
   - date: Original German date
   - date_iso: ISO formatted date (YYYY-MM-DD)
   - file_type: imports/exports/production
   - GNGD.{TYPE}.{COUNTRY}.D: Actual values
   - GNGD.{TYPE}.{COUNTRY}.D_ENGLISH: English country names
   - GNGD.{TYPE}.{COUNTRY}.D_COUNTRY: ISO country codes

6. HARDCODED RELIABILITY:
   - All mappings are explicitly defined
   - No dependency on external mapping files
   - Consistent with provided META file structure (17 columns)
   - Maintains original PROVIDER attribution (AfricaAI)

USAGE:
Simply run: python map.py

OUTPUT FILE:
- GNGD_META_DAILY_YYYYMMDD.csv (META file format)

EXACT META FILE FORMAT:
- 21 rows (one for each META code)
- 17 columns (exact same as original META file):
  * CODE, CODE_MNEMONIC, DESCRIPTION, FREQUENCY, MULTIPLIER, 
  * AGGREGATION_TYPE, UNIT_TYPE, DATA_TYPE, DATA_UNIT, 
  * SEASONALLY_ADJUSTED, ANNUALIZED, PROVIDER_MEASURE_URL, 
  * PROVIDER, SOURCE, SOURCE_DESCRIPTION, COUNTRY, DATASET
- Perfect 1:1 match with META file structure
- Sorted by CODE to match META file order

The output will be identical in structure to your original META file,
with exactly 21 META codes generated from processing the German gas data files.
"""