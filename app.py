import streamlit as st
from pipeline import generate_full_dataset
from ddl_parser import extract_tables_and_columns
from generator import generate_table_with_llm,edit_table_with_llm
from visualizer import detect_chart_type, plot_dataframe
from chat_engine import ask_data
import pandas as pd
import zipfile
import io

st.set_page_config(layout="wide")

# Sidebar
st.sidebar.title("Data Assistant")
tab = st.sidebar.radio(
    "Navigation",
    ["Data Generation", "Talk to your data"]
)

if tab == "Data Generation":

    st.title("Data Generation")

    # Prompt
    user_prompt = st.text_input("Prompt", placeholder="Enter your prompt here...")

    # Upload DDL
    ddl_file = st.file_uploader(
        "Upload DDL Schema",
        type=["sql", "txt", "ddl"]
    )

    # Parameters
    col1, col2 = st.columns(2)

    with col1:
        temperature = st.slider("Temperature", 0.0, 1.0, 0.5)

    with col2:
        num_rows = st.number_input("Rows per table", min_value=1, max_value=1000, value=5)

    # Generate
    if st.button("Generate"):

        if ddl_file is None:
            st.error("Please upload a DDL file")
        else:
            ddl_text = ddl_file.read().decode("utf-8")

            with st.spinner("Generating data..."):
                data = generate_full_dataset(ddl_text, num_rows)

            # store everything
            st.session_state["data"] = data
            st.session_state["schema"] = extract_tables_and_columns(ddl_text)

    # ---------------- PREVIEW ----------------
    if "data" in st.session_state:

        data = st.session_state["data"]
        schema = st.session_state["schema"]

        st.subheader("Data Preview")

        table_names = list(data.keys())

        selected_table = st.selectbox("Select Table", table_names)

        st.session_state["selected_table"] = selected_table

        st.dataframe(data[selected_table])

        # ---------------- EDIT ----------------
        st.subheader("Modify Table")

        edit_prompt = st.text_input(
            "Enter quick edit instructions...",
            key="edit_prompt"
        )

        if st.button("Submit"):
            def merge_rows(old_rows, new_rows, schema, table):
                if not new_rows:
                    return old_rows

                # ✅ correct PK
                pk = None
                for col, info in schema[table].items():
                    if info["primary_key"]:
                        pk = col
                        break

                if not pk:
                    return old_rows  # fallback

                new_map = {
                    row.get(pk): row
                    for row in new_rows
                    if pk in row
                }

                merged = []

                for row in old_rows:
                    row_id = row.get(pk)

                    if row_id in new_map:
                        merged.append(new_map[row_id])
                    else:
                        merged.append(row)

                return merged
            
            if edit_prompt.strip() == "":
                st.warning("Enter instructions first")
            else:
                old_rows = st.session_state["data"][selected_table]
                llm_rows = edit_table_with_llm(
                    selected_table,
                    old_rows,
                    edit_prompt
                )

                updated_rows = merge_rows(
                    old_rows,
                    llm_rows,
                    schema,
                    selected_table
                )

                # assign primary key properly
                for col, info in schema[selected_table].items():
                    if info["primary_key"]:
                        for i, row in enumerate(updated_rows, start=1):
                            row[col] = i

                st.session_state["data"][selected_table] = updated_rows

                st.success(f"{selected_table} updated!")
                # 🔥 SHOW COMPARISON
                st.subheader("Comparison")

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("### Before")
                    st.dataframe(old_rows)

                with col2:
                    st.markdown("### After")
                    st.dataframe(updated_rows)

    # ---------------- DOWNLOAD ----------------
    def convert_to_csv_zip(data):
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w") as zf:
            for table, rows in data.items():
                df = pd.DataFrame(rows)
                csv_bytes = df.to_csv(index=False).encode("utf-8")
                zf.writestr(f"{table}.csv", csv_bytes)

        return zip_buffer.getvalue()

    if "data" in st.session_state:
        zip_data = convert_to_csv_zip(st.session_state["data"])

        st.download_button(
            label="Download CSV Zip",
            data=zip_data,
            file_name="synthetic_data.zip",
            mime="application/zip"
        )


elif tab == "Talk to your data":

    st.title("Talk to Your Data")

    if "data" not in st.session_state:
        st.warning("Please generate data first.")
        st.stop()

    

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    user_question = st.chat_input("Ask a question about your data...")

    if user_question:

        schema = st.session_state["schema"]
        data = st.session_state["data"]

        try:
            sql_query, result_df = ask_data(
                user_question,
                schema,
                data
            )

            st.session_state["last_df"] = result_df

            st.session_state["chat_history"].append({
                "question": user_question,
                "sql": sql_query,
                "result": result_df
            })

        except Exception as e:
            st.error(str(e))

    # Render Chat History
    for chat in st.session_state["chat_history"]:

        with st.chat_message("user"):
            st.write(chat["question"])

        with st.chat_message("assistant"):
            st.code(chat["sql"], language="sql")
            st.dataframe(chat["result"])

    chart_type = detect_chart_type(user_question) if user_question else None

    if chart_type:

        st.subheader("Visualization")

        if "last_df" in st.session_state:
            plot_dataframe(st.session_state["last_df"], chart_type)
        else:
            st.warning("No previous query result available for visualization.")