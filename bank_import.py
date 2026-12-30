"""Import a bank statement (CSV) into FinSecure."""
import sqlite3

import pandas as pd
import streamlit as st

import db

KEYWORDS = {
    "Salary": ["salary"],
    "Food": ["swiggy", "zomato", "restaurant", "hotel"],
    "Rent": ["rent"],
    "Travel": ["uber", "ola", "irctc", "petrol", "fuel", "metro"],
    "Shopping": ["amazon", "flipkart", "myntra"],
    "Bills": ["electricity", "recharge", "airtel", "jio", "broadband"],
    "Education": ["college", "school", "course", "tuition"],
    "Health": ["hospital", "pharmacy", "medical"],
}


def guess_category(text):
    words = set("".join(c if c.isalpha() else " " for c in text.lower()).split())
    for category, keys in KEYWORDS.items():
        if words.intersection(keys):
            return category
    return "Other"


def to_number(column):
    return pd.to_numeric(column.astype(str).str.replace(",", ""), errors="coerce").fillna(0)


def render_import(uid):
    st.subheader("Import bank statement")
    st.caption("Download a CSV statement from your bank. Never enter your bank password here.")
    if "import_msg" in st.session_state:
        st.success(st.session_state.pop("import_msg"))

    file = st.file_uploader("Statement (CSV)", type="csv")
    if not file:
        return
    skip = st.number_input("Lines to skip above the column names", 0, 50, 0)
    try:
        data = pd.read_csv(file, skiprows=int(skip))
    except Exception:
        st.error("Couldn't read the file. Try changing the number of lines to skip.")
        return
    st.dataframe(data.head())

    cols = list(data.columns)
    date_col = st.selectbox("Date column", cols)
    text_col = st.selectbox("Description column", cols, index=min(1, len(cols) - 1))
    debit_col = st.selectbox("Money out (debit) column", cols, index=min(2, len(cols) - 1))
    credit_col = st.selectbox("Money in (credit) column", cols, index=min(3, len(cols) - 1))
    if debit_col == credit_col:
        st.warning("Choose two different columns for money out and money in.")
        return
    if not st.button("Import transactions"):
        return

    dates = pd.to_datetime(data[date_col], dayfirst=True, format="mixed", errors="coerce")
    debit, credit = to_number(data[debit_col]), to_number(data[credit_col])

    con = sqlite3.connect("features.db")
    con.execute("CREATE TABLE IF NOT EXISTS imported (user_id, key TEXT, UNIQUE(user_id, key))")
    seen, added = {}, 0
    for i in range(len(data)):
        if pd.isna(dates.iloc[i]):
            continue
        note = str(data[text_col].iloc[i])[:100]
        day = str(dates.iloc[i].date())
        for kind, amount in (("Expense", debit.iloc[i]), ("Income", credit.iloc[i])):
            if amount <= 0:
                continue
            base = f"{day}|{kind}|{amount}|{note}"
            seen[base] = seen.get(base, 0) + 1  # keeps genuine repeat payments
            key = f"{base}|{seen[base]}"
            if con.execute("SELECT 1 FROM imported WHERE user_id=? AND key=?", (uid, key)).fetchone():
                continue
            db.add_transaction(uid, kind, guess_category(note), float(amount), note, day)
            con.execute("INSERT INTO imported VALUES (?,?)", (uid, key))
            con.commit()
            added += 1
    con.close()
    st.session_state.import_msg = f"Imported {added} new transactions."
    st.rerun()
