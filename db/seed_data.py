import os
import random
from pathlib import Path
from datetime import datetime, timedelta
import mysql.connector
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

FIRST_NAMES = [
    "Ayesha", "Bilal", "Zainab", "Hamza", "Fatima", "Usman", "Sara", "Ali",
    "Hira", "Omar", "Mariam", "Zeeshan", "Noor", "Tariq", "Mahnoor", "Salman",
    "Amina", "Hassan", "Khadija", "Faisal", "Iqra", "Kamran", "Sana", "Daniyal",
    "Rabia", "Saad", "Laiba", "Farhan", "Zoya", "Adnan", "Mehwish", "Haris",
    "Sadia", "Junaid", "Rimsha", "Waqas", "Nimra", "Asad", "Alina", "Talha"
]

LAST_NAMES = [
    "Tariq", "Ahmed", "Raza", "Khan", "Malik", "Sheikh", "Siddiqui", "Chaudhry",
    "Qureshi", "Mirza", "Butt", "Javed", "Nawaz", "Baig", "Ansari", "Farooq",
    "Hussain", "Gillani", "Hashmi", "Abbasi"
]

CITIES = [
    "Lahore", "Karachi", "Islamabad", "Rawalpindi",
    "Faisalabad", "Multan", "Bahawalpur", "Peshawar",
    "Sialkot", "Gujranwala", "Quetta", "Hyderabad"
]

ORDER_STATUSES = ["completed", "completed", "completed", "completed", "pending", "cancelled"]
PAYMENT_METHODS = ["card", "bank_transfer", "cash", "wallet"]

NUM_CUSTOMERS = 250
NUM_ORDERS = 1500


def seed_database():
    random.seed(42)

    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST") or os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT") or os.getenv("DB_PORT", 3306)),
        user=os.getenv("MYSQL_USER") or os.getenv("DB_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD") or os.getenv("DB_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE") or os.getenv("DB_NAME", "store_db"),
    )
    cursor = conn.cursor()

    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    cursor.execute("TRUNCATE TABLE payments;")
    cursor.execute("TRUNCATE TABLE orders;")
    cursor.execute("TRUNCATE TABLE customers;")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    now = datetime.now()

    customers_data = []
    for i in range(NUM_CUSTOMERS):
        fname = random.choice(FIRST_NAMES)
        lname = random.choice(LAST_NAMES)
        full_name = f"{fname} {lname}"
        email = f"{fname.lower()}.{lname.lower()}.{i+1}@example.com"
        city = random.choice(CITIES)
        created_at = now - timedelta(days=random.randint(30, 730))
        customers_data.append((full_name, email, city, created_at.strftime("%Y-%m-%d %H:%M:%S")))

    cursor.executemany(
        "INSERT INTO customers (full_name, email, city, created_at) VALUES (%s, %s, %s, %s);",
        customers_data
    )

    orders_data = []
    for _ in range(NUM_ORDERS):
        customer_id = random.randint(1, NUM_CUSTOMERS)
        order_status = random.choice(ORDER_STATUSES)
        total_amount = round(random.uniform(1200, 125000), 2)
        ordered_at = now - timedelta(days=random.randint(1, 365), hours=random.randint(0, 23), minutes=random.randint(0, 59))
        orders_data.append((customer_id, order_status, total_amount, ordered_at.strftime("%Y-%m-%d %H:%M:%S")))

    cursor.executemany(
        "INSERT INTO orders (customer_id, order_status, total_amount, ordered_at) VALUES (%s, %s, %s, %s);",
        orders_data
    )

    cursor.execute("SELECT order_id, order_status, total_amount, ordered_at FROM orders;")
    all_orders = cursor.fetchall()

    payments_data = []
    for order_id, order_status, amount, ordered_at in all_orders:
        if order_status == "cancelled":
            continue
        method = random.choice(PAYMENT_METHODS)
        if order_status == "completed":
            pay_status = "paid"
        else:
            pay_status = random.choice(["paid", "failed", "refunded"])

        paid_at = ordered_at + timedelta(minutes=random.randint(2, 180))
        payments_data.append((order_id, amount, method, pay_status, paid_at.strftime("%Y-%m-%d %H:%M:%S")))

    cursor.executemany(
        "INSERT INTO payments (order_id, amount_paid, payment_method, payment_status, paid_at) VALUES (%s, %s, %s, %s, %s);",
        payments_data
    )

    conn.commit()
    print(f"Seeded successfully: {len(customers_data)} customers, {len(orders_data)} orders, {len(payments_data)} payments.")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    seed_database()