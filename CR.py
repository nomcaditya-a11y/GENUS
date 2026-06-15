import pandas as pd

# ==========================================================
# CONFIG
# ==========================================================
input_file = "1jan-15jun1.csv"     # Your CSV file
output_file = "finalcr.csv"  # Output file name
sheet_name = "Sheet1"  # Sheet name if using Excel, ignored for CSV         

# ==========================================================
# READ FILE
# ==========================================================
df = pd.read_csv(input_file)  # Use pd.read_excel(input_file, sheet_name=sheet_name) for Excel

# ==========================================================
# COLUMN NAMES
# Change these if your column names are different
# ==========================================================
meter_col = "meterid"
date_col = "event_date"
event_col = "event_code"

# ==========================================================
# EVENT PAIRS
# Odd = Occurrence
# Even = Restoration
# ==========================================================
event_pairs = {
    51: 52,
    53: 54,
    55: 56
}

# ==========================================================
# CLEAN DATA
# ==========================================================
df[event_col] = pd.to_numeric(df[event_col], errors='coerce')
df = df.dropna(subset=[event_col])

# Keep only required event codes
valid_codes = list(event_pairs.keys()) + list(event_pairs.values())
df = df[df[event_col].isin(valid_codes)]

# ==========================================================
# FIND METERS WHICH OCCURRED BUT NEVER RESTORED
# ==========================================================
final_rows = []

for meter_id, group in df.groupby(meter_col):

    meter_events = set(group[event_col].tolist())

    for occur_code, restore_code in event_pairs.items():

        # Occurrence exists
        occur_exists = occur_code in meter_events

        # Corresponding restoration exists
        restore_exists = restore_code in meter_events

        # Keep only if occurred but never restored
        if occur_exists and not restore_exists:

            # Get occurrence rows only
            occur_rows = group[group[event_col] == occur_code]

            final_rows.append(occur_rows)

# ==========================================================
# OUTPUT
# ==========================================================
if final_rows:
    result = pd.concat(final_rows)

    # Optional sorting
    result = result.sort_values(by=[meter_col, date_col])

    # Remove duplicate rows if any
    result = result.drop_duplicates()

    # Save
    result.to_csv(output_file, index=False)

    print(f"Done! Output saved as: {output_file}")
    print(f"Total pending meters: {result[meter_col].nunique()}")

else:
    print("No pending occurrence events found.")