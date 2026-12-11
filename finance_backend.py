
import os
import pandas as pd
import numpy as np
import faiss

from google import genai
from google.genai import types

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

# Gemini API connection
API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key is missing!")

client = genai.Client(api_key=API_KEY)

embedding_model = "gemini-embedding-2"
generation_model = "gemini-3.5-flash-lite"

print("Finance backend initialized!")

# Financial Knowledge Base

financial_knowledge = [

    {
        "topic": "Budgeting",
        "content": """
        Budgeting is the process of planning income and expenses.
        It helps individuals control spending and manage money.
        The 50/30/20 rule suggests allocating 50 percent of
        income to needs, 30 percent to wants and 20 percent
        to savings and debt repayment.
        """
    },

    {
        "topic": "Saving Money",
        "content": """
        Saving means keeping a portion of income for future use.
        Consistent saving helps achieve financial goals.
        Reducing unnecessary expenses and automating savings
        are useful saving strategies.
        """
    },

    {
        "topic": "Emergency Fund",
        "content": """
        An emergency fund is money reserved for unexpected
        expenses such as medical emergencies or job loss.
        A common guideline is to aim for three to six months
        of essential living expenses.
        """
    },

    {
        "topic": "Simple Interest",
        "content": """
        Simple interest is calculated only on the original
        principal amount.
        Formula: SI = (P * R * T) / 100.
        """
    },

    {
        "topic": "Compound Interest",
        "content": """
        Compound interest is calculated on the principal
        and previously accumulated interest.
        Formula: A = P(1 + R/100)^T.
        Compound growth can increase savings over time.
        """
    },

    {
        "topic": "Inflation",
        "content": """
        Inflation refers to an increase in the general price
        level of goods and services over time.
        It reduces the purchasing power of money.
        """
    },

    {
        "topic": "Debt Management",
        "content": """
        Debt management means planning and controlling
        borrowed money and repayments.
        Paying bills on time and understanding interest rates
        can help manage debt responsibly.
        """
    }

]

print("Financial knowledge base added!")
print("Total topics:", len(financial_knowledge))

# Create text chunks

chunks = []

for document in financial_knowledge:

    paragraphs = document["content"].strip().split("\n")

    for paragraph in paragraphs:

        paragraph = paragraph.strip()

        if paragraph:
            chunks.append({
                "topic": document["topic"],
                "text": paragraph
            })


# Generate embeddings

texts = [chunk["text"] for chunk in chunks]

embeddings = []

for text in texts:

    embedding_response = client.models.embed_content(
        model=embedding_model,
        contents=text
    )

    embeddings.append(
        embedding_response.embeddings[0].values
    )


# Create FAISS index

embedding_matrix = np.array(
    embeddings,
    dtype="float32"
)

faiss.normalize_L2(embedding_matrix)

index = faiss.IndexFlatIP(
    embedding_matrix.shape[1]
)

index.add(embedding_matrix)


print("RAG system initialized!")
print("Total text chunks:", len(chunks))
print("Total vectors:", index.ntotal)

# Adaptive knowledge retrieval

def retrieve_knowledge(question):

    query_response = client.models.embed_content(
        model=embedding_model,
        contents=question
    )

    query_embedding = np.array(
        [query_response.embeddings[0].values],
        dtype="float32"
    )

    faiss.normalize_L2(query_embedding)

    distances, indices = index.search(query_embedding, 3)

    retrieval_depth = 3

    if distances[0][0] < 0.50:
        distances, indices = index.search(query_embedding, 5)
        retrieval_depth = 5

    retrieved_chunks = []

    for i in indices[0]:
        if i != -1:
            retrieved_chunks.append(chunks[i])

    return retrieved_chunks, retrieval_depth


# Expense analysis

def categorize_expense(description):

    description = str(description).lower()

    if any(word in description for word in ["grocery", "restaurant", "food"]):
        return "Food"
    elif any(word in description for word in ["bus", "cab", "taxi"]):
        return "Transport"
    elif any(word in description for word in ["book", "course", "college"]):
        return "Education"
    elif "shopping" in description:
        return "Shopping"
    elif any(word in description for word in ["movie", "game"]):
        return "Entertainment"
    else:
        return "Other"


def get_expense_context(data):

    data = data.copy()

    if "Category" not in data.columns:
        data["Category"] = data["Description"].apply(categorize_expense)

    total = data["Amount"].sum()

    category_totals = data.groupby("Category")["Amount"].sum()

    highest_category = category_totals.idxmax()

    return f"""
    Total Expenses: ₹{total}
    Category-wise Expenses:
    {category_totals.to_string()}
    Highest Spending Category: {highest_category}
    """


print("Retrieval and expense functions added!")


def get_monthly_summary(data):
    df = data.copy()

    # Convert dates into datetime format
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")

    df = df.dropna(subset=["Date", "Amount"])

    if df.empty:
        return "No valid expense records available."

    # Extract month
    df["Month"] = df["Date"].dt.to_period("M").astype(str)

    # Monthly total
    monthly_totals = df.groupby("Month")["Amount"].sum()

    # Category-wise totals
    if "Category" not in df.columns:
        df["Category"] = df["Description"].apply(categorize_expense)

    category_totals = df.groupby("Category")["Amount"].sum()

    highest_category = category_totals.idxmax()

    return f"""
    MONTHLY EXPENSE SUMMARY

    Month-wise Expenses:
    {monthly_totals.to_string()}

    Category-wise Expenses:
    {category_totals.to_string()}

    Highest Spending Category: {highest_category}

    Total Expenses: ₹{df["Amount"].sum():,.2f}
    """



# ---------------- CALCULATOR TOOL ----------------

def calculator_tool(operation, a, b):
    """
    Calculator tool for financial calculations.
    Supports addition, subtraction, multiplication,
    division and percentage calculations.
    """

    a = float(a)
    b = float(b)

    if operation == "add":
        result = a + b

    elif operation == "subtract":
        result = a - b

    elif operation == "multiply":
        result = a * b

    elif operation == "divide":
        if b == 0:
            return "Error: Cannot divide by zero."
        result = a / b

    elif operation == "percentage":
        result = (a / 100) * b

    else:
        return "Error: Unsupported calculator operation."

    return round(result, 2)


# LangGraph Agent State

class FinanceState(TypedDict):
    question: str
    route: str
    answer: str
    expense_context: str
    knowledge_context: str


# Question classification

def classify_question(state: FinanceState):

    question = state["question"].lower()

    expense_words = [
        "expense", "expenses", "spend", "spent",
        "spending", "my food", "my shopping",
        "my transport", "my expenses"
    ]

    knowledge_words = [
        "what is", "explain", "define",
        "budget", "budgeting", "save", "saving",
        "savings", "inflation", "interest",
        "emergency fund", "debt"
    ]

    needs_expenses = any(word in question for word in expense_words)
    needs_knowledge = any(word in question for word in knowledge_words)

    if needs_expenses and needs_knowledge:
        route = "both"
    elif needs_expenses:
        route = "expense"
    else:
        route = "knowledge"

    return {"route": route}


# Generate the final answer


def answer_question(question, data):

    import re

    # Detect and extract a basic calculation
    def extract_calculation(question):

        q = question.lower().replace(",", "")

        # Example: 20% of 5000
        match = re.search(
            r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)",
            q
        )

        if match:
            return {
                "operation": "percentage",
                "a": float(match.group(1)),
                "b": float(match.group(2))
            }

        # Example: 200 + 300
        match = re.search(
            r"(\d+(?:\.\d+)?)\s*([+\-*/])\s*(\d+(?:\.\d+)?)",
            q
        )

        if match:
            operations = {
                "+": "add",
                "-": "subtract",
                "*": "multiply",
                "/": "divide"
            }

            return {
                "operation": operations[match.group(2)],
                "a": float(match.group(1)),
                "b": float(match.group(3))
            }

        return None

    def classify_with_calculator(state):

        calculation = extract_calculation(state["question"])

        if calculation:
            return {"route": "calculation"}

        return classify_question(state)

    def prepare_context(state):

        expense_context = ""
        knowledge_context = ""

        if state["route"] in ["expense", "both"]:
            expense_context = get_expense_context(data)

        if state["route"] in ["knowledge", "both"]:
            results, depth = retrieve_knowledge(state["question"])

            knowledge_context = "\n\n".join(
                [
                    f"Topic: {item['topic']}\n{item['text']}"
                    for item in results
                ]
            )

            print("Adaptive retrieval depth:", depth)

        if state["route"] == "calculation":

            calculation = extract_calculation(state["question"])

            result = calculator_tool(
                calculation["operation"],
                calculation["a"],
                calculation["b"]
            )

            expense_context = (
                f"Calculator operation: {calculation['operation']}\n"
                f"First value: {calculation['a']}\n"
                f"Second value: {calculation['b']}\n"
                f"Calculated result: {result}"
            )

            print("Calculator tool invoked successfully.")

        return {
            "expense_context": expense_context,
            "knowledge_context": knowledge_context
        }

    def generate_answer(state):

        prompt = f"""
        You are a Personal Finance Education Assistant.

        User Question: {state['question']}

        Actual Expense Data:
        {state['expense_context']}

        Retrieved Financial Knowledge:
        {state['knowledge_context']}

        Instructions:
        - Use actual expense data when available.
        - Use retrieved knowledge when available.
        - If a calculator result is provided, use that exact result.
        - Never invent financial figures.
        - Explain concepts in simple language.
        - Provide educational guidance, not personalised
          investment advice.
        """

        response = client.models.generate_content(
            model=generation_model,
            contents=prompt
        )

        return {"answer": response.text}

    graph_builder = StateGraph(FinanceState)

    graph_builder.add_node("classify", classify_with_calculator)
    graph_builder.add_node("retrieve", prepare_context)
    graph_builder.add_node("generate", generate_answer)

    graph_builder.add_edge(START, "classify")
    graph_builder.add_edge("classify", "retrieve")
    graph_builder.add_edge("retrieve", "generate")
    graph_builder.add_edge("generate", END)

    finance_graph = graph_builder.compile()

    initial_state = {
        "question": question,
        "route": "",
        "answer": "",
        "expense_context": "",
        "knowledge_context": ""
    }

    result = finance_graph.invoke(initial_state)

    return result["answer"]



print("LangGraph finance agent added successfully!")
