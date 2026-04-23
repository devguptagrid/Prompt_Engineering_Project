from vertexai.preview.generative_models import GenerativeModel
import vertexai
import json

vertexai.init(project="gd-gcp-gridu-genai", location="us-central1")

model = GenerativeModel("gemini-2.0-flash")


def generate_orders_with_llm(customers, restaurants, num_rows=3):
    customer_ids = [c["customer_id"] for c in customers]
    restaurant_ids = [r["restaurant_id"] for r in restaurants]

    prompt = f"""
    Generate {num_rows} realistic rows for an 'orders' table.

    Rules:
    - customer_id must be one of: {customer_ids}
    - restaurant_id must be one of: {restaurant_ids}
    - total_amount should be realistic (10–100)
    - payment_method: ['cash', 'credit card', 'online payment', 'gift card']
    - order_status: ['pending', 'processing', 'shipped', 'delivered', 'cancelled', 'refunded']

    Return ONLY a valid JSON array.
    Do NOT include:
    - any explanation
    - any text before or after
    - the word "json"
    - markdown formatting

    Output must start with '[' and end with ']'
    Return ONLY JSON list like:
    [
    {{
        "customer_id": 1,
        "restaurant_id": 2,
        "order_date": "2024-01-10",
        "total_amount": 45.5,
        "payment_method": "cash",
        "order_status": "delivered",
        "delivery_address": "some address"
    }}
    ]

    """

    response = model.generate_content(prompt)

    text = response.text.strip()

    # Remove markdown if present
    if "```" in text:
        text = text.split("```")[1]

    # Remove 'json' prefix if present
    if text.startswith("json"):
        text = text[4:].strip()

    # Extract only JSON array
    start = text.find("[")
    end = text.rfind("]") + 1
    text = text[start:end]

    try:
        data = json.loads(text)
    except Exception as e:
        print("⚠️ Failed to parse JSON")
        print(text)
        data = []
    for i, row in enumerate(data, start=1):
        row["order_id"] = i
    return data


def generate_order_items_with_llm(orders, menu, num_rows=5):
    order_ids = [o["order_id"] for o in orders]
    
    menu_info = [
        {"menu_id": m["menu_id"], "price": m["price"]}
        for m in menu
    ]

    prompt = f"""
    Generate {num_rows} realistic rows for an 'order_items' table.

    Rules:
    - order_id must be one of: {order_ids}
    - menu_id must be chosen from the menu below

    Menu:
    {menu_info}

    - quantity should be between 1 and 5
    - DO NOT include subtotal
    - include a short "special_instructions" string (or empty)
    Return ONLY a valid JSON array.
    Do NOT include:
    - any explanation
    - any text before or after
    - markdown formatting
    - the word "json"

    Output must start with '[' and end with ']'

    Example:
    [
    {{
        "order_id": 1,
        "menu_id": 2,
        "quantity": 2,
        "subtotal": 59.5,
        "special_instructions": "no onions"
    }}
    ]
    """
    response = model.generate_content(prompt)
    text = response.text.strip()

    # Clean output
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
        print("⚠️ Failed to parse JSON")
        print(text)
        data = []
    price_map = {m["menu_id"]: m["price"] for m in menu}

    for i, row in enumerate(data, start=1):
        row["order_item_id"] = i
        
        price = price_map[row["menu_id"]]
        quantity = row["quantity"]
        
        row["subtotal"] = round(price * quantity, 2)
    return data