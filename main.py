from ddl_parser import extract_tables_and_columns
from ddl_parser import resolve_table_order
from generator import generate_dummy_data
from llm import generate_orders_with_llm,generate_order_items_with_llm

with open("Schemas/restau_schema.ddl", "r") as f:
    ddl = f.read()

schema = extract_tables_and_columns(ddl)

#print(schema)

schema = extract_tables_and_columns(ddl)
order = resolve_table_order(schema)

#print(order)


data = generate_dummy_data(schema, order, num_rows=3)

for table, rows in data.items():
    print(f"\nTable: {table}")
    for row in rows:
        print(row)

orders_llm = generate_orders_with_llm(
    data["customers"],
    data["restaurants"]
)

print(orders_llm)

order_items_llm = generate_order_items_with_llm(
    orders_llm,
    data["menu"]
)

print(order_items_llm)