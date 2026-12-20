
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "placement_dataset.csv"

# Expected columns
EXPECTED_COLUMNS = [
    "Matric_Percentage",
    "Intermediate_Percentage",
    "Degree_Type",
    "Degree_Percentage",
    "Employability_Test_Score",
    "Internships",
    "Completed_Projects",
    "Communication_Skills",
    "Technical_Skills",
    "Backlogs",
    "Work_Experience",
    "Employability_Training",
    "Placement_Status"
]

# Load dataset
if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATA_FILE}\n"
        "Run python ml/generate_dataset.py first."
    )

df = pd.read_csv(DATA_FILE)

print("\n===== GRADUPREDICT DATASET INSPECTION =====")

# 1. Dataset dimensions
print("\nDataset Shape:", df.shape)

# 2. Check missing columns
missing_columns = set(EXPECTED_COLUMNS) - set(df.columns)

if missing_columns:
    raise ValueError(
        f"Missing columns: {missing_columns}"
    )

if len(df) < 3:
    raise ValueError("Dataset must contain at least 3 records.")

# Keep only expected columns in the correct order
df = df[EXPECTED_COLUMNS].copy()

# 3. Missing values
print("\nMissing Values:")
print(df.isnull().sum())

# 4. Duplicate records
duplicates = df.duplicated().sum()
print("\nDuplicate Records:", duplicates)

df = df.drop_duplicates().copy()

# 5. Numeric columns
numeric_ranges = {
    "Matric_Percentage": (0, 100),
    "Intermediate_Percentage": (0, 100),
    "Degree_Percentage": (0, 100),
    "Employability_Test_Score": (0, 100),
    "Internships": (0, 10),
    "Completed_Projects": (0, 20),
    "Communication_Skills": (1, 5),
    "Technical_Skills": (1, 5),
    "Backlogs": (0, 10),
    "Work_Experience": (0, 20),
    "Placement_Status": (0, 1)
}

for column, (minimum, maximum) in numeric_ranges.items():

    df[column] = pd.to_numeric(
        df[column], errors="coerce"
    )

    invalid = (
        df[column].notna()
        & ~df[column].between(minimum, maximum)
    )

    if invalid.any():
        print(
            f"Invalid values in {column}:",
            invalid.sum()
        )
        raise ValueError(
            f"{column} contains out-of-range values."
        )

# 6. Integer columns
integer_columns = [
    "Internships",
    "Completed_Projects",
    "Communication_Skills",
    "Technical_Skills",
    "Backlogs",
    "Placement_Status"
]

for column in integer_columns:
    valid = df[column].dropna()

    if not valid.mod(1).eq(0).all():
        raise ValueError(
            f"{column} must contain whole numbers."
        )

# 7. Categorical validation
allowed_degrees = ["ADP", "BS", "Masters"]
allowed_training = ["Yes", "No"]

if not df["Degree_Type"].dropna().isin(
    allowed_degrees
).all():
    raise ValueError("Invalid Degree_Type values.")

if not df["Employability_Training"].dropna().isin(
    allowed_training
).all():
    raise ValueError("Invalid Employability_Training values.")

# 8. Target validation
if df["Placement_Status"].isna().any():
    raise ValueError("Target column contains missing values.")

if not set(df["Placement_Status"].unique()).issubset({0, 1}):
    raise ValueError("Target must contain only 0 and 1.")

# 9. Final report
print("\nFinal Dataset Shape:", df.shape)

print("\nPlacement Distribution:")
print(df["Placement_Status"].value_counts())

print("\nFinal Missing Values:")
print(df.isnull().sum())

print("\n===== VALIDATION COMPLETED =====")
