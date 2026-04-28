from pipeline import generate_full_dataset

with open("Schemas/restau_schema.ddl", "r") as f:
    ddl = f.read()

data = generate_full_dataset(ddl, num_rows=5)

for table, rows in data.items():
    print(f"\nTable: {table}")
    for row in rows:
        print(row)