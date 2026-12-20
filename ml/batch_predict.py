
import pandas as pd

from ml.predict import predict_student


# ==================================================
# REQUIRED EXCEL COLUMNS
# ==================================================

REQUIRED_COLUMNS = [
    "Student_Name",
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
    "Employability_Training"
]


# ==================================================
# NUMERIC COLUMNS
# ==================================================

NUMERIC_COLUMNS = [
    "Matric_Percentage",
    "Intermediate_Percentage",
    "Degree_Percentage",
    "Employability_Test_Score",
    "Internships",
    "Completed_Projects",
    "Communication_Skills",
    "Technical_Skills",
    "Backlogs",
    "Work_Experience"
]


# ==================================================
# VALIDATE STUDENT DATA
# ==================================================

def validate_student_data(df):

    # Check empty Excel file
    if df.empty:

        raise ValueError(
            "The Excel file contains no student records."
        )

    # Check required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "Missing required columns: "
            + ", ".join(missing_columns)
        )

    # Keep only required columns
    df = df[REQUIRED_COLUMNS].copy()

    # Remove completely empty rows
    df = df.dropna(how="all")

    # Require at least 3 students
    if len(df) < 3:

        raise ValueError(
            "Please upload at least 3 complete student records."
        )

    # Check missing values
    if df.isnull().any().any():

        missing_columns = df.columns[
            df.isnull().any()
        ].tolist()

        raise ValueError(
            "Missing values found in: "
            + ", ".join(missing_columns)
        )

    # Validate student names
    df["Student_Name"] = (
        df["Student_Name"]
        .astype(str)
        .str.strip()
    )

    if (df["Student_Name"] == "").any():

        raise ValueError(
            "Student names cannot be empty."
        )

    # Convert numeric columns
    for column in NUMERIC_COLUMNS:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        if df[column].isnull().any():

            raise ValueError(
                f"Invalid numeric values in {column}."
            )

    # Check percentage ranges
    percentage_columns = [
        "Matric_Percentage",
        "Intermediate_Percentage",
        "Degree_Percentage",
        "Employability_Test_Score"
    ]

    for column in percentage_columns:

        if not df[column].between(0, 100).all():

            raise ValueError(
                f"{column} must be between 0 and 100."
            )

    # Check whole-number fields
    integer_columns = [
        "Internships",
        "Completed_Projects",
        "Communication_Skills",
        "Technical_Skills",
        "Backlogs"
    ]

    for column in integer_columns:

        if not (df[column] % 1 == 0).all():

            raise ValueError(
                f"{column} must contain whole numbers."
            )

    # Check allowed ranges
    ranges = {

        "Internships": (0, 20),

        "Completed_Projects": (0, 50),

        "Communication_Skills": (1, 5),

        "Technical_Skills": (1, 5),

        "Backlogs": (0, 30),

        "Work_Experience": (0, 50)

    }

    for column, limits in ranges.items():

        if not df[column].between(
            limits[0],
            limits[1]
        ).all():

            raise ValueError(
                f"{column} must be between "
                f"{limits[0]} and {limits[1]}."
            )

    # Validate Degree Type
    df["Degree_Type"] = (
        df["Degree_Type"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    if not df["Degree_Type"].isin(
        ["ADP", "BS", "MASTERS"]
    ).all():

        raise ValueError(
            "Degree_Type must be ADP, BS, or Masters."
        )

    # Keep expected model category spelling
    df["Degree_Type"] = df["Degree_Type"].map({
        "ADP": "ADP",
        "BS": "BS",
        "MASTERS": "Masters"
    })

    # Validate Employability Training
    df["Employability_Training"] = (
        df["Employability_Training"]
        .astype(str)
        .str.strip()
        .str.title()
    )

    if not df["Employability_Training"].isin(
        ["Yes", "No"]
    ).all():

        raise ValueError(
            "Employability_Training must be Yes or No."
        )

    return df.reset_index(drop=True)


# ==================================================
# PROCESS BATCH PREDICTIONS
# ==================================================

def process_batch(uploaded_file):

    # Read uploaded Excel file
    df = pd.read_excel(uploaded_file)

    # Validate uploaded student records
    df = validate_student_data(df)

    results = []

    # Generate prediction for every student
    for _, row in df.iterrows():

        student_data = row.to_dict()

        prediction = predict_student(
            student_data
        )

        # Combine student information and predictions
        result_row = student_data.copy()

        result_row.update({

            "Logistic_Prediction":
                prediction["logistic_prediction"],

            "Logistic_Probability":
                prediction["logistic_probability"],

            "Decision_Tree_Prediction":
                prediction["decision_tree_prediction"],

            "Decision_Tree_Probability":
                prediction["decision_tree_probability"],

            "Model_Disagreement":
                prediction["disagreement"],

            "Risk_Level":
                prediction["risk_level"]

        })

        results.append(result_row)

    return pd.DataFrame(results)
