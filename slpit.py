import pandas as pd
import os
import math

def split_file(file_path, chunk_size=1000000):
    """
    Splits a CSV or XLSX file into multiple files with a specific row count.
    
    Args:
    file_path (str): The full path to the input file.
    chunk_size (int): Number of rows per split file (default 1000000).
    """
    
    # 1. Check if file exists
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        return

    # 2. Determine file extension
    file_name, file_extension = os.path.splitext(file_path)
    file_extension = file_extension.lower()

    print(f"Reading file: {file_path}...")

    try:
        # 3. Read the file
        # dtype=str ensures all data is read as text. This prevents:
        # - Leading zeros from disappearing (e.g. '001' becoming 1)
        # - Dates being auto-converted unintentionally
        if file_extension == '.csv':
            # Try to detect the delimiter and handle bad lines
            df = pd.read_csv(
                file_path, 
                dtype=str,
                sep=None,  # Auto-detect delimiter
                engine='python',  # More flexible engine
                on_bad_lines='skip'  # Skip rows with inconsistent field counts
            )
        elif file_extension in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, dtype=str)
        else:
            print("Unsupported file format. Please use .csv or .xlsx")
            return

        # 4. Calculate number of splits needed
        total_rows = len(df)
        num_splits = math.ceil(total_rows / chunk_size)
        
        print(f"Total Rows: {total_rows}")
        print(f"Creating {num_splits} files with {chunk_size} rows each...")

        # 5. Loop and split
        for i in range(num_splits):
            start_row = i * chunk_size
            end_row = start_row + chunk_size
            
            # Slice the dataframe
            chunk_df = df.iloc[start_row:end_row]
            
            # Create new filename (e.g., data_part_1.xlsx)
            output_filename = f"{file_name}_part_{i+1}{file_extension}"
            
            # Write to file
            if file_extension == '.csv':
                chunk_df.to_csv(output_filename, index=False)
            else:
                chunk_df.to_excel(output_filename, index=False)
                
            print(f"Saved: {output_filename} (Rows {start_row+1} to {min(end_row, total_rows)})")
            
        print("\nSuccess! All files created.")

    except Exception as e:
        print(f"An error occurred: {e}")

# --- USAGE ---
# Replace 'my_data.xlsx' with your actual file path
# You can use r"" string for Windows paths to avoid errors with backslashes
file_to_split = r"c:\Users\User\Downloads\Bill SLA - Meters (6).csv" 

split_file(file_to_split, chunk_size=1000000)