import sqlite3

from db import clear_memory, init_db, load_memory, save_memory
from order_agent import get_or_create_user, place_order, resolve_order_intent
from search_agent import find_product_matches, search_product

MEMORY_CONTEXT_LIMIT = 12


def _remember(
    memory: list[dict[str, str]],
    role: str,
    content: str,
) -> None:
    save_memory(role, content)
    memory.append({"role": role, "content": content})
    del memory[:-MEMORY_CONTEXT_LIMIT]


def _ask(
    prompt: str,
    memory: list[dict[str, str]],
    input_fn,
    remember: bool = True,
) -> str:
    answer = input_fn(prompt).strip()
    if remember:
        _remember(memory, "user", answer)
    return answer


def _handle_order(
    request: str,
    memory: list[dict[str, str]],
    user_id: int | None,
    input_fn=input,
) -> tuple[int | None, str]:
    prior_history = list(memory[-MEMORY_CONTEXT_LIMIT:])
    _remember(memory, "user", f"order {request}")

    try:
        candidates = find_product_matches(request, prior_history)
        if not candidates:
            response = "I couldn't find a matching product in the catalog."
            _remember(memory, "assistant", response)
            return user_id, response

        product_id, quantity = resolve_order_intent(
            request,
            candidates,
            prior_history,
        )
    except RuntimeError as error:
        response = f"I couldn't prepare that order: {error}"
        _remember(memory, "assistant", response)
        return user_id, response

    product = next(
        (candidate for candidate in candidates if candidate["id"] == product_id),
        None,
    )
    if product is None:
        response = "I couldn't identify a product from the catalog. Please try again."
        _remember(memory, "assistant", response)
        return user_id, response

    if quantity is None:
        quantity_text = _ask("Quantity (or 'cancel'): ", memory, input_fn)
        if quantity_text.casefold() == "cancel":
            response = "Order cancelled."
            _remember(memory, "assistant", response)
            return user_id, response
        try:
            quantity = int(quantity_text)
        except ValueError:
            response = "Please enter a whole-number quantity. No order was placed."
            _remember(memory, "assistant", response)
            return user_id, response
        if quantity <= 0:
            response = "Quantity must be greater than zero. No order was placed."
            _remember(memory, "assistant", response)
            return user_id, response

    name = ""
    email = ""
    if user_id is None:
        name = _ask(
            "Shopper name (or 'cancel'): ",
            memory,
            input_fn,
            remember=False,
        )
        if name.casefold() == "cancel":
            response = "Order cancelled."
            _remember(memory, "assistant", response)
            return user_id, response
        email = _ask(
            "Shopper email (not saved in chat memory): ",
            memory,
            input_fn,
            remember=False,
        )
        if not name or "@" not in email or " " in email:
            response = "Please provide a name and valid email. No order was placed."
            _remember(memory, "assistant", response)
            return user_id, response

    price = product["price"]
    price_text = (
        f"${price:.2f}"
        if isinstance(price, (int, float))
        else "price not listed"
    )
    confirmation = _ask(
        f"Confirm order: {quantity} x {product['name']} at "
        f"{price_text} each? (yes/no): ",
        memory,
        input_fn,
    )
    if confirmation.casefold() not in {"yes", "y"}:
        response = "Order cancelled; nothing was saved."
        _remember(memory, "assistant", response)
        return user_id, response

    try:
        if user_id is None:
            user_id = get_or_create_user(name, email)
        order_id = place_order(user_id, product["id"], quantity)
    except (ValueError, sqlite3.Error) as error:
        response = f"Order could not be saved: {error}"
        _remember(memory, "assistant", response)
        return user_id, response

    response = f"Order #{order_id} placed: {quantity} x {product['name']}."
    _remember(memory, "assistant", response)
    return user_id, response


def run_loop() -> None:
    init_db()
    memory = load_memory(MEMORY_CONTEXT_LIMIT)
    user_id = None

    print("=== AI Agentic Product Bot ===")
    print("Commands you can type:")
    print("  help               - show this prompt")
    print("  search <text>      - search the catalog")
    print("  order <request>    - prepare and confirm a catalog order")
    print("  forget             - clear saved conversation memory")
    print("  quit               - exit")

    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not line:
            continue
        if line.casefold() in {"quit", "exit"}:
            print("Goodbye!")
            break
        if line.casefold() == "help":
            print("Use 'search <text>' or 'order <product request>'.")
            continue
        if line.casefold() == "forget":
            clear_memory()
            memory.clear()
            print("Saved conversation memory cleared. Orders were not changed.")
            continue
        if line.casefold().startswith("search "):
            query = line[7:].strip()
            prior_history = list(memory[-MEMORY_CONTEXT_LIMIT:])
            _remember(memory, "user", query)
            try:
                result = search_product(query, prior_history)
            except RuntimeError as error:
                result = f"Search failed: {error}"
            print(f"Search result:\n{result}")
            _remember(memory, "assistant", result)
            continue
        if (
            line.casefold() == "order"
            or line.casefold().startswith("order ")
            or line.casefold().startswith("order:")
        ):
            request = line[5:].strip()
            if request.startswith(":"):
                request = request[1:].strip()
            if not request:
                print("Please include a product request, for example: order iPhone 14 Pro")
                continue
            try:
                user_id, response = _handle_order(request, memory, user_id)
            except (EOFError, KeyboardInterrupt):
                print("\nOrder flow interrupted; no order was placed.")
                break
            print(response)
            continue

        print("I don't understand. Type 'help' or try a search/order command.")


if __name__ == "__main__":
    run_loop()
