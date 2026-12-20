"""Explain a prediction using the Logistic Regression coefficients."""

import pandas as pd

from ml.predict import logistic_model, predict_student, preprocessor

LABELS = {
    "Matric_Percentage": "Matric",
    "Intermediate_Percentage": "Intermediate",
    "Degree_Type": "Degree type",
    "Degree_Percentage": "Degree percentage",
    "Employability_Test_Score": "Test score",
    "Internships": "Internships",
    "Completed_Projects": "Projects",
    "Communication_Skills": "Communication",
    "Technical_Skills": "Technical skills",
    "Backlogs": "Backlogs",
    "Work_Experience": "Work experience",
    "Employability_Training": "Training",
}


def explain_prediction(student_data, top=6):
    """Return the strongest (label, effect) pairs.

    Numeric inputs are standardised, so an effect is measured against the
    average training student. Negative lowers the estimate, positive raises it.
    """
    row = pd.DataFrame([{name: student_data[name] for name in LABELS}])
    effects = preprocessor.transform(row)[0] * logistic_model.coef_[0]

    totals = dict.fromkeys(LABELS, 0.0)
    for column, effect in zip(preprocessor.get_feature_names_out(), effects):
        # "numeric__Backlogs" or "categorical__Degree_Type_BS"
        source = column.split("__", 1)[1]
        name = next(n for n in LABELS if source == n or source.startswith(n + "_"))
        totals[name] += float(effect)

    ranked = sorted(totals.items(), key=lambda item: abs(item[1]), reverse=True)
    return [(LABELS[name], effect) for name, effect in ranked[:top]]


def best_changes(student_data, top=3):
    """Return the (description, gain) pairs that raise the estimate most.

    Each change is tried on its own by predicting again, so a gain describes
    the model's behaviour. It does not prove that the change causes placement.
    """
    s = student_data
    options = []
    if s["Backlogs"] > 0:
        options.append(("Clear one backlog", {"Backlogs": s["Backlogs"] - 1}))
    if s["Internships"] < 20:
        options.append(("Complete one more internship", {"Internships": s["Internships"] + 1}))
    if s["Completed_Projects"] < 50:
        options.append(("Finish one more project", {"Completed_Projects": s["Completed_Projects"] + 1}))
    if s["Work_Experience"] <= 49.5:
        options.append(("Gain six more months of work experience", {"Work_Experience": s["Work_Experience"] + 0.5}))
    if s["Employability_Training"] == "No":
        options.append(("Take employability training", {"Employability_Training": "Yes"}))
    if s["Employability_Test_Score"] <= 90:
        score = s["Employability_Test_Score"] + 10
        options.append((f"Raise the test score by 10, to {score:g}", {"Employability_Test_Score": score}))
    for name, label in [("Communication_Skills", "communication"), ("Technical_Skills", "technical skills")]:
        if s[name] < 5:
            options.append((f"Improve {label} from {s[name]} to {s[name] + 1}", {name: s[name] + 1}))

    now = predict_student(s)["logistic_probability"]
    gains = [(text, predict_student({**s, **change})["logistic_probability"] - now) for text, change in options]
    gains = [item for item in gains if item[1] >= 0.005]
    return sorted(gains, key=lambda item: item[1], reverse=True)[:top]
