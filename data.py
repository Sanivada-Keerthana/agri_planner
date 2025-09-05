import pandas as pd

# --------------------------
# Load CSV files
# --------------------------
file1 = "clean_output.csv"  # contains State, District, Year, crop, Season, etc.
file2 = "msp.csv"  # contains crop, season, base_profit_per_ha, etc.

df1 = pd.read_csv(file1)
df2 = pd.read_csv(file2)

# --------------------------
# Clean column names and key columns
# --------------------------
# Strip whitespace and lowercase for merge columns
df1['crop'] = df1['crop'].astype(str).str.strip().str.lower()


df2['crop'] = df2['crop'].astype(str).str.strip().str.lower()


# --------------------------
# Merge CSVs (outer join)
# --------------------------
merged_df = pd.merge(
    df1,
    df2,
    left_on=['crop'],
    right_on=['crop'],
    how='outer'
)



# --------------------------
# Optional: fill missing values
# --------------------------
merged_df = merged_df.fillna("N/A")  # or fillna(0) for numeric columns

# --------------------------
# Save as Excel
# --------------------------
merged_df.to_excel("merged_output2.xlsx", index=False)
print("✅ Merge complete! Saved as 'merged_output.xlsx'")