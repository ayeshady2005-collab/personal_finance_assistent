
import os
import streamlit as st
import pandas as pd

from finance_backend import answer_question

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="MoneyMuse AI | Personal Finance Assistant",
    page_icon="💛",
    layout="wide"
)

BOT_ICON = "chatbot_icon.jpeg"
BOT_AVATAR = BOT_ICON if os.path.exists(BOT_ICON) else "🤖"

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background-color: #FFF8E9;
    color: #101B38;
}

[data-testid="stHeader"] {
    background-color: #FFF8E9;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1150px;
}

h1, h2, h3 {
    color: #101B38 !important;
}

p, label {
    color: #26365A;
}

[data-testid="stMetric"] {
    background: #FFF0C9;
    border: 1px solid #EBD99F;
    padding: 20px;
    border-radius: 16px;
}

[data-testid="stFileUploader"] {
    background: #FFF0C9;
    border: 1px dashed #26365A;
    border-radius: 15px;
    padding: 15px;
}

.stButton button {
    background-color: #101B38;
    color: #FFF4D5;
    border-radius: 12px;
    border: none;
    padding: 8px 18px;
}

.stButton button:hover {
    background-color: #26365A;
    color: #FFFFFF;
    border: 1px solid #F5DF9B;
}

[data-testid="stChatMessage"] {
    background-color: #FFF0C9;
    border-radius: 15px;
    padding: 12px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #EBD99F;
    border-radius: 12px;
}

hr {
    border-color: #EBD99F;
}
</style>
""", unsafe_allow_html=True)


# ---------------- HEADER ----------------

left, right = st.columns([5, 1])

with left:
    st.markdown(
        "<h1>💛 MoneyMuse AI</h1>",
        unsafe_allow_html=True
    )
    st.markdown(
        "### Your money. Your clarity."
    )
    st.write(
        "Understand your spending and build smarter financial habits."
    )

with right:
    if os.path.exists(BOT_ICON):
        st.image(BOT_ICON, width=90)
    else:
        st.markdown("## 🤖")


st.divider()


# ---------------- CSV UPLOAD ----------------

st.subheader("📂 Upload Your Expenses")

uploaded_file = st.file_uploader(
    "Choose your expense CSV file",
    type=["csv"],
    help="Required columns: Date, Description, Amount"
)

user_df = None

if uploaded_file is not None:

    try:
        user_df = pd.read_csv(uploaded_file)

        required_columns = ["Date", "Description", "Amount"]

        if not all(col in user_df.columns for col in required_columns):
            st.error(
                "Your CSV must contain Date, Description and Amount columns."
            )
            user_df = None

        else:
            user_df["Amount"] = pd.to_numeric(
                user_df["Amount"], errors="coerce"
            )

            user_df = user_df.dropna(subset=["Amount"]).copy()

            user_df["Date"] = pd.to_datetime(
                user_df["Date"], errors="coerce"
            )

            # Expense categorisation for dashboard display
            def categorize_expense(description):
                description = str(description).lower()

                if any(x in description for x in
                       ["grocery", "restaurant", "food"]):
                    return "Food"

                elif any(x in description for x in
                         ["bus", "cab", "taxi"]):
                    return "Transport"

                elif any(x in description for x in
                         ["book", "course", "college"]):
                    return "Education"

                elif "shopping" in description:
                    return "Shopping"

                elif any(x in description for x in
                         ["movie", "game"]):
                    return "Entertainment"

                return "Other"

            if "Category" not in user_df.columns:
                user_df["Category"] = user_df[
                    "Description"
                ].apply(categorize_expense)

            st.success("Your expense file was uploaded successfully!")

            # ---------------- DASHBOARD ----------------

            st.markdown("## 📊 Your Financial Dashboard")

            total = user_df["Amount"].sum()
            transactions = len(user_df)

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Expenses",
                f"₹{total:,.2f}"
            )

            col2.metric(
                "Transactions",
                transactions
            )

            highest_category = (
                user_df.groupby("Category")["Amount"].sum().idxmax()
                if not user_df.empty else "N/A"
            )

            col3.metric(
                "Top Spending Category",
                highest_category
            )

            st.markdown("### Spending by Category")

            category_totals = user_df.groupby(
                "Category"
            )["Amount"].sum()

            st.bar_chart(category_totals)

            with st.expander("View all expense records"):
                st.dataframe(
                    user_df,
                    use_container_width=True
                )

    except Exception as e:
        st.error(f"Unable to read your CSV: {e}")
        user_df = None

else:
    st.info("Upload a synthetic expense CSV to explore your dashboard.")


st.divider()


# ---------------- CHATBOT ----------------

st.markdown("## 🤖 Meet MoneyMuse")

st.write(
    "Your friendly AI companion for financial education and expense analysis."
)

with st.popover("🤖", help="Open your MoneyMuse AI chatbot"):

    if os.path.exists(BOT_ICON):
        st.image(BOT_ICON, width=90)

    st.markdown("### Hi! I'm MoneyMuse 💛")
    st.caption("Ask me about your spending or financial concepts.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:

        with st.chat_message(
            message["role"],
            avatar=BOT_AVATAR if message["role"] == "assistant" else "🧑"
        ):
            st.write(message["content"])

    prompt = st.chat_input(
        "Ask me about your finances...",
        key="moneymuse_chat"
    )

    if prompt:

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user", avatar="🧑"):
            st.write(prompt)

        with st.chat_message("assistant", avatar=BOT_AVATAR):

            if user_df is None:
                response = (
                    "Please upload a valid synthetic expense CSV "
                    "before asking questions."
                )

            else:
                with st.spinner("MoneyMuse is thinking..."):

                    try:
                        response = answer_question(
                            prompt,
                            user_df
                        )

                    except Exception as e:
                        response = (
                            "Sorry, something went wrong. "
                            f"Please try again. Error: {e}"
                        )

            st.write(response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })


# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    "<center>💛 Made with care by MoneyMuse AI</center>",
    unsafe_allow_html=True
)

st.caption(
    "For financial education only. "
    "Not personalised financial advice."
)
