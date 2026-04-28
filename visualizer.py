import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st


def detect_chart_type(user_query):
    q = user_query.lower()

    if "bar" in q:
        return "bar"
    elif "line" in q:
        return "line"
    elif "pie" in q:
        return "pie"
    elif "scatter" in q:
        return "scatter"

    return None


def plot_dataframe(df, chart_type):
    if df.empty:
        st.warning("No data to visualize.")
        return

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = df.select_dtypes(exclude=["number"]).columns.tolist()

    if not numeric_cols:
        st.warning("No numeric columns available for plotting.")
        return

    plt.figure(figsize=(8, 4))

    if chart_type == "bar":
        if categorical_cols:
            sns.barplot(
                x=df[categorical_cols[0]],
                y=df[numeric_cols[0]]
            )

    elif chart_type == "line":
        sns.lineplot(
            x=df.index,
            y=df[numeric_cols[0]]
        )

    elif chart_type == "pie":
        if categorical_cols:
            plt.pie(
                df[numeric_cols[0]],
                labels=df[categorical_cols[0]],
                autopct="%1.1f%%"
            )

    elif chart_type == "scatter":
        if len(numeric_cols) >= 2:
            sns.scatterplot(
                x=df[numeric_cols[0]],
                y=df[numeric_cols[1]]
            )

    st.pyplot(plt)
    plt.clf()