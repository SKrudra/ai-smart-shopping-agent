from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import chatbot
import db
import order_agent
import search_agent


class OrderFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            db,
            "DB_PATH",
            str(Path(self.temp_dir.name) / "orders.db"),
        )
        self.db_path_patch.start()
        db.init_db()

        self.product = {
            "id": 1,
            "name": "Demo Product",
            "description": "A test product",
            "price": 12.5,
        }
        with closing(sqlite3.connect(db.DB_PATH)) as connection:
            connection.execute(
                """
                INSERT INTO products (id, name, description, price)
                VALUES (?, ?, ?, ?)
                """,
                (
                    self.product["id"],
                    self.product["name"],
                    self.product["description"],
                    self.product["price"],
                ),
            )
            connection.commit()

    def tearDown(self):
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def test_confirmed_order_is_saved_without_storing_email_in_memory(self):
        answers = iter(["Demo Shopper", "demo@example.com", "yes"])
        with (
            patch.object(
                chatbot,
                "find_product_matches",
                return_value=[self.product],
            ),
            patch.object(
                chatbot,
                "resolve_order_intent",
                return_value=(1, 2),
            ),
        ):
            user_id, response = chatbot._handle_order(
                "two Demo Product",
                [],
                None,
                lambda _: next(answers),
            )

        self.assertIn("placed", response.lower())
        with closing(sqlite3.connect(db.DB_PATH)) as connection:
            order = connection.execute(
                "SELECT user_id, product_id, quantity, status FROM orders"
            ).fetchone()
            user = connection.execute(
                "SELECT name, email FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        self.assertEqual(order, (user_id, 1, 2, "Placed"))
        self.assertEqual(user, ("Demo Shopper", "demo@example.com"))
        self.assertTrue(db.load_memory())
        self.assertFalse(
            any(
                "demo@example.com" in message["content"]
                for message in db.load_memory()
            )
        )

    def test_declined_confirmation_does_not_save_order(self):
        user_id = order_agent.get_or_create_user(
            "Demo Shopper",
            "demo@example.com",
        )
        with (
            patch.object(
                chatbot,
                "find_product_matches",
                return_value=[self.product],
            ),
            patch.object(
                chatbot,
                "resolve_order_intent",
                return_value=(1, 1),
            ),
        ):
            _, response = chatbot._handle_order(
                "Demo Product",
                [],
                user_id,
                lambda _: "no",
            )

        self.assertEqual(response, "Order cancelled; nothing was saved.")
        with closing(sqlite3.connect(db.DB_PATH)) as connection:
            order_count = connection.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0]
        self.assertEqual(order_count, 0)

    def test_model_cannot_select_product_outside_candidates(self):
        with patch.object(
            order_agent,
            "generate_text",
            return_value='{"product_id": 999, "quantity": 1}',
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "outside the catalog",
            ):
                order_agent.resolve_order_intent(
                    "order the test product",
                    [self.product],
                    [],
                )

    def test_search_displays_only_database_product_fields(self):
        with patch.object(
            search_agent,
            "find_product_matches",
            return_value=[self.product],
        ):
            result = search_agent.search_product("test product")

        self.assertIn("Demo Product", result)
        self.assertIn("$12.50 USD", result)
        self.assertNotIn("RTX 4090", result)

    def test_assistant_history_is_not_used_to_retrieve_products(self):
        captured_inputs = []

        def fake_embed_texts(texts):
            captured_inputs.extend(texts)
            return [[1.0] for _ in texts]

        with (
            patch.object(search_agent, "get_products", return_value=[self.product]),
            patch.object(search_agent, "embed_texts", side_effect=fake_embed_texts),
        ):
            matches = search_agent.find_product_matches(
                "that one",
                [
                    {"role": "assistant", "content": "NVIDIA RTX 4090"},
                    {"role": "user", "content": "show graphic cards"},
                ],
            )

        self.assertEqual(matches, [self.product])
        self.assertNotIn("NVIDIA RTX 4090", captured_inputs[0])
        self.assertIn("show graphic cards", captured_inputs[0])

    def test_assistant_history_is_not_sent_to_order_intent_model(self):
        captured_prompt = []

        def fake_generate_text(prompt):
            captured_prompt.append(prompt)
            return '{"product_id": 1, "quantity": 1}'

        with patch.object(
            order_agent,
            "generate_text",
            side_effect=fake_generate_text,
        ):
            order_agent.resolve_order_intent(
                "order that one",
                [self.product],
                [
                    {"role": "assistant", "content": "NVIDIA RTX 4090"},
                    {"role": "user", "content": "show graphic cards"},
                ],
            )

        self.assertNotIn("NVIDIA RTX 4090", captured_prompt[0])
        self.assertIn("show graphic cards", captured_prompt[0])


if __name__ == "__main__":
    unittest.main()
