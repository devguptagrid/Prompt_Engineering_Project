from vertexai.preview.generative_models import GenerativeModel
import vertexai
import json

vertexai.init(project="gd-gcp-gridu-genai", location="us-central1")

model = GenerativeModel("gemini-2.0-flash")

def detect_derived_fields_with_llm(table_name, schema, existing_data):
    import json

    columns = list(schema[table_name].keys())

    fk_info = []
    for col, info in schema[table_name].items():
        if info["foreign_key"]:
            fk_info.append(
                f"{col} -> {info['foreign_key']['table']}.{info['foreign_key']['column']}"
            )

    prompt = f"""
Analyze this SQL table.

Table: {table_name}

Columns:
{columns}

Foreign Keys:
{fk_info}

Task:
Identify derived (computed) columns.

Return ONLY JSON list like:

[
  {{
    "target": "subtotal",
    "operation": "multiply",
    "operands": ["price", "quantity"],
    "source": {{
      "price": "menu"
    }}
  }}
]

Rules:
- Only include if clearly derived
- Use operations: multiply, add, subtract, divide
- Return [] if none
- No explanation
"""

    response = model.generate_content(prompt)
    text = response.text.strip()

    if "```" in text:
        text = text.split("```")[1]

    if text.startswith("json"):
        text = text[4:].strip()

    start = text.find("[")
    end = text.rfind("]") + 1
    text = text[start:end]

    try:
        return json.loads(text)
    except:
        print("⚠️ Failed parsing derived rules")
        print(text)
        return []
    

def apply_derived_fields(table, rules, data, schema):

    for rule in rules:
        target = rule["target"]
        op = rule["operation"]
        operands = rule["operands"]
        source = rule.get("source", {})

        for row in data[table]:
            values = []

            for operand in operands:

                # From another table (e.g., price from menu)
                if operand in source:
                    ref_table = source[operand]
                    # ❌ skip if same table
                    if ref_table == table:
                        continue

                    # ❌ skip if no FK relationship exists
                    fk_exists = any(
                        info["foreign_key"] and info["foreign_key"]["table"] == ref_table
                        for info in schema[table].values()
                    )

                    if not fk_exists:
                        continue
                    # find FK column pointing to that table
                    fk_col = None
                    for col, info in schema[table].items():
                        if info["foreign_key"] and info["foreign_key"]["table"] == ref_table:
                            fk_col = col
                            break

                    if fk_col is None:
                        print(f"⚠️ No FK found from {table} → {ref_table}")
                        continue  # skip this rule safely

                    ref_id = row.get(fk_col)

                    if ref_id is None:
                        continue

                    ref_row = next(
                        (r for r in data[ref_table]
                        if r.get(list(schema[ref_table].keys())[0]) == ref_id),
                        None
                    )

                    if ref_row is None:
                        continue

                    values.append(ref_row[operand])

                else:
                    if operand == target:
                        continue  # skip self-reference

                    if operand not in row:
                        continue  # skip missing columns

                    val = row.get(operand)

                    try:
                        val = float(val)
                    except:
                        continue

                    values.append(val)

            # convert + validate values
            clean_values = []
            if len(values) < 2:
                continue
            for v in values:
                try:
                    v = float(v)
                except:
                    continue
                clean_values.append(v)

            # skip if invalid
            if len(clean_values) != len(values):
                continue
            # Apply operation
            if op == "multiply":
                result = 1
                for v in values:
                    result *= v

            elif op == "add":
                result = sum(values)

            elif op == "subtract":
                result = values[0] - values[1]

            elif op == "divide":
                result = values[0] / values[1]

            else:
                continue

            row[target] = round(result, 2)


def generate_table_with_llm(table_name, schema, existing_data, num_rows=5):
    

    columns = schema[table_name]

    col_desc = []
    for col, info in columns.items():
        if not info["primary_key"]:
            col_desc.append(f"{col} ({info['type']})")

    fk_constraints = []
    for col, info in columns.items():
        if info["foreign_key"]:
            ref_table = info["foreign_key"]["table"]
            ref_col = info["foreign_key"]["column"]

            if ref_table in existing_data and existing_data[ref_table]:
                values = [row[ref_col] for row in existing_data[ref_table]]
                fk_constraints.append(f"{col} must be one of {values}")
            else:
                # 🔥 allow temporary FK
                fk_constraints.append(f"{col} can be NULL or any integer (will be fixed later)")
    fk_text = "\n".join(f"- {fk}" for fk in fk_constraints)
    prompt = f"""
Generate {num_rows} realistic rows for table '{table_name}'.

Columns:
{col_desc}

Rules:
- Generate realistic human-like data (names, addresses, etc.)
- Follow SQL types strictly
{fk_text}

- Dates should be realistic (YYYY-MM-DD)
- Emails should be valid
- Addresses should look real

DO NOT include:
- primary keys
- explanations
- markdown
- the word "json"

Return ONLY valid JSON array.
"""

    response = model.generate_content(prompt)
    text = response.text.strip()

    # Clean response
    if "```" in text:
        text = text.split("```")[1]

    if text.startswith("json"):
        text = text[4:].strip()

    start = text.find("[")
    end = text.rfind("]") + 1
    text = text[start:end]

    try:
        data = json.loads(text)
    except:
        print(f"⚠️ Failed parsing {table_name}")
        print(text)
        data = []

    return data


def edit_table_with_llm(table_name, rows, instruction):
    import json

    prompt = f"""
You are given a table in JSON.

Table: {table_name}

Data:
{rows}

Instruction:
{instruction}

Task:
- You MUST include primary key column in every row
- Do NOT remove or change primary key values
- Return FULL row structure
- Modify ONLY what is asked
- DO NOT change other fields
- DO NOT regenerate full table
- Keep all existing values unless modification is required

Return ONLY updated JSON array.
No explanation.
"""

    response = model.generate_content(prompt)
    text = response.text.strip()

    # clean response
    if "```" in text:
        text = text.split("```")[1]

    if text.startswith("json"):
        text = text[4:].strip()

    start = text.find("[")
    end = text.rfind("]") + 1
    text = text[start:end]

    try:
        return json.loads(text)
    except:
        print("⚠️ Edit parsing failed")
        print(text)
        return rows  # fallback
    
