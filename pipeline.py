from ddl_parser import extract_tables_and_columns
from ddl_parser import resolve_table_order
from generator import generate_table_with_llm,detect_derived_fields_with_llm,apply_derived_fields



def generate_full_dataset(ddl_text, num_rows=5):

    schema = extract_tables_and_columns(ddl_text)
    table_order = resolve_table_order(schema)

    data = {}

    for table in table_order:

        rows = generate_table_with_llm(
            table,
            schema,
            data,
            num_rows
        )

        # ✅ Add primary key
        for col, info in schema[table].items():
            if info["primary_key"]:
                for i, row in enumerate(rows, start=1):
                    row[col] = i

        data[table] = rows

        rules = detect_derived_fields_with_llm(table, schema, data)

        if rules:
            apply_derived_fields(table, rules, data, schema)

    return data

def fix_foreign_keys(data, schema):
    import random

    for table, rows in data.items():
        for col, info in schema[table].items():
            fk = info.get("foreign_key")

            if fk:
                ref_table = fk["table"]
                ref_col = fk["column"]

                if ref_table in data and data[ref_table]:
                    ref_values = [r[ref_col] for r in data[ref_table]]

                    for row in rows:
                        if row.get(col) is None:
                            row[col] = random.choice(ref_values)