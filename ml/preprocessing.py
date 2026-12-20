import pandas as pd
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data" / "placement_dataset.csv"

MODEL_DIR = BASE_DIR / "ml" / "saved_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Features used for prediction
NUMERIC_FEATURES = [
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

CATEGORICAL_FEATURES = [
    "Degree_Type",
    "Employability_Training"
]

TARGET = "Placement_Status"


def prepare_dataset():

    print("\n===== GRADUPREDICT PREPROCESSING =====")

    # Load dataset
    df = pd.read_csv(DATA_FILE).drop_duplicates().copy()

    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = df[TARGET]

    # Check target distribution
    if y.nunique() != 2:
        raise ValueError(
            "Both placement classes (0 and 1) are required."
        )

    if y.value_counts().min() < 2:
        raise ValueError(
            "Each placement class needs at least 2 records."
        )

    # Numerical preprocessing
    numeric_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    # Categorical preprocessing
    categorical_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    # Combine preprocessing
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
            ("categorical", categorical_pipeline,
             CATEGORICAL_FEATURES)
        ]
    )

    # Split before fitting preprocessing to avoid data leakage
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    # Fit only on training data
    X_train_processed = preprocessor.fit_transform(X_train)

    # Apply same transformations to testing data
    X_test_processed = preprocessor.transform(X_test)

    # Save fitted preprocessing object
    joblib.dump(
        preprocessor,
        MODEL_DIR / "preprocessor.joblib"
    )

    print("\nDataset Preprocessing Completed!")

    print("\nTraining Records:", len(X_train))
    print("Testing Records:", len(X_test))

    print("\nTraining Features Shape:",
          X_train_processed.shape)

    print("Testing Features Shape:",
          X_test_processed.shape)

    print("\nTraining Placement Distribution:")
    print(y_train.value_counts())

    print("\nTesting Placement Distribution:")
    print(y_test.value_counts())

    print("\nPreprocessor saved successfully.")

    return (
        X_train_processed,
        X_test_processed,
        y_train,
        y_test,
        preprocessor
    )


if __name__ == "__main__":
    prepare_dataset()