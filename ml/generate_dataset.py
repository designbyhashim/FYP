
import numpy as np
import pandas as pd
from pathlib import Path

# Reproducible random generator
rng = np.random.default_rng(42)

# Number of synthetic student records
TOTAL_STUDENTS = 500

# Generate student academic information
matric = np.clip(rng.normal(68, 12, TOTAL_STUDENTS), 30, 100)
intermediate = np.clip(rng.normal(65, 13, TOTAL_STUDENTS), 30, 100)
degree_percentage = np.clip(rng.normal(67, 11, TOTAL_STUDENTS), 35, 100)

# Degree information
degree_type = rng.choice(
    ["ADP", "BS", "Masters"],
    size=TOTAL_STUDENTS,
    p=[0.25, 0.60, 0.15]
)

# Employability information
employability_score = rng.uniform(20, 100, TOTAL_STUDENTS)

internships = rng.integers(0, 6, TOTAL_STUDENTS)
projects = rng.integers(0, 11, TOTAL_STUDENTS)

communication = rng.integers(1, 6, TOTAL_STUDENTS)
technical = rng.integers(1, 6, TOTAL_STUDENTS)

backlogs = rng.integers(0, 6, TOTAL_STUDENTS)
work_experience = np.round(
    rng.uniform(0, 8, TOTAL_STUDENTS), 1
)

training = rng.choice(
    ["Yes", "No"],
    size=TOTAL_STUDENTS,
    p=[0.55, 0.45]
)

# Create a placement probability for synthetic testing
degree_bonus = np.select(
    [
        degree_type == "ADP",
        degree_type == "BS",
        degree_type == "Masters"
    ],
    [0.0, 0.15, 0.20]
)

logit = (
    -0.4
    + 0.025 * (matric - 60)
    + 0.025 * (intermediate - 60)
    + 0.035 * (degree_percentage - 60)
    + 0.035 * (employability_score - 50)
    + 0.30 * internships
    + 0.12 * projects
    + 0.25 * (communication - 3)
    + 0.30 * (technical - 3)
    - 0.40 * backlogs
    + 0.15 * work_experience
    + 0.40 * (training == "Yes")
    + degree_bonus
)

probability = 1 / (1 + np.exp(-logit))

# Generate binary placement outcomes
placement_status = rng.binomial(1, probability)

# Create dataset
df = pd.DataFrame({
    "Matric_Percentage": np.round(matric, 2),
    "Intermediate_Percentage": np.round(intermediate, 2),
    "Degree_Type": degree_type,
    "Degree_Percentage": np.round(degree_percentage, 2),
    "Employability_Test_Score": np.round(employability_score, 2),
    "Internships": internships,
    "Completed_Projects": projects,
    "Communication_Skills": communication,
    "Technical_Skills": technical,
    "Backlogs": backlogs,
    "Work_Experience": work_experience,
    "Employability_Training": training,
    "Placement_Status": placement_status
})

# Save CSV in the project data folder
project_folder = Path(__file__).resolve().parent.parent
data_folder = project_folder / "data"

data_folder.mkdir(parents=True, exist_ok=True)

output_file = data_folder / "placement_dataset.csv"

df.to_csv(output_file, index=False)

# Display dataset information
print("\nGraduPredict Dataset Created Successfully!")
print("------------------------------------------")
print("Total Students:", len(df))
print("Total Features:", len(df.columns) - 1)
print("Target Column: Placement_Status")

print("\nPlacement Distribution:")
print(df["Placement_Status"].value_counts())

print("\nFirst Five Records:")
print(df.head())

print("\nDataset saved at:")
print(output_file)
