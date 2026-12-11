
import os
import streamlit as st
import pandas as pd

from finance_backend import answer_question, get_monthly_summary

st.set_page_config(
    page_title="MoneyMuse AI",
    page_icon="💛",
    layout="wide"
)

BOT_ICON = "chatbot_icon.jpeg"
BOT_AVATAR = BOT_ICON if os.path.exists(BOT_ICON) else "🤖"

# ---------------- SESSION STATE ----------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_open" not in st.session_state:
    st.session_state.chat_open = False

if "expense_df" not in st.session_state:
    st.session_state.expense_df = None


# ---------------- DESIGN ----------------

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
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 3rem;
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
    background: #101B38;
    color: #FFF4D5;
    border-radius: 12px;
    border: none;
    padding: 10px 20px;
    font-weight: 600;
}

.stButton button:hover {
    background: #26365A;
    color: white;
}

[data-testid="stChatMessage"] {
    background: #FFF0C9;
    border-radius: 16px;
    padding: 14px;
}

[data-testid="stChatInput"] {
    background: #FFF4D5;
}

hr {
    border-color: #EBD99F;
}
</style>
""", unsafe_allow_html=True)


# ---------------- FULL PAGE CHAT ----------------

if st.session_state.chat_open:

    if st.button("← Back to Dashboard"):
        st.session_state.chat_open = False
        st.rerun()

    st.divider()

    if os.path.exists(BOT_ICON):
        st.image(BOT_ICON, width=85)

    st.title("MoneyMuse AI")
    st.write("Your personal finance companion 💛")
    st.caption("Ask questions. Understand your money. Make smarter decisions.")

    st.divider()

    if st.session_state.expense_df is None:
        st.info(
            "Upload your synthetic expense CSV from the dashboard "
            "to ask questions about your spending."
        )

    # Display conversation
    for message in st.session_state.messages:

        if message["role"] == "assistant":
            avatar = BOT_AVATAR
        else:
            avatar = "🧑"

        with st.chat_message(message["role"], avatar=avatar):
            st.write(message["content"])

    # Chat input at the bottom of the full page
    prompt = st.chat_input(
        "Ask MoneyMuse about your finances..."
    )

    if prompt:

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user", avatar="🧑"):
            st.write(prompt)

        with st.chat_message("assistant", avatar=BOT_AVATAR):

            if st.session_state.expense_df is None:
                response = (
                    "Please upload a valid synthetic expense CSV "
                    "from your dashboard before asking questions."
                )

            else:
                with st.spinner("MoneyMuse is thinking... 💛"):
                    try:
                        response = answer_question(
                            prompt,
                            st.session_state.expense_df
                        )

                    except Exception:
                        response = (
                            "Sorry! Something went wrong. "
                            "Please try asking again."
                        )

            st.write(response)

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })


# ---------------- MAIN DASHBOARD ----------------

else:

    col1, col2 = st.columns([4, 1])

    with col1:
        st.title("💛 MoneyMuse AI")
        st.subheader("Your money. Your clarity.")
        st.write(
            "Understand your spending and build smarter financial habits."
        )

    with col2:
        if os.path.exists(BOT_ICON):
            st.image(BOT_ICON, width=100)

    st.divider()

    # Open full-page chatbot
    if st.button("🤖 Open MoneyMuse Chat", use_container_width=True):
        st.session_state.chat_open = True
        st.rerun()

    st.divider()

    # CSV upload
    st.header("📂 Upload Your Expenses")

    uploaded_file = st.file_uploader(
        "Choose your synthetic expense CSV",
        type=["csv"]
    )

    if uploaded_file is not None:

        try:
            user_df = pd.read_csv(uploaded_file)
            
from finance_backend import get_monthly_summary

st.subheader("📅 Monthly Expense Summary")

if user_df is not None:
    summary = get_monthly_summary(user_df)
    st.text(summary)


            required_columns = ["Date", "Description", "Amount"]

            if not all(col in user_df.columns for col in required_columns):
                st.error(
                    "CSV must contain Date, Description and Amount columns."
                )

            else:
                user_df["Amount"] = pd.to_numeric(
                    user_df["Amount"], errors="coerce"
                )

                user_df = user_df.dropna(subset=["Amount"]).copy()

                def categorize_expense(description):

                    description = str(description).lower()

                    if any(word in description for word in
                           ["grocery", "restaurant", "food"]):
                        return "Food"

                    elif any(word in description for word in
                             ["bus", "cab", "taxi"]):
                        return "Transport"

                    elif any(word in description for word in
                             ["book", "course", "college"]):
                        return "Education"

                    elif "shopping" in description:
                        return "Shopping"

                    elif any(word in description for word in
                             ["movie", "game"]):
                        return "Entertainment"

                    return "Other"

                if "Category" not in user_df.columns:
                    user_df["Category"] = user_df[
                        "Description"
                    ].apply(categorize_expense)

                st.session_state.expense_df = user_df

                st.success("Your expenses were uploaded successfully!")

        except Exception as e:
            st.error(f"Unable to read CSV: {e}")

    # Dashboard
    user_df = st.session_state.expense_df

    if user_df is not None:

        st.header("📊 Your Financial Dashboard")

        total = user_df["Amount"].sum()

        highest_category = (
            user_df.groupby("Category")["Amount"].sum().idxmax()
            if not user_df.empty else "N/A"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Expenses", f"₹{total:,.2f}")
        col2.metric("Transactions", len(user_df))
        col3.metric("Top Spending", highest_category)

        st.subheader("Spending by Category")

        category_totals = user_df.groupby(
            "Category"
        )["Amount"].sum()

        st.bar_chart(category_totals)

        with st.expander("View expense records"):
            st.dataframe(user_df, use_container_width=True)

    else:
        st.info("Upload your CSV to see your financial dashboard.")

    st.divider()

    st.caption(
        "💛 MoneyMuse AI | For financial education only. "
        "Not personalised financial advice."
    )
