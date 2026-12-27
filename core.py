import os, re, sqlite3
import httpx
import pandas as pd

def load_db(df):
    """CSV data ko memory wale SQLite database mein daalo."""
    df = df.copy()
    names = []
    for i, c in enumerate(df.columns):
        n = re.sub(r"\W+", "_", str(c).strip().lower()).strip("_") or f"col_{i}"
        while n in names:
            n += "_2"
        names.append(n)
    df.columns = names
    con = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql("data", con, index=False)
    return con, df

def make_sql(question, df, key):
    """AI se SQL query banwao. Sirf column names aur 3 sample rows bheji jati hain."""
    prompt = (
        "Write ONE SQLite SELECT query for the table 'data'.\n"
        f"Columns and types: {df.dtypes.astype(str).to_dict()}\n"
        f"Sample rows: {df.head(3).to_dict('records')}\n"
        f"Question: {question}\n"
        "Return only the SQL. If the data cannot answer it, return NO_ANSWER."
    )
    r = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": os.getenv("LLM_MODEL", "openai/gpt-oss-20b"),
              "messages": [{"role": "user", "content": prompt}]},
        timeout=30,
    )
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"] or ""
    return re.sub(r"```(?:sql)?", "", text).strip()

def run_sql(con, sql):
    """Sirf data padhne ki ijazat. Delete, update waghera block."""
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
    con.set_authorizer(lambda action, *a: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
    steps = [0]
    def too_slow():
        steps[0] += 1
        return steps[0] > 500  # bahut lambi query rok do
    con.set_progress_handler(too_slow, 10000)
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return pd.DataFrame(cur.fetchmany(1000), columns=cols)
