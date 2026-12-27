# Chat With Your Data

Upload a CSV, ask a question, get a table, a chart and the SQL used.

## Run
    pip install -r requirements.txt
    streamlit run app.py

Get a key from console.groq.com. Paste it in the app, or set `GROQ_API_KEY`.

## Privacy and limits
Column names, 3 sample rows and your question are sent to Groq. Do not upload private data without permission.
The AI can write a wrong query, so check the SQL shown with each answer.
