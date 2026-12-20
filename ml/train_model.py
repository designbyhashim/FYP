
import pandas as pd
import joblib

from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from preprocessing import prepare_dataset

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "ml" / "saved_models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Load preprocessed dataset
X_train, X_test, y_train, y_test, preprocessor = (
    prepare_dataset()
)

# Model 1: Logistic Regression
logistic_model = LogisticRegression(
    max_iter=1000,
    class_weight=None,
    random_state=42
)

logistic_model.fit(X_train, y_train)

# Model 2: Shallow Decision Tree
decision_model = DecisionTreeClassifier(
    max_depth=3,
    random_state=42
)

decision_model.fit(X_train, y_train)


def evaluate_model(model, X_test, y_test, name):

    predictions = model.predict(X_test)

    print(f"\n===== {name} =====")

    print(
        "Accuracy:",
        round(accuracy_score(y_test, predictions), 4)
    )

    print(
        "Precision:",
        round(precision_score(
            y_test, predictions, zero_division=0
        ), 4)
    )

    print(
        "Recall:",
        round(recall_score(
            y_test, predictions, zero_division=0
        ), 4)
    )

    print(
        "F1 Score:",
        round(f1_score(
            y_test, predictions, zero_division=0
        ), 4)
    )

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    print("\nClassification Report:")
    print(classification_report(
        y_test, predictions, zero_division=0
    ))

    return predictions


# Evaluate both models
lr_predictions = evaluate_model(
    logistic_model,
    X_test,
    y_test,
    "LOGISTIC REGRESSION"
)

dt_predictions = evaluate_model(
    decision_model,
    X_test,
    y_test,
    "DECISION TREE"
)

# Save trained models
joblib.dump(
    logistic_model,
    MODEL_DIR / "logistic_model.joblib"
)

joblib.dump(
    decision_model,
    MODEL_DIR / "decision_model.joblib"
)

# Calculate disagreement
disagreements = (lr_predictions != dt_predictions).sum()

disagreement_rate = disagreements / len(y_test)

print("\n===== MODEL COMPARISON =====")

print("Total Test Records:", len(y_test))
print("Disagreements:", disagreements)

print(
    "Disagreement Rate:",
    round(disagreement_rate * 100, 2), "%"
)

print("\nBoth models saved successfully!")

print("Saved in:", MODEL_DIR)
