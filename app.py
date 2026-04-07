from flask import Flask, render_template, request
import pandas as pd
import os
import re
from groq import Groq

# 🔑 ADD YOUR GROQ API KEY HERE
client = Groq(api_key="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")

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# create folder if not exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

dataframe = None


# 🧠 AI INTERPRETATION
def interpret_with_ai(question, columns):

    prompt = f"""
You are a data assistant.

User has a dataset with columns: {list(columns)}

Convert the question into:
operation (count, sum, average, max, min)
column name
condition if any

Example:
Question: How many marks are above 50?
Answer:
operation: count
column: marks
condition: > 50

Now process:
{question}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant", messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content


# ⚙️ EXECUTE QUERY
def execute_query(df, ai_output):

    ai_output = ai_output.lower()

    # 🔥 CLEAN COLUMN NAMES
    df.columns = df.columns.str.lower().str.strip()

    # 🔥 CONVERT NUMERIC COLUMNS ONLY
    for col in df.columns:
        try:
            df[col] = pd.to_numeric(df[col])
        except:
            pass  # keep non-numeric columns as is

    numeric_cols = df.select_dtypes(include="number").columns

    if len(numeric_cols) == 0:
        return "No numeric data found."

    # 🔥 DETECT COLUMN FROM AI OUTPUT
    col = None
    for c in df.columns:
        if c in ai_output:
            col = c
            break

    if col is None:
        col = numeric_cols[0]

    try:
        # 🔥 COUNT WITH CONDITION
        if "count" in ai_output:

            # GREATER THAN
            match = re.search(r">\s*(\d+)", ai_output)
            if match:
                value = int(match.group(1))
                result = df[df[col].astype(float) > value].shape[0]
                return f"Count: {result}"

            # LESS THAN
            match = re.search(r"<\s*(\d+)", ai_output)
            if match:
                value = int(match.group(1))
                result = df[df[col].astype(float) < value].shape[0]
                return f"Count: {result}"

            return f"Total rows: {len(df)}"

        elif "sum" in ai_output:
            return f"Total: {df[col].sum()}"

        elif "average" in ai_output or "mean" in ai_output:
            return f"Average: {round(df[col].mean(), 2)}"

        elif "max" in ai_output:
            return f"Max: {df[col].max()}"

        elif "min" in ai_output:
            return f"Min: {df[col].min()}"

    except Exception as e:
        return f"Error: {str(e)}"

    return "Could not understand."


@app.route("/", methods=["GET", "POST"])
def index():
    global dataframe
    answer = None
    ai_debug = None

    if request.method == "POST":

        # FILE UPLOAD
        if "file" in request.files:
            file = request.files["file"]

            if file and file.filename != "":
                filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
                file.save(filepath)

                if file.filename.endswith(".csv"):
                    dataframe = pd.read_csv(filepath)

                elif file.filename.endswith(".xlsx"):
                    dataframe = pd.read_excel(filepath, engine="openpyxl")

        # QUESTION
        if "question" in request.form and dataframe is not None:
            question = request.form["question"]

            ai_output = interpret_with_ai(question, dataframe.columns)
            ai_debug = ai_output

            answer = execute_query(dataframe, ai_output)

    return render_template("index.html", answer=answer, debug=ai_debug)


if __name__ == "__main__":
    app.run(debug=True)
