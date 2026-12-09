import streamlit as st
import pandas as pd
from google import genai

# Page settings and title
st.set_page_config(page_title="KPI Dashboard", layout="wide")
st.title("Store KPI Dashboard")

# Load the data; parse_dates turns the text dates into real dates
df = pd.read_csv("data/orders.csv", parse_dates=["order_date"])

# "Yesterday" = the latest date in the data
yesterday = df["order_date"].max()

# Keep all orders for the AI assistant (the sidebar filter does not change this)
all_orders = df

# Filter: region selectbox in the sidebar
regions = ["All"] + sorted(df["region"].unique())
region = st.sidebar.selectbox("Region", regions)
if region != "All":
    df = df[df["region"] == region]

# KPIs for yesterday
df_yesterday = df[df["order_date"] == yesterday]
revenue = df_yesterday["revenue"].sum()
orders = len(df_yesterday)
avg_order_value = revenue / orders if orders > 0 else 0

st.subheader(f"Yesterday: {yesterday.date()}")
col1, col2, col3 = st.columns(3)
col1.metric("Total revenue", f"{revenue:,.2f} €")
col2.metric("Number of orders", orders)
col3.metric("Average order value", f"{avg_order_value:,.2f} €")

# Only the last 30 days for the charts
last_30_days = df[df["order_date"] > yesterday - pd.Timedelta(days=30)]

# Line chart: revenue per day
st.subheader("Daily revenue (last 30 days)")
daily_revenue = last_30_days.groupby("order_date")["revenue"].sum()
st.line_chart(daily_revenue)

# Bar chart: revenue per product category
st.subheader("Revenue by product category (last 30 days)")
category_revenue = last_30_days.groupby("category")["revenue"].sum()
st.bar_chart(category_revenue)


# ---------------- AI assistant ----------------

# Revenue of one time period as text: total, by category and by region
def period_summary(name, start, end):
    period = all_orders[(all_orders["order_date"] >= start) & (all_orders["order_date"] <= end)]
    by_category = period.groupby("category")["revenue"].sum().round(2).to_dict()
    by_region = period.groupby("region")["revenue"].sum().round(2).to_dict()
    return (
        f"{name} ({start.date()} to {end.date()}): "
        f"revenue {period['revenue'].sum():.2f} EUR, {len(period)} orders. "
        f"By category: {by_category}. By region: {by_region}."
    )

# Previous week = Monday to Sunday of the last full calendar week
last_monday = yesterday - pd.Timedelta(days=yesterday.dayofweek + 7)
last_sunday = last_monday + pd.Timedelta(days=6)

# pandas calculates the numbers, so the AI only has to read them
summaries = "\n".join([
    period_summary("Yesterday", yesterday, yesterday),
    period_summary("Last 7 days", yesterday - pd.Timedelta(days=6), yesterday),
    period_summary("Previous week (Mon-Sun)", last_monday, last_sunday),
    period_summary("Last 30 days", yesterday - pd.Timedelta(days=29), yesterday),
])
daily_totals = all_orders.groupby("order_date")["revenue"].sum().round(2)

# Instructions for the AI, including the data
instructions = f"""You are a sales assistant for a store manager.
Answer only with the revenue data below. Yesterday was {yesterday.date()}.
Give amounts in EUR with 2 decimals and use a short markdown table for breakdowns.
If a question cannot be answered with this data, say so.

Pre-calculated summaries:
{summaries}

Daily revenue (all regions and categories):
{daily_totals.to_string()}
"""

st.divider()
st.subheader("AI assistant")
st.caption("For example: 'Revenue last week by category' or 'Which region had the most revenue in the last 30 days?'")

# The chat history is kept in session_state, so it survives every rerun
if "messages" not in st.session_state:
    st.session_state.messages = []

# Show all earlier messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input field at the bottom of the page
question = st.chat_input("Ask about revenue...")
if question:
    with st.chat_message("user"):
        st.markdown(question)
    st.session_state.messages.append({"role": "user", "content": question})

    # Whole conversation for Gemini (Gemini calls the assistant "model")
    history = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
        for m in st.session_state.messages
    ]

    try:
        # The API key comes from the secrets, never from the code
        client = client = genai.Client(
            api_key=st.secrets["GEMINI_API_KEY"],
            http_options={"api_version": "v1beta"},  # same API version as in Google's example
        )
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=history,
            config={"system_instruction": instructions},
        )
        answer = response.text
    except Exception as error:
        answer = f"Sorry, the AI service returned an error: {error}"

    with st.chat_message("assistant"):
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
