##converting json dataset into sql format

import sqlite3 #Python built-in SQLite engine.
import pandas as pd


def create_sqlite_db(data):
    """
    Creates an in-memory SQLite database
    from generated dataset dictionary.

    Parameters:
        data (dict):
            {
                "table_name": [row_dicts]
            }

    Returns:
        sqlite3.Connection
    """

    conn = sqlite3.connect(":memory:") #Creates temporary DB in RAM.

    for table_name, rows in data.items():

        if not rows:
            continue

        df = pd.DataFrame(rows) #Convert Rows to DataFrame

        df.to_sql( #Write Table to SQLite
            table_name,
            conn,
            index=False,
            if_exists="replace"
        )

    return conn


def run_sql(conn, query):
    """
    Executes SQL query on SQLite DB
    and returns pandas DataFrame.
    """

    try:
        df = pd.read_sql_query(query, conn) #Runs SQL and returns DataFrame.
        return df

    except Exception as e:
        raise Exception(f"SQL Execution Error: {str(e)}")