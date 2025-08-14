#!/usr/bin/env python3
"""
Improved Value Mapper - Fixed NM1 Reason Matching
Analyzes actual NM1 reasons and creates accurate mappings
"""

import pandas as pd
import numpy as np
import os
import re

def load_and_transform_nm1_data(nm1_file):
    """Loads data from 'Table 1' in the NM1 excel file and transforms it from wide to long format."""
    
    # Load the 'Table 1' sheet, skipping the first 9 rows and without a header.
    nm1_raw = pd.read_excel(nm1_file, sheet_name='Table 1', skiprows=9, header=None)
    
    # The first row of the loaded data should contain the dates.
    dates = nm1_raw.iloc[0, 1:].tolist()
    
    # Set the column names
    nm1_raw.columns = ['Category'] + dates
    
    # Drop the first row which contains the dates
    nm1_raw = nm1_raw.iloc[1:, :]
    
    # Create 'Reason' and 'Age' columns
    nm1_raw['Reason'] = None
    nm1_raw['Age'] = None
    
    age_groups = ["15-24 years", "25-34 years", "35-44 years", "45-54 years", "55-64 years", "65 years and over"]
    current_reason = None
    for index, row in nm1_raw.iterrows():
        category = row['Category']
        if category in age_groups:
            nm1_raw.at[index, 'Age'] = category
            nm1_raw.at[index, 'Reason'] = current_reason
        else:
            current_reason = category
            nm1_raw.at[index, 'Reason'] = current_reason
            
    # Drop rows that don't have an age
    nm1_raw.dropna(subset=['Age'], inplace=True)

    # Melt the DataFrame to unpivot the data.
    melted_df = nm1_raw.melt(id_vars=['Reason', 'Age'], var_name='Month', value_name='Value')
    
    # Convert 'Value' column to numeric, coercing errors to NaN
    melted_df['Value'] = pd.to_numeric(melted_df['Value'], errors='coerce')
    
    # Add the 'Sex' column, which is 'Males' for this data.
    melted_df['Sex'] = 'Males'
    
    # Create the final DataFrame in the format the rest of the script expects.
    transformed_df = melted_df[['Month', 'Sex', 'Age', 'Reason', 'Value']]
    
    return transformed_df

def improved_value_mapping():
    """Create CORRECTED mapping that matches ALDF_DATA structure exactly"""
    
    print("CORRECTED VALUE MAPPER - EXACT ALDF MATCH")
    print("=" * 50)
    
    # Find and load NM1 file first to analyze actual reasons
    nm1_file = None
    for root, dirs, files in os.walk("."):
        for file in files:
            if 'NM1' in file.upper() and file.endswith('.xlsx'):
                nm1_file = os.path.join(root, file)
                break
        if nm1_file:
            break
    
    if not nm1_file:
        print("NM1 file not found")
        return False
    
    try:
        print(f"Loading and transforming NM1 data from 'Table 1': {nm1_file}")
        nm1_data = load_and_transform_nm1_data(nm1_file)
        
        # Convert dates
        def convert_date(date_val):
            if pd.isna(date_val):
                return None
            if hasattr(date_val, 'strftime'):
                return date_val.strftime('%Y-%m')
            return str(date_val)[:7] if len(str(date_val)) >= 7 else None
        
        nm1_data['Date'] = nm1_data['Month'].apply(convert_date)
        
        # Filter for males and clean data
        nm1_males = nm1_data[
            (nm1_data['Sex'] == 'Males') & 
            (nm1_data['Date'].notna()) &
            (nm1_data['Value'].notna())
        ].copy()
        
        print(f"Loaded {len(nm1_males)} NM1 records")
        
        # ANALYZE ACTUAL REASONS
        unique_reasons = sorted(nm1_males['Reason'].unique())
        print(f"\nACTUAL NM1 REASONS FOUND ({len(unique_reasons)}):")
        for i, reason in enumerate(unique_reasons, 1):
            print(f"  {i:2d}. {reason}")
        
        # Test with June 2023 data to see actual values
        june_2023 = nm1_males[nm1_males['Date'] == '2023-06']
        if not june_2023.empty:
            print(f"\n JUNE 2023 SAMPLE DATA:")
            print(f"Found {len(june_2023)} records for June 2023")
            
            # Group by age and reason to see what's available
            age_groups = ["15-24 years", "25-34 years", "35-44 years", "45-54 years", "55-64 years", "65 years and over"]
            
            for age in age_groups[:2]:  # Show first 2 age groups
                age_data = june_2023[june_2023['Age'] == age]
                if not age_data.empty:
                    print(f"\n  {age}:")
                    for _, row in age_data.iterrows():
                        print(f"    {row['Reason']}: {row['Value']}")
        
        # CORRECTED CATEGORY MAPPINGS - Handle historical evolution and exact matching
        print(f"\nCREATING CORRECTED HISTORICAL MAPPINGS...")
        
        # Historical evolution of reasons (critical fix!)
        CORRECTED_MAPPINGS = {
            'ACTLOOKUNSTART': [
                r'Actively looked for work but unavailable to start in next four weeks',
                r'Actively looked for work but unavailable to start, nfd \[1991-2001\]',
                r'Waiting to start work in 4 weeks or more \[1991-2001\]'
            ],
            'ACTLOOKUNSTARTAV': [
                r'Actively looked for work, unavailable to start, but available in next four weeks',
                r'Waiting to start work, unavailable to start, but starting work in less than four weeks \[1991-2001\]'
            ],
            'PASSLOOK': [
                r'Passively looked for work'
            ],
            'NOTLOOK': [
                r'Did not look for work'
            ],
            'PERMNOTINT': [
                r'Permanently not intending to work \(aged 65 and over\)'
            ],
            'PERMUN': [
                r'Permanently unable to work'
            ],
            'INSTIT': [
                r'Institutionalised'
            ],
            'SCHOOL': [
                r'At boarding school'
            ]
        }
        
        print(f"\nCORRECTED CATEGORY MAPPINGS:")
        for category, reasons in CORRECTED_MAPPINGS.items():
            print(f"\n{category}:")
            for reason in reasons:
                print(f"  {reason}")
        
        # HARDCODED STRUCTURE (same as before)
        ALDF_HEADERS = [
            None,  # Date column
            "ALFD.ACTLOOKUNSTART.15_24Y.M", "ALFD.ACTLOOKUNSTART.25_34Y.M", "ALFD.ACTLOOKUNSTART.35_44Y.M",
            "ALFD.ACTLOOKUNSTART.45_54Y.M", "ALFD.ACTLOOKUNSTART.55_64Y.M", "ALFD.ACTLOOKUNSTART.65Y.M",
            "ALFD.ACTLOOKUNSTARTAV.15_24Y.M", "ALFD.ACTLOOKUNSTARTAV.25_34Y.M", "ALFD.ACTLOOKUNSTARTAV.35_44Y.M",
            "ALFD.ACTLOOKUNSTARTAV.45_54Y.M", "ALFD.ACTLOOKUNSTARTAV.55_64Y.M", "ALFD.ACTLOOKUNSTARTAV.65Y.M",
            "ALFD.PASSLOOK.15_24Y.M", "ALFD.PASSLOOK.25_34Y.M", "ALFD.PASSLOOK.35_44Y.M",
            "ALFD.PASSLOOK.45_54Y.M", "ALFD.PASSLOOK.55_64Y.M", "ALFD.PASSLOOK.65Y.M",
            "ALFD.NOTLOOK.15_24Y.M", "ALFD.NOTLOOK.25_34Y.M", "ALFD.NOTLOOK.35_44Y.M",
            "ALFD.NOTLOOK.45_54Y.M", "ALFD.NOTLOOK.55_64Y.M", "ALFD.NOTLOOK.65Y.M",
            "ALFD.PERMNOTINT.55_64Y.M", "ALFD.PERMNOTINT.65Y.M",
            "ALFD.PERMUN.15_24Y.M", "ALFD.PERMUN.25_34Y.M", "ALFD.PERMUN.35_44Y.M",
            "ALFD.PERMUN.45_54Y.M", "ALFD.PERMUN.55_64Y.M", "ALFD.PERMUN.65Y.M",
            "ALFD.INSTIT.15_24Y.M", "ALFD.INSTIT.25_34Y.M", "ALFD.INSTIT.35_44Y.M",
            "ALFD.INSTIT.45_54Y.M", "ALFD.INSTIT.55_64Y.M", "ALFD.INSTIT.65Y.M",
            "ALFD.SCHOOL.15_24Y.M", "ALFD.SCHOOL.25_34Y.M", "ALFD.SCHOOL.45_54Y.M"
        ]
        
        ALDF_DESCRIPTIONS = [
            None,
            "Actively looked for work but unavailable to start in next four weeks, 15-24 years",
            "Actively looked for work but unavailable to start in next four weeks, 25-34 years",
            "Actively looked for work but unavailable to start in next four weeks, 35-44 years",
            "Actively looked for work but unavailable to start in next four weeks, 45-54 years",
            "Actively looked for work but unavailable to start in next four weeks, 55-64 years",
            "Actively looked for work but unavailable to start in next four weeks, 65 years and over",
            "Actively looked for work, unavailable to start, but available in next four weeks, 15-24 years",
            "Actively looked for work, unavailable to start, but available in next four weeks, 25-34 years",
            "Actively looked for work, unavailable to start, but available in next four weeks, 35-44 years",
            "Actively looked for work, unavailable to start, but available in next four weeks, 45-54 years",
            "Actively looked for work, unavailable to start, but available in next four weeks, 55-64 years",
            "Actively looked for work, unavailable to start, but available in next four weeks, 65 years and over",
            "Passively looked for work, 15-24 years", "Passively looked for work, 25-34 years",
            "Passively looked for work, 35-44 years", "Passively looked for work, 45-54 years",
            "Passively looked for work, 55-64 years", "Passively looked for work, 65 years and over",
            "Did not look for work, 15-24 years", "Did not look for work, 25-34 years",
            "Did not look for work, 35-44 years", "Did not look for work, 45-54 years",
            "Did not look for work, 55-64 years", "Did not look for work, 65 years and over",
            "Permanently not intending to work (aged 65 and over), 55-64 years",
            "Permanently not intending to work (aged 65 and over), 65 years and over",
            "Permanently unable to work, 15-24 years", "Permanently unable to work, 25-34 years",
            "Permanently unable to work, 35-44 years", "Permanently unable to work, 45-54 years",
            "Permanently unable to work, 55-64 years", "Permanently unable to work, 65 years and over",
            "Institutionalised, 15-24 years", "Institutionalised, 25-34 years",
            "Institutionalised, 35-44 years", "Institutionalised, 45-54 years",
            "Institutionalised, 55-64 years", "Institutionalised, 65 years and over",
            "At boarding school, 15-24 years", "At boarding school, 25-34 years", "At boarding school, 45-54 years"
        ]
        
        AGE_MAPPINGS = {
            "15-24 years": "15_24Y", "25-34 years": "25_34Y", "35-44 years": "35_44Y",
            "45-54 years": "45_54Y", "55-64 years": "55_64Y", "65 years and over": "65Y"
        }
        
        nm1_males['Age_Code'] = nm1_males['Age'].map(AGE_MAPPINGS)
        
        # Get all available dates from the NM1 data
        target_dates = sorted(nm1_males['Date'].unique())
        target_date_strs = target_dates
        
        print(f"\nProcessing {len(target_date_strs)} dates with corrected mappings...")
        data_rows = []
        
        for i, date in enumerate(target_date_strs):
            if i % 5 == 0:
                print(f"   Processing {i+1}/{len(target_date_strs)}: {date}")
            
            date_data = nm1_males[nm1_males['Date'] == date]
            row = [date]
            
            # Process each column with improved mappings
            for col_idx in range(1, len(ALDF_HEADERS)):
                header = ALDF_HEADERS[col_idx]
                
                if not header or not header.startswith('ALFD.'):
                    row.append(0.0)
                    continue
                
                # Parse header
                parts = header.split('.')
                if len(parts) >= 4:
                    category = parts[1]
                    age_code = parts[2]
                    sex_code = parts[3]
                    
                    if sex_code == 'M':
                        # Use CORRECTED mappings with historical evolution
                        target_reasons = CORRECTED_MAPPINGS.get(category, [])
                        
                        total_value = 0.0
                        for reason_pattern in target_reasons:
                            matches = date_data[
                                (date_data['Age_Code'] == age_code) & 
                                (date_data['Reason'].str.contains(reason_pattern, regex=True))
                            ]
                            if not matches.empty:
                                total_value += matches['Value'].sum()
                        
                        row.append(round(total_value, 8))
                    else:
                        row.append(0.0)
                else:
                    row.append(0.0)
            
            data_rows.append(row)
        
        print(f"Created {len(data_rows)} corrected data rows")
        
        # Save CORRECTED version
        excel_file = "ALDF OUTPUT.xlsx"
        
        print(f"Creating improved Excel: {excel_file}")
        
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            workbook = writer.book
            worksheet = workbook.create_sheet('DATA')
            
            # Headers
            for col_idx, header in enumerate(ALDF_HEADERS, 1):
                worksheet.cell(row=1, column=col_idx, value=header)
            
            # Descriptions
            for col_idx, desc in enumerate(ALDF_DESCRIPTIONS, 1):
                worksheet.cell(row=2, column=col_idx, value=desc)
            
            # Data
            for row_idx, row in enumerate(data_rows, 3):
                for col_idx, value in enumerate(row, 1):
                    worksheet.cell(row=row_idx, column=col_idx, value=value)
            
            if 'Sheet' in workbook.sheetnames:
                workbook.remove(workbook['Sheet'])
        
        # Test comparison
        print(f"\nTesting improved mappings...")
        
        # Load original ALDF for comparison
        try:
            original_aldf = pd.read_excel('ALDF_DATA_20250724.xlsx', sheet_name='DATA')
            original_data = original_aldf.iloc[1:].copy()
            original_data.iloc[:, 0] = original_data.iloc[:, 0].astype(str)
            
            june_row_list = [r for r in data_rows if r[0] == '2023-06']

            orig_june = original_data[original_data.iloc[:, 0] == '2023-06']

            if june_row_list and not orig_june.empty:
                june_row = june_row_list[0]
                
                # Get the indices of the two columns to compare
                perm_not_int_55_64_index = ALDF_HEADERS.index("ALFD.PERMNOTINT.55_64Y.M")
                perm_not_int_65_over_index = ALDF_HEADERS.index("ALFD.PERMNOTINT.65Y.M")

                our_val_55_64 = june_row[perm_not_int_55_64_index]
                our_val_65_over = june_row[perm_not_int_65_over_index]

                orig_val_55_64 = orig_june.iloc[0, perm_not_int_55_64_index]
                orig_val_65_over = orig_june.iloc[0, perm_not_int_65_over_index]

                print("Comparison for 'Permanently not intending to work' for June 2023:")
                print(f"  55-64 years - Improved: {our_val_55_64}, Original: {orig_val_55_64}")
                print(f"  65 years and over - Improved: {our_val_65_over}, Original: {orig_val_65_over}")

            else:
                print("Could not find June 2023 data for comparison.")
        
        except Exception as e:
            print(f"Could not compare with original: {e}")
            import traceback
            traceback.print_exc()
        
        print(f"\nIMPROVED MAPPING COMPLETED!")
        print(f"File created: {excel_file}")
        
        return True
        
    except Exception as e:
        print(f"Error during improved mapping: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    improved_value_mapping()