import streamlit as st
import pandas as pd

from student import render_dashboard as render_student_dashboard


st.set_page_config(
    page_title="Dashboard",
    page_icon="📊",
    layout="wide"
)

selected_dashboard = st.sidebar.radio(
    "Choose Dashboard",
    ["Student Performance", "Personal Finance"]
)

if selected_dashboard == "Student Performance":
    render_student_dashboard()
else:
    st.title("💰 Personal Finance Dashboard")
    st.header("Manage Your Money")

    if "transactions" not in st.session_state:
        st.session_state.transactions = []

    st.subheader("Add New Transaction")

    transaction_type = st.selectbox(
        "Select Type",
        ["Income", "Expense"]
    )

    name = st.text_input("Enter Description")

    amount = st.number_input(
        "Enter Amount",
        min_value=0.0,
        step=100.0
    )

    category = st.selectbox(
        "Select Category",
        ["Food", "Travel", "Shopping", "Education", "Salary", "Other"]
    )

    if st.button("Add Transaction"):
        if name and amount > 0:
            st.session_state.transactions.append({
                "Type": transaction_type,
                "Description": name,
                "Amount": amount,
                "Category": category
            })
            st.success("Transaction Added Successfully!")
        else:
            st.warning("Enter valid details")

    df = pd.DataFrame(st.session_state.transactions)

    st.divider()
    st.subheader("Finance Summary")

    if not df.empty:
        income = df[df["Type"] == "Income"]["Amount"].sum()
        expenses = df[df["Type"] == "Expense"]["Amount"].sum()
        balance = income - expenses

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", f"₹{income:.2f}")
        col2.metric("Total Expenses", f"₹{expenses:.2f}")
        col3.metric("Remaining Balance", f"₹{balance:.2f}")

        st.divider()
        st.subheader("Transaction Details")
        st.dataframe(df, use_container_width=True)

        st.subheader("Expense Analysis")
        expense_df = df[df["Type"] == "Expense"]

        if not expense_df.empty:
            chart_data = expense_df.groupby("Category")["Amount"].sum()
            st.bar_chart(chart_data)

        st.subheader("Income vs Expenses")
        summary = pd.DataFrame(
            {"Amount": [income, expenses]},
            index=["Income", "Expenses"]
        )
        st.bar_chart(summary)
    else:
        st.info("No transactions added yet.")

    st.caption("Personal Finance Dashboard using Python")
