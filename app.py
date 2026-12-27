import os
import pandas as pd
import streamlit as st
from core import load_db, make_sql, run_sql

st.set_page_config(page_title="Chat With Your Data", page_icon="📊", layout="wide")
st.markdown("""<style>
.hero{background:#14233B;border-bottom:5px solid #D4A72C;border-radius:14px;padding:28px 32px;margin-bottom:20px}
.hero h1{color:#fff;margin:0;padding:0}
.hero p{color:#E8D59A;margin:6px 0 0}
[data-testid="stMetric"]{background:#fff;border:1px solid #DCE3EE;border-left:4px solid #D4A72C;border-radius:10px;padding:12px 16px}
</style>
<div class="hero"><h1>Chat With Your Data</h1><p>Insightara: ask your data a question, get a clear answer</p></div>""",
            unsafe_allow_html=True)

with st.sidebar:
    st.header("Your data")
    file = st.file_uploader("Upload a CSV file", type="csv")
    key = os.getenv("GROQ_API_KEY") or st.text_input("Groq API key", type="password")

try:
    try:
        raw = pd.read_csv(file or "sample_sales.csv")
    except UnicodeDecodeError:
        file.seek(0)
        raw = pd.read_csv(file, encoding="latin-1")
    con, df = load_db(raw)
except Exception as e:
    st.error(f"Could not read this file: {e}")
    st.stop()

a, b, c = st.columns(3)
a.metric("Rows", f"{len(df):,}")
b.metric("Columns", len(df.columns))
c.metric("File", file.name if file else "Sample data")

with st.expander("Preview data"):
    st.dataframe(df.head(20), hide_index=True)

def pick(q):
    st.session_state.q = q

st.subheader("Ask a question")
examples = ["How many rows are there?", "Show 5 sample records"]
if not file:
    examples = ["Which city has the most sales?", "Show total sales by category", "Show total sales by city"]
for col, q in zip(st.columns(len(examples)), examples):
    col.button(q, on_click=pick, args=(q,), width="stretch")

question = st.text_input("Your question", key="q", placeholder="Type your question here")

if st.button("Ask", type="primary") and question:
    if not key:
        st.warning("Enter your Groq API key in the sidebar.")
        st.stop()
    sql = ""
    try:
        with st.spinner("Finding the answer"):
            sql = make_sql(question, df, key)
            if "NO_ANSWER" in sql:
                st.info("This data cannot answer that question.")
                st.stop()
            result = run_sql(con, sql)
    except Exception as e:
        st.error(f"Could not answer. Try asking differently. Details: {e}")
        st.code(sql, language="sql")
        st.stop()

    if result.empty:
        st.info("No matching records found.")
    elif result.shape == (1, 1):
        st.metric(result.columns[0].replace("_", " ").title(), str(result.iat[0, 0]))
    else:
        nums = result.select_dtypes("number").columns
        if len(result) > 1 and len(result.columns) == 2 and len(nums) >= 1:
            y = nums[-1]
            x = [col for col in result.columns if col != y][0]
            left, right = st.columns([2, 3])
            left.dataframe(result, hide_index=True, width="stretch")
            right.bar_chart(result, x=x, y=y, color="#D4A72C")
        else:
            st.dataframe(result, hide_index=True, width="stretch")
        st.download_button("Download result", result.to_csv(index=False), "result.csv", "text/csv")
    with st.expander("Show SQL query"):
        st.code(sql, language="sql")
