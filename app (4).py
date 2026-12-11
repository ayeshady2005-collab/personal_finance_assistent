
import streamlit as st
import pandas as pd

from finance_backend import answer_question

st.set_page_config(
    page_title="Personal Finance Assistant",
    page_icon="💰",
    layout="wide"
)

st.title("💰 Personal Finance Education Assistant")

st.write(
    "Understand your expenses and improve your financial knowledge."
)

# CSV upload
st.subheader("📂 Upload Your Expenses")

uploaded_file = st.file_uploader(
    "Upload your expense CSV",
    type=["csv"]
)




user_df = None

if uploaded_file is not None:

    user_df = pd.read_csv(uploaded_file)

    required_columns = ["Date", "Description", "Amount"]

    if not all(col in user_df.columns for col in required_columns):
        st.error("CSV must contain Date, Description and Amount columns.")
        user_df = None

    else:
        user_df["Amount"] = pd.to_numeric(
            user_df["Amount"], errors="coerce"
        )

        user_df = user_df.dropna(subset=["Amount"])

        st.sidebar.success("CSV uploaded successfully!")

        st.subheader("Your Expense Dashboard")

        total = user_df["Amount"].sum()

        st.metric("Total Expenses", f"₹{total:,.2f}")

        st.dataframe(user_df, use_container_width=True)


# Chat interface
st.divider()

st.subheader("🤖 Chat with Your Finance Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.write(message["content"])


if prompt := st.chat_input("Ask me about your finances..."):

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):

        if user_df is None:
            response = "Please upload a valid expense CSV before asking questions."

        else:
            with st.spinner("Analyzing your question..."):

                try:
                    response = answer_question(prompt, user_df)

                except Exception as e:
                    response = f"Something went wrong: {str(e)}"

        st.write(response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

st.caption(
    "For financial education only. Not personalised financial advice."
)
