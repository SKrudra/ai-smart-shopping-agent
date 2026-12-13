# ai-smart-shopping-agent
Smart Shopping Agent – End‑to‑End “Local‑First” Build Your journey from “I want an AI agent” to a fully‑local, production‑ready Agentic AI system. No OpenAI, no cloud, no paid API. Everything runs on your laptop via Docker.

## Orders and conversation memory

Run `python run.py`, then use `order <product request>`. The assistant matches a product from the local catalog, asks for any missing quantity and shopper details, and requires a final confirmation before saving the order. Before the first order in each CLI run, provide a shopper name and email; existing shoppers are reused by email. Shopper details are stored in the `users` table and are not added to chat memory.

Catalog searches use embeddings to rank products from the SQLite database and display the stored product fields directly; the text-generation model does not invent search results.

Recent user and assistant messages are stored in the local SQLite database to provide context to the LLM across turns and restarts. Use `forget` in the chatbot to clear conversation memory; saved users and orders are not deleted. Orders are recorded locally and this demo does not process payment.
