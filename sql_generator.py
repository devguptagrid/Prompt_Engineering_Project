from vertexai.preview.generative_models import GenerativeModel
import vertexai

vertexai.init(
    project="gd-gcp-gridu-genai",
    location="us-central1"
)

model = GenerativeModel("gemini-2.0-flash")


def format_schema_for_prompt(schema):
    """
    Converts parsed schema dict into readable text for LLM prompt.
    """

    schema_text = ""

    for table, columns in schema.items():
        schema_text += f"\nTable: {table}\n"

        for col, info in columns.items():
            schema_text += f"  - {col}: {info['type']}\n"

    return schema_text


def generate_sql(user_question, schema):
    prompt = f"""
Convert the user's question into SQL.

Schema:
{schema}

Rules:
- Return ONLY SQL query
- No explanation
- No markdown
- No code fences
- No word like 'sql' or 'sqlite'

User Question:
{user_question}
"""

    response = model.generate_content(prompt)

    sql = response.text.strip()

    # Remove markdown fences
    sql = sql.replace("```sql", "")
    sql = sql.replace("```", "")

    # Remove common prefixes
    prefixes = ["sql", "sqlite", "SQL", "SQLite"]
    for prefix in prefixes:
        if sql.startswith(prefix):
            sql = sql[len(prefix):].strip()

    # Keep only SQL starting from SELECT
    select_idx = sql.upper().find("SELECT")
    if select_idx != -1:
        sql = sql[select_idx:]

    return sql.strip()