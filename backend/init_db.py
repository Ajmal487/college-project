from flask import session

from backend.app import now
from db import get_conn

def main():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        sname TEXT NOT NULL,
        education TEXT NOT NULL,
        community TEXT NOT NULL,
        gender TEXT NOT NULL,
        income INTEGER NOT NULL,
        first_grad TEXT NOT NULL,
        disability TEXT NOT NULL,
        govt_school TEXT NOT NULL,
        district TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL,
        payload TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)
    

    conn.commit()
    conn.close()
    print("Database created successfully ✅")

if __name__ == "__main__":
    main()