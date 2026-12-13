# run.py
from chatbot import run_loop   # just a thin wrapper

if __name__ == "__main__":
    # initialise the local DB once
    from db import init_db
    init_db()
    print("Database initialised, starting chatbot loop.")
    run_loop()