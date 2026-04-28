import re

def split_columns_safely(text):
    parts = []
    current = ""
    bracket_level = 0

    for char in text:
        if char == "(":
            bracket_level += 1
        elif char == ")":
            bracket_level -= 1

        if char == "," and bracket_level == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char

    if current:
        parts.append(current.strip())

    return parts


def extract_tables_and_columns(ddl_text):
    ddl_text = re.sub(r"--.*", "", ddl_text)
    ddl_text = ddl_text.lower()

    pattern = r"create\s+table\s+(\w+)\s*\((.*?)\);"
    matches = re.findall(pattern, ddl_text, re.DOTALL)

    schema = {}

    for table_name, table_content in matches:
        columns = {}

        lines = split_columns_safely(table_content)

        CONSTRAINT_KEYWORDS = [
        "primary", "not", "unique", "default",
        "check", "references", "constraint","null"
        ]

        for line in lines:
            line = line.strip()

            if not line:
                continue

            if line.startswith("primary key") or line.startswith("foreign key"):
                continue

            match = re.match(r"(\w+)\s+(.*)", line)

            if not match:
                continue

            column_name = match.group(1)
            rest = match.group(2)

            type_parts = []

            for word in rest.split():
                if word in CONSTRAINT_KEYWORDS:
                    break
                type_parts.append(word)

            column_type = " ".join(type_parts)

            column_info = {
            "type": column_type,
            "primary_key": False,
            "not_null": False,
            "unique": False,
            "foreign_key": None
            }

            if "primary key" in line:
                column_info["primary_key"] = True

            if "not null" in line:
                column_info["not_null"] = True

            if "unique" in line:
                column_info["unique"] = True

            columns[column_name] = column_info

            for line in lines:
                line = line.strip()

                # PRIMARY KEY (column)
                pk_match = re.match(r"primary key\s*\((\w+)\)", line)
                if pk_match:
                    col = pk_match.group(1)
                    if col in columns:
                        columns[col]["primary_key"] = True
                if column_info["primary_key"]:
                    column_info["not_null"] = True
                # FOREIGN KEY (col) REFERENCES table(col)
                fk_match = re.match(
                    r"foreign key\s*\((\w+)\)\s*references\s*(\w+)\s*\((\w+)\)",
                    line
                )

                if fk_match:
                    col, ref_table, ref_col = fk_match.groups()
                    if col in columns:
                        columns[col]["foreign_key"] = {
                            "table": ref_table,
                            "column": ref_col
                        }
        schema[table_name] = columns

    return schema

def resolve_table_order(schema):
    # Step 1: Build dependency map
    dependencies = {}

    for table, cols in schema.items():
        deps = set()

        for col_info in cols.values():
            fk = col_info.get("foreign_key")
            if fk:
                deps.add(fk["table"])

        dependencies[table] = deps

    order = []
    remaining = set(schema.keys())

    # Step 2: Resolve order
    while remaining:
        progress = False

        for table in list(remaining):
            if dependencies[table].issubset(set(order)):
                order.append(table)
                remaining.remove(table)
                progress = True

        if not progress:
            print("⚠️ Circular dependency detected — using fallback order")
            return list(schema.keys())

    return order