#!/usr/bin/env python3
import argparse
import random
import sqlite3
from datetime import date, timedelta

FIRST_NAMES = [
    "Alex", "Sam", "Jordan", "Taylor", "Casey", "Riley", "Jamie", "Morgan",
    "Avery", "Quinn", "Drew", "Parker", "Cameron", "Reese", "Rowan"
]
LAST_NAMES = [
    "Smith", "Johnson", "Brown", "Davis", "Wilson", "Moore", "Clark", "Lewis",
    "Young", "Allen", "King", "Wright", "Scott", "Green", "Baker"
]

def random_name() -> str:
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def random_email(name: str, used: set[str]) -> str:
    base = name.lower().replace(" ", ".")
    while True:
        n = random.randint(1, 9999)
        email = f"{base}{n}@example.com"
        if email not in used:
            used.add(email)
            return email

def random_issue_due_dates():
    # issue date in last 180 days
    issue = date.today() - timedelta(days=random.randint(0, 180))
    # due date 15-45 days after issue
    due = issue + timedelta(days=random.randint(15, 45))
    return issue.isoformat(), due.isoformat()

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS bills;
    DROP TABLE IF EXISTS customers;

    CREATE TABLE customers (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        email       TEXT NOT NULL UNIQUE,
        created_at  TEXT NOT NULL
    );

    CREATE TABLE bills (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id  INTEGER NOT NULL,
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        status       TEXT NOT NULL CHECK (status IN ('paid', 'unpaid', 'overdue')),
        issued_at    TEXT NOT NULL,
        due_at       TEXT NOT NULL,
        paid_at      TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );

    CREATE INDEX idx_bills_customer_id ON bills(customer_id);
    CREATE INDEX idx_bills_status ON bills(status);
    """)
    conn.commit()

def seed_data(conn: sqlite3.Connection, n_customers: int, min_bills: int, max_bills: int, seed: int):
    random.seed(seed)
    cur = conn.cursor()

    used_emails = set()
    customer_ids = []

    # Insert customers
    for _ in range(n_customers):
        name = random_name()
        email = random_email(name, used_emails)
        created_at = (date.today() - timedelta(days=random.randint(30, 730))).isoformat()
        cur.execute(
            "INSERT INTO customers (name, email, created_at) VALUES (?, ?, ?)",
            (name, email, created_at),
        )
        customer_ids.append(cur.lastrowid)

    # Insert bills
    all_bill_ids = []
    for cid in customer_ids:
        count = random.randint(min_bills, max_bills)
        for _ in range(count):
            issued_at, due_at = random_issue_due_dates()
            amount_cents = random.randint(1500, 250000)  # $15.00 - $2500.00

            # Weighted statuses
            status = random.choices(
                population=["paid", "unpaid", "overdue"],
                weights=[0.60, 0.25, 0.15],
                k=1
            )[0]

            paid_at = None
            if status == "paid":
                # paid between issue and due+20 days
                issue_d = date.fromisoformat(issued_at)
                due_d = date.fromisoformat(due_at)
                pay_day = issue_d + timedelta(days=random.randint(0, (due_d - issue_d).days + 20))
                paid_at = pay_day.isoformat()

            cur.execute(
                """
                INSERT INTO bills (customer_id, amount_cents, status, issued_at, due_at, paid_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cid, amount_cents, status, issued_at, due_at, paid_at),
            )
            all_bill_ids.append(cur.lastrowid)

    # Guarantee at least one unpaid/overdue bill exists for demo query usefulness
    cur.execute("SELECT COUNT(*) FROM bills WHERE status IN ('unpaid', 'overdue')")
    if cur.fetchone()[0] == 0 and all_bill_ids:
        bill_id = random.choice(all_bill_ids)
        cur.execute(
            "UPDATE bills SET status = 'unpaid', paid_at = NULL WHERE id = ?",
            (bill_id,),
        )

    conn.commit()

def print_summary(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM customers")
    customers = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM bills")
    bills = cur.fetchone()[0]
    cur.execute("SELECT status, COUNT(*) FROM bills GROUP BY status ORDER BY status")
    status_counts = cur.fetchall()

    print(f"Created database with {customers} customers and {bills} bills.")
    print("Bill statuses:")
    for status, cnt in status_counts:
        print(f"  - {status}: {cnt}")

    print("\nDemo query: customer with most unpaid/overdue bills")
    cur.execute("""
        SELECT
            c.id,
            c.name,
            c.email,
            COUNT(*) AS unpaid_bill_count,
            ROUND(SUM(b.amount_cents) / 100.0, 2) AS unpaid_total_usd
        FROM customers c
        JOIN bills b ON b.customer_id = c.id
        WHERE b.status IN ('unpaid', 'overdue')
        GROUP BY c.id, c.name, c.email
        ORDER BY unpaid_bill_count DESC, unpaid_total_usd DESC
        LIMIT 1
    """)
    row = cur.fetchone()
    if row:
        print(f"  -> id={row[0]}, name={row[1]}, email={row[2]}, unpaid_bills={row[3]}, unpaid_total=${row[4]}")
    else:
        print("  -> No unpaid bills found (unexpected with current generator).")

def main():
    parser = argparse.ArgumentParser(description="Generate tiny SQLite demo DB with customers and bills.")
    parser.add_argument("--db", default="demo_billing.sqlite", help="Output SQLite file path")
    parser.add_argument("--customers", type=int, default=20, help="Number of customers")
    parser.add_argument("--min-bills", type=int, default=1, help="Minimum bills per customer")
    parser.add_argument("--max-bills", type=int, default=8, help="Maximum bills per customer")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    if args.min_bills < 0 or args.max_bills < args.min_bills:
        raise ValueError("Invalid bill range: ensure 0 <= min-bills <= max-bills")

    conn = sqlite3.connect(args.db)
    try:
        create_schema(conn)
        seed_data(conn, args.customers, args.min_bills, args.max_bills, args.seed)
        print_summary(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()