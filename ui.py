"""Design A look for FinSecure."""
import base64

import streamlit as st

MONEY = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 420 180'>
<g transform='rotate(-14 150 90)'><rect x='60' y='45' width='180' height='90' rx='10' fill='#15803d' stroke='#bbf7d0' stroke-width='3'/><circle cx='150' cy='90' r='27' fill='#bbf7d0'/></g>
<g transform='rotate(10 270 90)'><rect x='185' y='40' width='180' height='90' rx='10' fill='#16a34a' stroke='#dcfce7' stroke-width='3'/><circle cx='275' cy='85' r='27' fill='#dcfce7'/></g>
<g fill='#fbbf24' stroke='#fde68a' stroke-width='4'><circle cx='375' cy='135' r='28'/><circle cx='335' cy='155' r='22'/><circle cx='395' cy='45' r='18'/></g></svg>"""


def apply_style():
    st.markdown("""<style>
    .stApp { background:#f5f7fb; }
    .stTabs [data-baseweb="tab-list"] { gap:8px; flex-wrap:wrap; }
    .stTabs [data-baseweb="tab"] { background:#eef2fb; border-radius:999px; padding:0 18px; height:44px; }
    .stTabs [aria-selected="true"] { background:#1d4ed8; color:#fff; }
    .stTabs [aria-selected="true"] p { color:#fff; }
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none; }
    .stButton button { min-height:44px; border-radius:16px; transition:transform .12s; touch-action:manipulation; }
    .stButton button:active { transform:scale(.95); }
    </style>""", unsafe_allow_html=True)


def savings_banner(income, expense):
    art = base64.b64encode(MONEY.encode()).decode()
    st.markdown(f"""<div style="border-radius:24px;padding:28px 32px;color:#fff;
    background:url('data:image/svg+xml;base64,{art}') right center / auto 100% no-repeat #1d4ed8">
    <div style="max-width:60%"><div>Total savings</div>
    <div style="font-size:48px;font-weight:800">₹{income - expense:,.0f}</div>
    <div>₹{income:,.0f} income · ₹{expense:,.0f} expenses</div></div></div>""",
                unsafe_allow_html=True)


def category_cards(txns):
    spent = txns[txns["kind"] == "Expense"].groupby("category")["amount"].sum()
    spent = spent.sort_values(ascending=False)
    if spent.empty:
        st.info("No expenses yet. Add some in the Income & Expenses tab.")
        return
    st.subheader("Tap a category")
    top = spent.head(4)
    for col, (name, amount) in zip(st.columns(len(top)), top.items()):
        if col.button(f"{name}  ₹{amount:,.0f}", key=f"cat_{name}", use_container_width=True):
            st.session_state.picked = name
    name = st.session_state.get("picked")
    if name not in spent:
        name = spent.index[0]
    share = float(spent[name] / spent.sum())
    st.progress(share, text=f"{name} is {share:.0%} of your spending")
