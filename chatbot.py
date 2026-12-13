# chatbot.py
from search_agent import search_product
from order_agent import place_order

def run_loop():
    print("=== AI Agentic Product Bot ===")
    print("Commands you can type:")
    print("  help               – show this prompt and exit")
    print("  search <text>      – ask the model to find a product (text or image)")
    print("  order <product>    – ask the agent to place an order for that product")
    print("  quit               – exit")
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not line:
            continue
        if line.lower() == "help":
            break
        elif line.lower().startswith("search "):
            # Assume the rest is the query; we can also detect an image path.
            query = line[7:]          # strip "search "
            # The LLM will return product details; we just display it.
            result = search_product(query)
            print(f"Search result:\n{result}")
        elif line.lower().startswith("order "):
            # Very naive order – we need product id or name. For demo we just use the word after "order".
            parts = line.split()
            if len(parts) >= 2:
                product_name = parts[1]   # e.g., "iPhone 14"
                # Try to find product_id via a simple DB query or just use a placeholder.
                # For a real implementation you would store product id in product DB.
                # Here we just print a message – the user would normally fill the correct id.
                print(f"Placing order for {product_name} (you'll need product_id).")
            else:
                print("Please give an order with a product name.")
        else:
            print("I don't understand. Type 'help' or try a search/order command.")

if __name__ == "__main__":
    run_loop()