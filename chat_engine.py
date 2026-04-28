from db_executor import create_sqlite_db, run_sql
from sql_generator import generate_sql


def ask_data(question, schema, data):
    """
    Main Phase-2 Query Pipeline

    Input:
        question -> user natural language query
        schema   -> parsed schema
        data     -> generated dataset

    Output:
        sql_query -> generated SQL
        result_df -> query result dataframe
    """

    # Step 1: Create temporary SQLite DB
    conn = create_sqlite_db(data)

    # Step 2: Generate SQL from NL
    sql_query = generate_sql(question, schema)

    # Step 3: Execute SQL
    result_df = run_sql(conn, sql_query)

    return sql_query, result_df