# GraduPredict

Graduate Placement Prediction and Analytics Platform built with Streamlit.

## Features
- Student and teacher account registration and login
- Individual graduate placement predictions
- Batch predictions from Excel workbooks
- Student prediction history
- Teacher analytics and risk distribution
- Model evaluation for Logistic Regression and Decision Tree

## Requirements
- Python 3.10 or newer
- pip

## Setup

1. Extract the project folder.
2. Open a terminal in the project directory.
3. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Windows:

   ```bash
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Optional: copy `.env.example` to `.env` and configure the values.
   The application reads environment variables for password reset email
   and teacher registration authorization. Do not publish real credentials.

6. Start the application:

   ```bash
   streamlit run app.py
   ```

The SQLite database is created automatically on first launch.

## Important notes
- The included dataset is identified in the research dashboard as synthetic development data.
- Model predictions are estimates and should not be treated as hiring decisions.
- The local database and credentials are intentionally not included in this clean package.
