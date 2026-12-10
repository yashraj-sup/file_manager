import os

import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

DB = dict(
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME"),
    cursorclass=pymysql.cursors.DictCursor,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(BASE_DIR, "storage")

DEMO_USER = "demo"
DEMO_PASS = "demo123"

SAMPLES = {
    "welcome.txt": b"Welcome to your file manager!\nUpload, download, and delete your own files.\n",
    "todo.txt": b"- finish the mini project\n- rehearse the live demo\n- sleep\n",
}


def main():
    conn = pymysql.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE username = %s", (DEMO_USER,))
            row = cur.fetchone()
            if row:
                user_id = row["id"]
            else:
                cur.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (DEMO_USER, generate_password_hash(DEMO_PASS)),
                )
                user_id = cur.lastrowid
        conn.commit()

        user_dir = os.path.join(STORAGE_DIR, f"user_{user_id}")
        os.makedirs(user_dir, exist_ok=True)

        added = 0
        for name, data in SAMPLES.items():
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id FROM files WHERE user_id = %s AND original_name = %s",
                    (user_id, name),
                )
                if cur.fetchone():
                    continue
                stored = f"seed_{name}"
                with open(os.path.join(user_dir, stored), "wb") as fh:
                    fh.write(data)
                cur.execute(
                    "INSERT INTO files (user_id, original_name, stored_name, size_bytes) "
                    "VALUES (%s, %s, %s, %s)",
                    (user_id, name, stored, len(data)),
                )
            conn.commit()
            added += 1

        print(
            f"Demo user ready: '{DEMO_USER}' / '{DEMO_PASS}' "
            f"(added {added} new sample file(s) for user_id={user_id})."
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
