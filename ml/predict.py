
import joblib
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "ml" / "saved_models"

# Load saved models and preprocessing pipeline
preprocessor = joblib.load(MODEL_DIR / "preprocessor.joblib")
logistic_model = joblib.load(MODEL_DIR / "logistic_model.joblib")
decision_model = joblib.load(MODEL_DIR / "decision_model.joblib")


def predict_student(student_data):

    # Keep only the features used during model training
    features = {
        "Matric_Percentage": student_data["Matric_Percentage"],
        "Intermediate_Percentage": student_data["Intermediate_Percentage"],
        "Degree_Type": student_data["Degree_Type"],
        "Degree_Percentage": student_data["Degree_Percentage"],
        "Employability_Test_Score": student_data["Employability_Test_Score"],
        "Internships": student_data["Internships"],
        "Completed_Projects": student_data["Completed_Projects"],
        "Communication_Skills": student_data["Communication_Skills"],
        "Technical_Skills": student_data["Technical_Skills"],
        "Backlogs": student_data["Backlogs"],
        "Work_Experience": student_data["Work_Experience"],
        "Employability_Training": student_data["Employability_Training"]
    }

    input_df = pd.DataFrame([features])

    # Apply the same preprocessing used during model training
    processed_data = preprocessor.transform(input_df)

    # Get predictions
    lr_prediction = int(logistic_model.predict(processed_data)[0])
    dt_prediction = int(decision_model.predict(processed_data)[0])

    # Get probability of placement (class 1)
    lr_class_index = list(logistic_model.classes_).index(1)
    dt_class_index = list(decision_model.classes_).index(1)

    lr_probability = float(
        logistic_model.predict_proba(processed_data)[0][lr_class_index]
    )

    dt_probability = float(
        decision_model.predict_proba(processed_data)[0][dt_class_index]
    )

    # Risk category based on primary Logistic Regression probability
    if lr_probability >= 0.70:
        risk_level = "Low"
    elif lr_probability >= 0.45:
        risk_level = "Medium"
    else:
        risk_level = "High"

    return {
        "logistic_prediction": lr_prediction,
        "logistic_probability": lr_probability,
        "decision_tree_prediction": dt_prediction,
        "decision_tree_probability": dt_probability,
        "disagreement": lr_prediction != dt_prediction,
        "risk_level": risk_level
    }
