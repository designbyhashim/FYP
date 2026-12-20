
from pathlib import Path

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "data" / "placement_dataset.csv"
MODEL_DIR = BASE_DIR / "ml" / "saved_models"

PREPROCESSOR_PATH = MODEL_DIR / "preprocessor.joblib"
LOGISTIC_MODEL_PATH = MODEL_DIR / "logistic_model.joblib"
DECISION_MODEL_PATH = MODEL_DIR / "decision_model.joblib"


# --------------------------------------------------
# MODEL FEATURES
# --------------------------------------------------

FEATURE_COLUMNS = [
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

TARGET_COLUMN = "Placement_Status"


# --------------------------------------------------
# HELPER: EVALUATION METRICS
# --------------------------------------------------

def calculate_metrics(y_true, y_pred):

    return {
        "Accuracy": accuracy_score(y_true, y_pred),
        "Precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "Recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "F1 Score": f1_score(
            y_true, y_pred, zero_division=0
        ),
        "Predicted Positive Rate": (y_pred == 1).mean()
    }


# --------------------------------------------------
# MAIN RESEARCH EVALUATION
# --------------------------------------------------

def get_research_results():

    # Check required files
    required_files = [
        DATASET_PATH,
        PREPROCESSOR_PATH,
        LOGISTIC_MODEL_PATH,
        DECISION_MODEL_PATH
    ]

    for file_path in required_files:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required project file not found: {file_path}"
            )

    # Load dataset and trained models
    df = pd.read_csv(DATASET_PATH)

    preprocessor = joblib.load(PREPROCESSOR_PATH)
    logistic_model = joblib.load(LOGISTIC_MODEL_PATH)
    decision_model = joblib.load(DECISION_MODEL_PATH)

    # Validate dataset columns
    missing_columns = [
        column
        for column in FEATURE_COLUMNS + [TARGET_COLUMN]
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Dataset is missing columns: {missing_columns}"
        )

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN].astype(int)

    # Recreate the same train/test split used during training
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    # Transform test data using the saved preprocessor
    X_test_processed = preprocessor.transform(X_test)

    # Model predictions
    logistic_predictions = logistic_model.predict(
        X_test_processed
    )

    decision_predictions = decision_model.predict(
        X_test_processed
    )

    # Probability of placement (class 1)
    logistic_probabilities = logistic_model.predict_proba(
        X_test_processed
    )[:, 1]

    # Calculate standard model metrics
    logistic_metrics = calculate_metrics(
        y_test,
        logistic_predictions
    )

    decision_metrics = calculate_metrics(
        y_test,
        decision_predictions
    )

    # Confusion matrices
    logistic_cm = confusion_matrix(
        y_test,
        logistic_predictions,
        labels=[0, 1]
    )

    decision_cm = confusion_matrix(
        y_test,
        decision_predictions,
        labels=[0, 1]
    )

    # Model disagreement
    disagreement_count = (
        logistic_predictions != decision_predictions
    ).sum()

    disagreement_rate = (
        disagreement_count / len(y_test)
    )

    # --------------------------------------------------
    # THRESHOLD ANALYSIS: 0.30 TO 0.70
    # --------------------------------------------------

    threshold_results = []

    for threshold in [
        0.30, 0.35, 0.40, 0.45, 0.50,
        0.55, 0.60, 0.65, 0.70
    ]:

        threshold_predictions = (
            logistic_probabilities >= threshold
        ).astype(int)

        metrics = calculate_metrics(
            y_test,
            threshold_predictions
        )

        threshold_results.append({
            "Threshold": threshold,
            "Accuracy": metrics["Accuracy"],
            "Precision": metrics["Precision"],
            "Recall": metrics["Recall"],
            "F1 Score": metrics["F1 Score"],
            "Predicted Positive Rate": metrics[
                "Predicted Positive Rate"
            ]
        })

    threshold_df = pd.DataFrame(threshold_results)

    # Return all research results
    return {
        "dataset_rows": len(df),
        "training_records": len(X_train),
        "testing_records": len(X_test),
        "class_0_count": int((y_test == 0).sum()),
        "class_1_count": int((y_test == 1).sum()),

        "logistic_metrics": logistic_metrics,
        "decision_metrics": decision_metrics,

        "logistic_confusion_matrix": logistic_cm,
        "decision_confusion_matrix": decision_cm,

        "disagreement_count": int(disagreement_count),
        "disagreement_rate": disagreement_rate,

        "threshold_analysis": threshold_df
    }
