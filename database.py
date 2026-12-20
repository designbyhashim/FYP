
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gradu_predict.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    # User accounts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'teacher')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Prediction history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            student_email TEXT,
            matric_percentage REAL,
            intermediate_percentage REAL,
            degree_type TEXT,
            degree_percentage REAL,
            employability_test_score REAL,
            internships INTEGER,
            completed_projects INTEGER,
            communication_skills INTEGER,
            technical_skills INTEGER,
            backlogs INTEGER,
            work_experience REAL,
            employability_training TEXT,
            logistic_probability REAL,
            logistic_prediction INTEGER,
            decision_tree_probability REAL,
            decision_tree_prediction INTEGER,
            disagreement INTEGER,
            risk_level TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


def save_prediction(user_id, student_email, student_data, result):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO predictions (
            user_id,
            student_name,
            student_email,
            matric_percentage,
            intermediate_percentage,
            degree_type,
            degree_percentage,
            employability_test_score,
            internships,
            completed_projects,
            communication_skills,
            technical_skills,
            backlogs,
            work_experience,
            employability_training,
            logistic_probability,
            logistic_prediction,
            decision_tree_probability,
            decision_tree_prediction,
            disagreement,
            risk_level
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        student_data["Student_Name"],
        student_email,
        student_data["Matric_Percentage"],
        student_data["Intermediate_Percentage"],
        student_data["Degree_Type"],
        student_data["Degree_Percentage"],
        student_data["Employability_Test_Score"],
        student_data["Internships"],
        student_data["Completed_Projects"],
        student_data["Communication_Skills"],
        student_data["Technical_Skills"],
        student_data["Backlogs"],
        student_data["Work_Experience"],
        student_data["Employability_Training"],
        result["logistic_probability"],
        result["logistic_prediction"],
        result["decision_tree_probability"],
        result["decision_tree_prediction"],
        int(result["disagreement"]),
        result["risk_level"]
    ))

    prediction_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return prediction_id
def get_student_predictions(user_id):
    import pandas as pd

    conn = get_connection()

    try:
        query = """
            SELECT
                id,
                student_name,
                degree_type,
                logistic_probability,
                logistic_prediction,
                decision_tree_probability,
                decision_tree_prediction,
                disagreement,
                risk_level,
                created_at
            FROM predictions
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(user_id,)
        )

        df.columns = [
            "Record ID",
            "Student Name",
            "Degree Type",
            "Logistic Probability",
            "Logistic Prediction",
            "Decision Tree Probability",
            "Decision Tree Prediction",
            "Model Disagreement",
            "Risk Level",
            "Prediction Date"
        ]

        # Older records were saved as "Low Risk" etc.; show them as "Low"
        df["Risk Level"] = df["Risk Level"].str.removesuffix(" Risk")

        return df

    finally:
        conn.close()


def get_teacher_predictions(teacher_id):
    import pandas as pd

    conn = get_connection()

    try:
        query = """
            SELECT
                id,
                student_name,
                student_email,
                degree_type,
                logistic_probability,
                logistic_prediction,
                decision_tree_probability,
                decision_tree_prediction,
                disagreement,
                risk_level,
                created_at
            FROM predictions
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(teacher_id,)
        )

        return df

    finally:
        conn.close()
