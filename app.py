import io
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

import ui
from auth import login_user, register_user, reset_login_attempts
from database import get_student_predictions, initialize_database, save_prediction
from ml.batch_predict import REQUIRED_COLUMNS, process_batch
from ml.explain import best_changes, explain_prediction
from ml.predict import predict_student
from ml.research import get_research_results
from password_reset import request_password_reset, reset_user_password

EXCEL_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title="GraduPredict", layout="wide")


# ==================================================
# HELPERS
# ==================================================

def page():
    """Keep every page to one readable column width."""
    return st.container(width=1000, gap="medium")


def excel_bytes(sheets):
    """sheets: {sheet name: (dataframe, include index)}"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, (frame, index) in sheets.items():
            frame.to_excel(writer, sheet_name=name, index=index)
    return output.getvalue()


def readable_history(history):
    """Turn stored 0/1 values into words for display."""
    frame = history.copy()
    for column in ["Logistic Prediction", "Decision Tree Prediction"]:
        frame[column] = frame[column].map({1: "Likely placed", 0: "At risk"})
    frame["Model Disagreement"] = frame["Model Disagreement"].map({1: "Yes", 0: "No"})
    return frame


def records_table(frame):
    front = ["Student Name", "Risk Level", "Logistic Probability", "Decision Tree Probability"]
    frame = frame[front + [name for name in frame.columns if name not in front]]
    st.dataframe(frame, width="stretch", hide_index=True, column_config={
        name: st.column_config.ProgressColumn(name, format="percent", min_value=0, max_value=1)
        for name in ["Logistic Probability", "Decision Tree Probability"]
    })


# ==================================================
# SIGN IN
# ==================================================

def login_form():
    with st.form("login_form", border=False):
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary", width="stretch")

    if submitted:
        if not email.strip() or not password:
            st.error("Enter your email and password.")
        else:
            user = login_user(email.strip().lower(), password)
            if user:
                st.session_state.user = user
                st.rerun()
            st.error(
                "That email and password don't match. After 5 failed attempts, "
                "an account is locked for 15 minutes."
            )


def password_reset_form():
    with st.expander("Forgot your password?"):
        with st.form("request_reset_form", border=False):
            email = st.text_input("Registered email address", key="reset_email_input")
            send = st.form_submit_button("Send verification code", width="stretch")

        if send:
            if not email.strip():
                st.error("Enter your registered email address.")
            else:
                with st.spinner("Sending the code"):
                    success, message = request_password_reset(email.strip().lower())
                if success:
                    st.session_state.password_reset_email = email.strip().lower()
                else:
                    st.error(message)

        reset_email = st.session_state.get("password_reset_email")
        if not reset_email:
            return

        st.info(f"We sent a six-digit code to {reset_email}. It expires in 10 minutes.")
        with st.form("verify_reset_form", border=False):
            code = st.text_input("Six-digit code", max_chars=6)
            new = st.text_input("New password", type="password", help="At least 8 characters")
            confirm = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("Change password", width="stretch")

        if submitted:
            if new != confirm:
                st.error("The two passwords don't match.")
                return
            success, message = reset_user_password(reset_email, code.strip(), new)
            if success:
                reset_login_attempts(reset_email)
                st.session_state.pop("password_reset_email", None)
                st.success("Password changed. You can now log in.")
            else:
                st.error(message)


def registration_form():
    # Outside the form, so the teacher code box appears as soon as it is needed
    role = st.segmented_control(
        "I am a", ["student", "teacher"], default="student",
        format_func=str.title, key="register_role"
    ) or "student"

    with st.form("registration_form", border=False):
        name = st.text_input("Full name")
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password", help="At least 8 characters")
        confirm = st.text_input("Confirm password", type="password")
        code = ""
        if role == "teacher":
            code = st.text_input(
                "Teacher access code", type="password",
                help="Your administrator gives you this code."
            )
        submitted = st.form_submit_button("Create account", type="primary", width="stretch")

    if submitted:
        if not name.strip() or not email.strip():
            st.error("Enter your full name and email address.")
        elif len(password) < 8:
            st.error("Use at least 8 characters for your password.")
        elif password != confirm:
            st.error("The two passwords don't match.")
        else:
            success, message = register_user(
                name.strip(), email.strip().lower(), password, role, teacher_code=code
            )
            if success:
                st.success("Account created. You can now log in.")
            else:
                st.error(message)


def sign_in_page():
    with st.container(horizontal_alignment="center"), page():
        intro, forms = st.columns([1.15, 1], gap="large")
        with intro:
            ui.brand()
            ui.heading(
                "How far up the hill are you?",
                "Answer 12 quick questions to estimate your placement chances, "
                "then see which changes would move you closer to the top."
            )
            # Hidden on phones so the log in form is on the first screen
            with st.container(key="example"):
                ui.climb(0.62, "Medium", animate=True)
                st.caption("Example result. Yours will depend on your own answers.")
        with forms:
            login_tab, register_tab = st.tabs(["Log in", "Create account"])
            with login_tab:
                login_form()
                password_reset_form()
            with register_tab:
                registration_form()


# ==================================================
# NEW PREDICTION
# ==================================================

# (key, label, hint shown in the empty box, kind, maximum or options)
STUDENT_STEP = ("Student", [
    ("Student_Name", "Student name", "", "text", None),
    ("Student_Email", "Student email (optional)", "", "optional", None),
])
STEPS = [
    ("Academic", [
        ("Matric_Percentage", "Matric percentage", "", "decimal", 100),
        ("Intermediate_Percentage", "Intermediate percentage", "", "decimal", 100),
        ("Degree_Type", "Degree type", "", "choice", ["ADP", "BS", "Masters"]),
        ("Degree_Percentage", "Degree percentage", "Current or final percentage", "decimal", 100),
        ("Backlogs", "Backlogs", "Courses still to clear. Enter 0 if none.", "whole", 30),
    ]),
    ("Experience", [
        ("Internships", "Internships completed", "", "whole", 20),
        ("Completed_Projects", "Projects completed", "Coursework, freelance or personal", "whole", 50),
        ("Work_Experience", "Work experience in years", "Use 0.5 for six months", "decimal", 50),
        ("Employability_Training", "Employability training taken", "", "choice", ["Yes", "No"]),
    ]),
    ("Skills", [
        ("Employability_Test_Score", "Employability test score", "Out of 100", "decimal", 100),
        ("Communication_Skills", "Communication skills, from 1 (beginner) to 5 (excellent)", "", "choice", [1, 2, 3, 4, 5]),
        ("Technical_Skills", "Technical skills, from 1 (beginner) to 5 (excellent)", "", "choice", [1, 2, 3, 4, 5]),
    ]),
]


def draw_field(field, draft):
    key, label, note, kind, limit = field
    widget = f"field_{key}"
    note = note or None

    if kind in ("text", "optional"):
        return st.text_input(label, value=draft.get(key, ""), key=widget)
    if kind == "choice":
        return st.segmented_control(
            label, limit, default=draft.get(key), key=widget, width="stretch"
        )
    if kind == "whole":
        return st.number_input(
            label, min_value=0, max_value=limit, value=draft.get(key), step=1, key=widget, placeholder=note
        )
    return st.number_input(
        label, min_value=0.0, max_value=float(limit), value=draft.get(key),
        step=0.5, format="%g", key=widget, placeholder=note
    )


def missing_message(field):
    _, label, _, kind, _ = field
    label = label.split(",")[0].lower()
    return f"Choose an option for {label}" if kind == "choice" else f"Enter {label}"


def go_to_step(step):
    st.session_state.step = step
    st.session_state.step_errors = {}
    st.rerun()


def prediction_form(user):
    teacher = user["role"] == "teacher"
    steps = ([STUDENT_STEP] if teacher else []) + STEPS
    step = st.session_state.setdefault("step", 0)
    draft = st.session_state.setdefault("draft", {})
    errors = st.session_state.setdefault("step_errors", {})
    last = step == len(steps) - 1

    if teacher:
        ui.heading("Predict for one student", "Add the student's details one short step at a time.")
    else:
        ui.heading(
            "Check your placement readiness",
            "Three short steps. You can go back and change any answer, before or after your result."
        )
    ui.steps([name for name, _ in steps], step)

    fields = steps[step][1]
    if errors:
        count = len(errors)
        st.error(
            f"{count} answer{'s are' if count > 1 else ' is'} missing. "
            "Look for the red text below. Your other answers are kept."
        )
    values = {}
    with st.form(f"step_{step}", border=False):
        for start in range(0, len(fields), 2):
            for column, field in zip(st.columns(2, gap="medium"), fields[start:start + 2]):
                with column:
                    values[field[0]] = draw_field(field, draft)
                    if field[0] in errors:
                        ui.field_error(errors[field[0]])
        with st.container(horizontal=True):
            forward = st.form_submit_button("See the result" if last else "Continue", type="primary")
            back = st.form_submit_button("Back") if step else False

    if not (forward or back):
        return

    # Streamlit forgets fields that are no longer on screen, so keep the answers here
    draft.update(values)

    if back:
        go_to_step(step - 1)

    missing = {
        field[0]: missing_message(field) for field in fields
        if field[3] != "optional" and (
            values[field[0]] is None or (field[3] == "text" and not values[field[0]].strip())
        )
    }
    if missing:
        st.session_state.step_errors = missing
        st.rerun()
    if not last:
        go_to_step(step + 1)

    student = {name: draft[name] for name in REQUIRED_COLUMNS if name != "Student_Name"}
    student["Student_Name"] = draft["Student_Name"].strip() if teacher else user["full_name"]
    email = draft.get("Student_Email", "").strip() if teacher else user["email"]
    try:
        result = predict_student(student)
        save_prediction(user["id"], email, student, result)
    except Exception as error:
        print("Prediction error:", repr(error))
        st.error("The prediction could not be completed, so nothing was saved. Try again.")
        return

    st.session_state.last = {"student": student, "result": result, "new": True}
    go_to_step(0)


@st.fragment
def what_if(student, result):
    """Let people try changes. Nothing here is saved."""
    ui.section("Try a change", "Move anything below and watch the estimate. This is only a test, so nothing is saved.")
    controls, outcome = st.columns(2, gap="large")
    trial = dict(student)
    with controls:
        a, b = st.columns(2, gap="medium")
        trial["Backlogs"] = a.slider("Backlogs", 0, max(10, student["Backlogs"]), student["Backlogs"])
        trial["Internships"] = b.slider("Internships", 0, max(6, student["Internships"]), student["Internships"])
        trial["Completed_Projects"] = a.slider(
            "Projects", 0, max(12, student["Completed_Projects"]), student["Completed_Projects"]
        )
        trial["Employability_Test_Score"] = b.slider(
            "Test score", 0.0, 100.0, float(student["Employability_Test_Score"]), step=1.0, format="%g"
        )
        trial["Communication_Skills"] = a.slider("Communication", 1, 5, student["Communication_Skills"])
        trial["Technical_Skills"] = b.slider("Technical skills", 1, 5, student["Technical_Skills"])
        trained = st.toggle("Employability training taken", student["Employability_Training"] == "Yes")
        trial["Employability_Training"] = "Yes" if trained else "No"
    with outcome:
        new, old = predict_student(trial), result["logistic_probability"]
        change = new["logistic_probability"] - old
        moved = abs(change) >= 0.0005
        ui.climb(new["logistic_probability"], new["risk_level"], before=old if moved else None, small=True)
        if moved:
            st.markdown(f"**{ui.points(change)} points** from {ui.percent(old)}. The dashed ring marks the real result.")
        else:
            st.markdown("Same as the real result. Move a slider to see what changes.")


def prediction_result(user):
    student = st.session_state.last["student"]
    result = st.session_state.last["result"]
    placed = result["logistic_prediction"] == 1
    advice = (
        "This is an estimate to support career guidance. "
        "It does not guarantee a job or decide who gets hired."
    )

    if user["role"] == "teacher":
        ending = "is likely to be placed" if placed else "is at risk of not being placed"
        ui.heading(f"{student['Student_Name']} {ending}", advice)
    else:
        ui.heading("You are likely to be placed" if placed else "You are at risk of not being placed", advice)

    ui.climb(
        result["logistic_probability"], result["risk_level"],
        animate=st.session_state.last.pop("new", False)
    )

    left, right = st.columns([1.3, 1], gap="medium")
    with left:
        ui.next_steps(
            best_changes(student),
            "Changes that would help this student most" if user["role"] == "teacher"
            else "Changes that would help you most"
        )
    with right:
        ui.model_comparison(result)

    what_if(student, result)
    ui.factors(explain_prediction(student))

    with st.container(horizontal=True):
        if st.button("Change these answers", type="primary"):
            del st.session_state["last"]
            st.rerun()
        if st.button("Start a new prediction"):
            del st.session_state["last"]
            st.session_state.draft = {}
            st.rerun()
    st.caption(
        "This result is saved to your records. The models were trained on synthetic "
        "development data, so they have not been tested against real graduates."
    )


def prediction_page():
    user = st.session_state.user
    with page():
        if "last" in st.session_state:
            prediction_result(user)
        else:
            prediction_form(user)


# ==================================================
# STUDENT HISTORY
# ==================================================

def history_page():
    with page():
        history = get_student_predictions(st.session_state.user["id"])
        if history.empty:
            ui.heading("No predictions yet", "Your results will appear here so you can see how they change.")
            if st.button("Make your first prediction", type="primary"):
                st.switch_page(PAGES["predict"])
            return

        latest = history.iloc[0]
        before = history.iloc[1]["Logistic Probability"] if len(history) > 1 else None
        if before is None:
            title, note = "Your first estimate", "Make another prediction when something changes to see how you move."
        else:
            change = latest["Logistic Probability"] - before
            title = (
                "You have moved up the hill" if change >= 0.0005
                else "Your estimate has gone down" if change <= -0.0005 else "Your estimate has not changed"
            )
            note = f"{ui.points(change)} points since your previous prediction, marked with the dashed ring."
        ui.heading(title, note)
        ui.climb(latest["Logistic Probability"], latest["Risk Level"], before=before)
        ui.section("Your predictions", "Newest first, up to the last 10.")
        ui.rows([
            (
                datetime.fromisoformat(row["Prediction Date"]).strftime("%d %b %Y"),
                row["Logistic Probability"], row["Risk Level"]
            )
            for _, row in history.head(10).iterrows()
        ])
        with st.expander("See every record in a table"):
            records_table(readable_history(history))
        st.download_button(
            "Download history (CSV)", data=history.to_csv(index=False).encode("utf-8"),
            file_name="student_prediction_history.csv", mime="text/csv"
        )


# ==================================================
# TEACHER: CLASS UPLOAD
# ==================================================

def save_batch(user, results):
    for _, row in results.iterrows():
        save_prediction(user["id"], "", {name: row[name] for name in REQUIRED_COLUMNS}, {
            "logistic_prediction": int(row["Logistic_Prediction"]),
            "logistic_probability": float(row["Logistic_Probability"]),
            "decision_tree_prediction": int(row["Decision_Tree_Prediction"]),
            "decision_tree_probability": float(row["Decision_Tree_Probability"]),
            "disagreement": bool(row["Model_Disagreement"]),
            "risk_level": row["Risk_Level"],
        })


def batch_page():
    with page():
        ui.heading(
            "Predict for a whole class",
            "Fill in the Excel template with at least 3 students, then upload it here."
        )
        st.download_button(
            "Download the template",
            data=excel_bytes({"Students": (pd.DataFrame(columns=REQUIRED_COLUMNS), False)}),
            file_name="GraduPredict_Batch_Template.xlsx", mime=EXCEL_TYPE
        )
        uploaded = st.file_uploader("Completed Excel file", type=["xlsx"], key="teacher_batch_upload")

        if uploaded is not None and st.button("Predict for this class", type="primary"):
            st.session_state.pop("batch_results", None)
            try:
                with st.spinner("Working through the students"):
                    results = process_batch(uploaded)
                    save_batch(st.session_state.user, results)
                st.session_state.batch_results = results
            except ValueError as error:
                st.error(f"This file was not processed. {error}")
            except Exception as error:
                print("Batch error:", repr(error))
                st.error("This file could not be read. Check that it is a valid .xlsx file and try again.")

        if "batch_results" not in st.session_state:
            return

        results = st.session_state.batch_results
        likely = int((results["Logistic_Prediction"] == 1).sum())
        ui.section(f"{likely} of {len(results)} students are likely to be placed", "Saved to your records.")
        ui.class_climb(zip(results["Student_Name"], results["Logistic_Probability"], results["Risk_Level"]))
        front = [
            "Student_Name", "Risk_Level", "Logistic_Probability",
            "Decision_Tree_Probability", "Model_Disagreement"
        ]
        table = results[front + [name for name in results.columns if name not in front]]
        table.columns = [name.replace("_", " ") for name in table.columns]
        table["Model Disagreement"] = table["Model Disagreement"].map({True: "Yes", False: "No"})
        records_table(table)
        st.download_button(
            "Download results (Excel)", data=excel_bytes({"Batch Predictions": (results, False)}),
            file_name="GraduPredict_Batch_Results.xlsx", mime=EXCEL_TYPE
        )


# ==================================================
# TEACHER: STUDENT RECORDS
# ==================================================

def students_page():
    with page():
        history = get_student_predictions(st.session_state.user["id"])
        if history.empty:
            ui.heading("No student records yet", "Predictions you make will be collected here.")
            if st.button("Predict for one student", type="primary"):
                st.switch_page(PAGES["predict"])
            return

        high = int((history["Risk Level"] == "High").sum())
        split = int(history["Model Disagreement"].sum())
        note = f"The two models disagree on {split} of them." if split else "The two models agree on all of them."
        ui.heading(
            f"{high} of {len(history)} records {'is' if high == 1 else 'are'} high risk",
            f"Each dot is one saved prediction, and high risk is orange. {note}"
        )
        ui.class_climb(zip(history["Student Name"], history["Logistic Probability"], history["Risk Level"]))

        if high:
            ui.section("Who to talk to first", "The lowest estimates in your records, up to 5.")
            lowest = history[history["Risk Level"] == "High"].nsmallest(5, "Logistic Probability")
            ui.rows(zip(lowest["Student Name"], lowest["Logistic Probability"], lowest["Risk Level"]))

        ui.section("Find a student")
        search_column, risk_column = st.columns(2, gap="medium", vertical_alignment="bottom")
        search = search_column.text_input("Search by student name", key="teacher_search")
        risks = risk_column.segmented_control(
            "Risk level", ["Low", "Medium", "High"], selection_mode="multi",
            default=["Low", "Medium", "High"], key="teacher_risks", width="stretch"
        )
        filtered = history[history["Risk Level"].isin(risks)]
        if search:
            filtered = filtered[
                filtered["Student Name"].astype(str).str.contains(search, case=False, na=False, regex=False)
            ]

        if filtered.empty:
            st.info("No records match. Clear the search or choose more risk levels.")
            return
        st.caption(f"Showing {len(filtered)} of {len(history)} records")
        records_table(readable_history(filtered))
        st.download_button(
            "Download these records (Excel)", data=excel_bytes({"Student Predictions": (filtered, False)}),
            file_name="teacher_student_predictions.xlsx", mime=EXCEL_TYPE
        )


# ==================================================
# TEACHER: MODEL EVALUATION
# ==================================================

@st.cache_data(show_spinner="Evaluating the models")
def research_results():
    return get_research_results()


def load_research():
    try:
        return research_results()
    except Exception as error:
        print("Evaluation error:", repr(error))
        return None


def evaluation_page():
    with page():
        results = load_research()
        if results is None:
            ui.heading(
                "Model results are not available",
                "The saved models or dataset could not be loaded. Train the models again."
            )
            return

        logistic, tree = results["logistic_metrics"], results["decision_metrics"]
        ui.heading(
            f"Logistic Regression is right {logistic['Accuracy']:.0%} of the time, "
            f"the Decision Tree {tree['Accuracy']:.0%}",
            f"Measured on {results['testing_records']} test records the models did not train on. "
            f"They trained on {results['training_records']}."
        )
        st.info("The dataset is synthetic. These scores do not show how well the models predict real graduates.")

        comparison = pd.DataFrame({"Logistic Regression": logistic, "Decision Tree": tree})
        st.table((comparison * 100).round(1).astype(str) + "%")

        ui.section(
            f"The models disagree on {results['disagreement_count']} of {results['testing_records']} test records",
            "A disagreement is a signal for a person to review the case."
        )

        ui.section(
            "What each model got right and wrong",
            "Rows are what happened. Columns are what the model predicted."
        )
        matrices = {}
        for column, name, key in zip(
            st.columns(2, gap="large"), ["Logistic Regression", "Decision Tree"],
            ["logistic_confusion_matrix", "decision_confusion_matrix"]
        ):
            matrices[name] = pd.DataFrame(
                results[key], index=["Not placed", "Placed"],
                columns=["Predicted not placed", "Predicted placed"]
            )
            with column:
                st.markdown(f"**{name}**")
                st.table(matrices[name])

        ui.section(
            "How the decision threshold changes the results",
            "A student counts as likely placed when their probability reaches the threshold. The app uses 0.50."
        )
        thresholds = results["threshold_analysis"]
        scores = thresholds.melt(
            "Threshold", ["Accuracy", "Precision", "Recall", "F1 Score"], var_name="Measure", value_name="Score"
        )
        lowest = int(scores["Score"].min() * 20) / 20
        st.altair_chart(
            alt.Chart(scores).mark_line(point=True, strokeWidth=2.5).encode(
                x=alt.X("Threshold:Q", scale=alt.Scale(zero=False), axis=alt.Axis(format=".2f")),
                y=alt.Y("Score:Q", scale=alt.Scale(domain=[lowest, 1]), axis=alt.Axis(format="%")),
                color=alt.Color("Measure:N", legend=alt.Legend(orient="top", title=None)),
                tooltip=["Measure", alt.Tooltip("Threshold", format=".2f"), alt.Tooltip("Score", format=".1%")]
            ),
            width="stretch"
        )
        st.caption(f"The score axis starts at {lowest:.0%}, not zero, so the lines are easier to compare.")
        ui.section("Share of students predicted as placed, by threshold")
        st.line_chart(
            thresholds.set_index("Threshold")[["Predicted Positive Rate"]],
            x_label="Threshold", y_label="Share predicted placed", height=240
        )
        with st.expander("See the threshold figures"):
            st.dataframe(
                thresholds.style.format({
                    name: "{:.2f}" if name == "Threshold" else "{:.1%}" for name in thresholds.columns
                }),
                width="stretch", hide_index=True
            )

        st.download_button(
            "Download evaluation report (Excel)",
            data=excel_bytes({
                "Model Comparison": (comparison, True),
                "Logistic Confusion Matrix": (matrices["Logistic Regression"], True),
                "Decision Confusion Matrix": (matrices["Decision Tree"], True),
                "Threshold Analysis": (thresholds, False),
            }),
            file_name="GraduPredict_Research_Report.xlsx", mime=EXCEL_TYPE
        )


# ==================================================
# ABOUT THE MODEL
# ==================================================

def about_page():
    with page():
        ui.heading(
            "How GraduPredict makes an estimate",
            "Use it as one input to a career conversation. "
            "It must not be the only basis for an employment decision."
        )
        left, right = st.columns(2, gap="large")
        with left:
            ui.section("Two models, one result")
            st.write(
                "Logistic Regression weighs 12 answers about marks, skills and experience. Its probability "
                "decides the outcome and the risk level. A small Decision Tree checks the same answers."
            )
            ui.section("When the models disagree")
            st.write("The result is flagged so a teacher or career counsellor can look at it more closely.")
        with right:
            ui.section("Risk levels")
            st.write(
                "Low risk is a probability of 70% or above. Medium is from 45% to below 70%. High is below 45%. "
                "A probability above 50% counts as likely placed."
            )
            ui.section("What it learned from")
            results = load_research()
            size = f"{results['dataset_rows']} made-up student records" if results else "made-up student records"
            accuracy = (
                f" On test records, Logistic Regression was right "
                f"{results['logistic_metrics']['Accuracy']:.0%} of the time." if results else ""
            )
            st.write(
                f"The models were trained and tested on {size} created for development.{accuracy} "
                "They have not been tested against real graduates."
            )


# ==================================================
# RUN APPLICATION
# ==================================================

PAGES = {
    "predict": st.Page(prediction_page, title="New prediction", icon=":material/add_circle:", url_path="predict", default=True),
    "batch": st.Page(batch_page, title="Class upload", icon=":material/upload_file:", url_path="class-upload"),
    "students": st.Page(students_page, title="Student records", icon=":material/groups:", url_path="students"),
    "evaluation": st.Page(evaluation_page, title="Model evaluation", icon=":material/analytics:", url_path="evaluation"),
    "history": st.Page(history_page, title="My history", icon=":material/history:", url_path="history"),
    "about": st.Page(about_page, title="About the model", icon=":material/info:", url_path="about"),
}
MENUS = {
    "student": ["predict", "history", "about"],
    "teacher": ["predict", "batch", "students", "evaluation", "about"],
}


def main():
    initialize_database()
    ui.load_styles()

    user = st.session_state.get("user")
    if user is None:
        st.navigation([st.Page(sign_in_page, title="GraduPredict", default=True)], position="hidden").run()
        return

    menu = [PAGES[name] for name in MENUS[user["role"]]]
    current = st.navigation(menu, position="hidden")
    with st.sidebar:
        ui.brand()
        for item in menu:
            st.page_link(item, width="stretch")
        st.divider()
        st.text(user["full_name"])
        st.caption(f"{user['role'].title()} account")
        if st.button("Log out", width="stretch"):
            st.session_state.clear()
            st.rerun()
    current.run()


main()
