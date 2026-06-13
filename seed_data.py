#!/usr/bin/env python3
"""Seed a SQLite database with sample data for demonstration."""

import sqlite3
import argparse
import random
from datetime import datetime, timedelta


def create_sample_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create tables
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        );
        
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            city TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            order_date TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    """)
    
    # Sample products
    products = [
        ("Wireless Mouse", 29.99, "Electronics", 150),
        ("Mechanical Keyboard", 89.99, "Electronics", 75),
        ("USB-C Hub", 45.00, "Accessories", 200),
        ("27\" Monitor", 349.99, "Electronics", 30),
        ("Webcam HD", 79.99, "Electronics", 60),
        ("Desk Lamp", 34.99, "Furniture", 120),
        ("Noise Cancelling Headphones", 299.99, "Audio", 40),
        ("Portable SSD 1TB", 129.99, "Storage", 85),
        ("Smartphone Stand", 19.99, "Accessories", 300),
        ("Laptop Sleeve", 24.99, "Accessories", 180),
        ("Bluetooth Speaker", 59.99, "Audio", 95),
        ("Ergonomic Chair", 499.99, "Furniture", 15),
        ("LED Strip Lights", 39.99, "Accessories", 110),
        ("Graphics Tablet", 199.99, "Electronics", 25),
        ("Microphone USB", 89.99, "Audio", 55),
    ]
    
    cursor.executemany(
        "INSERT INTO products (name, price, category, stock) VALUES (?, ?, ?, ?)",
        products
    )
    
    # Sample customers
    customers = [
        ("Alice Johnson", "alice@example.com", "San Francisco"),
        ("Bob Smith", "bob@example.com", "New York"),
        ("Charlie Brown", "charlie@example.com", "Austin"),
        ("Diana Prince", "diana@example.com", "Chicago"),
        ("Eve Wilson", "eve@example.com", "Seattle"),
        ("Frank Miller", "frank@example.com", "Boston"),
        ("Grace Lee", "grace@example.com", "Portland"),
        ("Henry Davis", "henry@example.com", "Denver"),
        ("Ivy Chen", "ivy@example.com", "Miami"),
        ("Jack White", "jack@example.com", "Los Angeles"),
    ]
    
    cursor.executemany(
        "INSERT INTO customers (name, email, city) VALUES (?, ?, ?)",
        customers
    )
    
    # Generate sample orders (last 30 days)
    statuses = ["pending", "shipped", "delivered", "cancelled"]
    orders = []
    for _ in range(25):
        customer_id = random.randint(1, len(customers))
        product_id = random.randint(1, len(products))
        quantity = random.randint(1, 5)
        price = products[product_id - 1][1] * quantity
        days_ago = random.randint(0, 30)
        order_date = (datetime.now() - timedelta(days=days_ago)).isoformat()
        status = random.choices(statuses, weights=[2, 3, 4, 1])[0]
        orders.append((customer_id, product_id, quantity, round(price, 2), status, order_date))
    
    cursor.executemany(
        "INSERT INTO orders (customer_id, product_id, quantity, total_price, status, order_date) VALUES (?, ?, ?, ?, ?, ?)",
        orders
    )
    
    conn.commit()
    
    # Summary
    print(f"✅ Database created: {db_path}")
    print(f"   • {len(products)} products")
    print(f"   • {len(customers)} customers")
    print(f"   • {len(orders)} orders")
    
    cursor.execute("SELECT COUNT(*) FROM products")
    print(f"   Verified: {cursor.fetchone()[0]} products in DB")
    
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed sample SQLite database")
    parser.add_argument("--db-path", default="/tmp/sample.db", help="Output database path")
    args = parser.parse_args()
    create_sample_db(args.db_path)
