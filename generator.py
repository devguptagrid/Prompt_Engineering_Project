import random

def generate_dummy_data(schema, order, num_rows=5):
    data = {}

    for table in order:
        table_data = []
        columns = schema[table]

        for i in range(1, num_rows + 1):
            row = {}

            for col_name, col_info in columns.items():
                col_type = col_info["type"]
                fk = col_info["foreign_key"]

                # PRIMARY KEY
                
                if col_info["primary_key"]:
                    row[col_name] = i
                elif col_name == "rating":
                    row[col_name] = random.randint(1, 5)
                elif col_name == "quantity":
                    row[col_name] = random.randint(1, 5)
                # FOREIGN KEY
                elif fk:
                    ref_table = fk["table"]
                    ref_data = data[ref_table]
                    row[col_name] = random.choice(ref_data)[fk["column"]]

                # TYPE HANDLING
                elif "int" in col_type:
                    row[col_name] = random.randint(1, 100)

                elif "varchar" in col_type or "text" in col_type:
                    row[col_name] = f"{col_name}_{i}"

                elif "decimal" in col_type:
                    row[col_name] = round(random.uniform(10, 100), 2)

                elif "enum" in col_type:
                    values = [v.strip() for v in col_type[col_type.find("(")+1 : col_type.find(")")].replace("'", "").split(",")]
                    row[col_name] = random.choice(values)

                elif "date" in col_type:
                    row[col_name] = f"2024-01-{random.randint(1,28):02d}"

                elif "boolean" in col_type:
                    row[col_name] = random.choice([True, False])
                
                else:
                    row[col_name] = None

            table_data.append(row)
            # Handle start_date + termination_date pair
            if "join_date" in row and "termination_date" in row:
                start = random.randint(1, 20)
                end = random.randint(start, 28)

                row["join_date"] = f"2024-01-{start:02d}"
                row["termination_date"] = f"2024-01-{end:02d}"

        data[table] = table_data

    return data