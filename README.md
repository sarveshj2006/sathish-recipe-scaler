# Recipe Scaler App Setup

Follow these beginner-friendly instructions to run the Recipe Scaler web application locally.

## Prerequisites
Make sure you have Python installed on your computer. You can download it from [python.org](https://www.python.org/).

## Step-by-Step Setup

1. **Open a terminal (or Command Prompt / PowerShell)**
   Navigate to the directory where the app files are located:
   ```bash
   cd path/to/your/folder
   ```

2. **Create a Virtual Environment (Recommended)**
   This keeps the app dependencies isolated from your main system.
   ```bash
   python -m venv venv
   ```

3. **Activate the Virtual Environment**
   - **Windows:**
     ```bash
     venv\Scripts\activate
     ```
   - **Mac/Linux:**
     ```bash
     source venv/bin/activate
     ```

4. **Install Required Packages**
   Install Flask and Flask-SQLAlchemy from the `requirements.txt` file.
   ```bash
   pip install -r requirements.txt
   ```

5. **Run the Application**
   Start the Flask development server:
   ```bash
   python app.py
   ```

6. **Open in Browser**
   Once the server starts, it will show a local URL (usually `http://127.0.0.1:5000`). Open this link in your web browser.

## Features
- The SQLite database (`instance/recipes.db`) will be automatically created on the first run.
- You can add, edit, delete, and scale recipes seamlessly!
