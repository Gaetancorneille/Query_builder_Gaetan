"""
seed.py — Crée une base SQLite de test et exécute des requêtes réelles
          via le QueryBuilder.

Schéma :
    users       — clients
    products    — catalogue
    orders      — commandes (liées à users)
    order_items — lignes de commande (liées à orders + products)

Lance avec : python seed.py
"""

import sqlite3
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from query_builder import QueryBuilder

DB_PATH = os.path.join(os.path.dirname(__file__), "test.db")

# ======================================================================
# Couleurs terminal
# ======================================================================
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def header(title):
    print(f"\n{BOLD}{CYAN}{'='*55}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'='*55}{RESET}")

def section(title):
    print(f"\n{YELLOW}--- {title} ---{RESET}")

def ok(label, rows=None):
    print(f"  {GREEN}✓{RESET} {label}")
    if rows is not None:
        for r in rows:
            print(f"      {r}")

def sql_display(qb):
    print(f"  {CYAN}SQL :{RESET} {qb.toSql().replace(chr(10), ' ')}")

# ======================================================================
# 1. Création du schéma
# ======================================================================

def create_schema(conn):
    conn.executescript("""
    PRAGMA foreign_keys = ON;

    DROP TABLE IF EXISTS order_items;
    DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS products;
    DROP TABLE IF EXISTS users;

    CREATE TABLE users (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT    NOT NULL,
        email      TEXT    NOT NULL UNIQUE,
        age        INTEGER,
        country    TEXT    DEFAULT 'CM',
        active     INTEGER DEFAULT 1,
        created_at TEXT    DEFAULT (datetime('now'))
    );

    CREATE TABLE products (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT    NOT NULL,
        category   TEXT    NOT NULL,
        price      REAL    NOT NULL,
        stock      INTEGER DEFAULT 0
    );

    CREATE TABLE orders (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id),
        status     TEXT    DEFAULT 'pending',
        total      REAL    DEFAULT 0,
        created_at TEXT    DEFAULT (datetime('now'))
    );

    CREATE TABLE order_items (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id   INTEGER NOT NULL REFERENCES orders(id),
        product_id INTEGER NOT NULL REFERENCES products(id),
        qty        INTEGER NOT NULL DEFAULT 1,
        unit_price REAL    NOT NULL
    );
    """)

# ======================================================================
# 2. Données de test
# ======================================================================

USERS = [
    ("Alice Dupont",    "alice@mail.com",   28, "FR", 1),
    ("Bob Martin",      "bob@mail.com",     35, "CM", 1),
    ("Carla Gomez",     "carla@mail.com",   22, "ES", 1),
    ("David Nkomo",     "david@mail.com",   41, "CM", 0),
    ("Emma Weber",      "emma@mail.com",    19, "DE", 1),
    ("Frank Leroy",     "frank@mail.com",   55, "FR", 0),
    ("Grace Osei",      "grace@mail.com",   30, "GH", 1),
]

PRODUCTS = [
    ("Ordinateur portable", "Informatique", 850.00,  15),
    ("Souris sans fil",     "Informatique",  25.99,  80),
    ("Clavier mécanique",   "Informatique",  79.90,  40),
    ("Casque audio",        "Audio",        129.00,  25),
    ("Webcam HD",           "Informatique",  55.00,  30),
    ("Lampe bureau LED",    "Mobilier",      34.50,  60),
    ("Chaise ergonomique",  "Mobilier",     320.00,   8),
]

ORDERS = [
    (1, "completed", 955.99),
    (1, "completed", 129.00),
    (2, "pending",    25.99),
    (3, "completed", 429.90),
    (3, "cancelled",  34.50),
    (5, "completed", 904.00),
    (7, "pending",   159.90),
]

ORDER_ITEMS = [
    # order 1 : ordi + souris
    (1, 1, 1, 850.00),
    (1, 2, 4,  25.99),  # 4 souris → mais total simplifié dans orders
    # order 2 : casque
    (2, 4, 1, 129.00),
    # order 3 : souris
    (3, 2, 1,  25.99),
    # order 4 : clavier + casque
    (4, 3, 2,  79.90),
    (4, 4, 2, 129.00),
    # order 5 : lampe
    (5, 6, 1,  34.50),
    # order 6 : ordi + webcam
    (6, 1, 1, 850.00),
    (6, 5, 1,  55.00),  # ← webcam
    # order 7 : clavier + lampe
    (7, 3, 1,  79.90),
    (7, 6, 2,  34.50),  # 2 lampes
]

def seed(conn):
    conn.executemany(
        "INSERT INTO users (name, email, age, country, active) VALUES (?,?,?,?,?)", USERS
    )
    conn.executemany(
        "INSERT INTO products (name, category, price, stock) VALUES (?,?,?,?)", PRODUCTS
    )
    conn.executemany(
        "INSERT INTO orders (user_id, status, total) VALUES (?,?,?)", ORDERS
    )
    conn.executemany(
        "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?,?,?,?)", ORDER_ITEMS
    )
    conn.commit()

# ======================================================================
# 3. Tests réels via QueryBuilder
# ======================================================================

def run_tests(conn):
    results = {"pass": 0, "fail": 0}

    def check(label, got, expected, qb=None):
        if qb:
            sql_display(qb)
        if got == expected:
            ok(label)
            results["pass"] += 1
        else:
            print(f"  {RED}✗{RESET} {label}")
            print(f"      Attendu : {expected}")
            print(f"      Obtenu  : {got}")
            results["fail"] += 1

    # ------------------------------------------------------------------
    header("TESTS QUERYBUILDER SUR BASE RÉELLE")

    # ---- SELECT de base ----
    section("SELECT")

    qb = QueryBuilder().from_table("users").select("name", "email")
    rows = qb.execute(conn)
    sql_display(qb)
    ok("SELECT name, email — 7 lignes", rows if len(rows) == 7 else None)
    check("Nombre de lignes retournées", len(rows), 7)

    qb = QueryBuilder().from_table("users").select("country").distinct()
    rows = qb.execute(conn)
    sql_display(qb)
    check("SELECT DISTINCT country — 5 pays", len(rows), 5)

    # ---- WHERE ----
    section("WHERE")

    qb = QueryBuilder().from_table("users").select("name").where("active", 1)
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE active = 1 — 5 users actifs", len(rows), 5)

    qb = (QueryBuilder().from_table("users").select("name")
          .where("country", "CM").where("active", 1))
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE country='CM' AND active=1 — Bob", len(rows), 1)
    check("  → nom correct", rows[0][0], "Bob Martin")

    qb = (QueryBuilder().from_table("users").select("name")
          .where("age", ">", 30).or_where("country", "FR"))
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE age>30 OR country='FR' — 4 users", len(rows), 4)

    qb = QueryBuilder().from_table("users").select("name").where_between("age", 20, 30)
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE age BETWEEN 20 AND 30 — 3 users", len(rows), 3)

    qb = QueryBuilder().from_table("users").select("name").where_in("country", ["FR", "DE"])
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE country IN ('FR','DE') — 3 users", len(rows), 3)

    qb = QueryBuilder().from_table("users").select("name").where_not_in("country", ["FR", "DE", "ES"])
    rows = qb.execute(conn)
    sql_display(qb)
    check("WHERE country NOT IN ('FR','DE','ES') — 3 users", len(rows), 3)

    # ---- ORDER + LIMIT ----
    section("ORDER BY / LIMIT / OFFSET")

    qb = (QueryBuilder().from_table("users").select("name", "age")
          .order_by("age", "DESC").limit(3))
    rows = qb.execute(conn)
    sql_display(qb)
    check("ORDER BY age DESC LIMIT 3 — 1er = Frank (55)", rows[0][0], "Frank Leroy")

    qb = (QueryBuilder().from_table("products").select("name", "price")
          .order_by("price").limit(3).offset(1))
    rows = qb.execute(conn)
    sql_display(qb)
    check("LIMIT 3 OFFSET 1 — 3 lignes", len(rows), 3)

    # ---- JOIN ----
    section("JOIN")

    qb = (QueryBuilder()
          .from_table("orders AS o")
          .select("u.name", "o.status", "o.total")
          .join("users AS u", "o.user_id = u.id")
          .where("o.status", "completed"))
    rows = qb.execute(conn)
    sql_display(qb)
    check("INNER JOIN orders/users — status=completed → 4 commandes", len(rows), 4)

    qb = (QueryBuilder()
          .from_table("users AS u")
          .select("u.name", "COUNT(o.id) AS nb_orders")
          .left_join("orders AS o", "o.user_id = u.id")
          .group_by("u.id", "u.name")
          .order_by("nb_orders", "DESC"))
    rows = qb.execute(conn)
    sql_display(qb)
    check("LEFT JOIN + GROUP BY — 7 users dans résultat", len(rows), 7)
    check("  → Alice en tête (2 commandes)", rows[0][0], "Alice Dupont")

    # ---- GROUP BY / HAVING ----
    section("GROUP BY / HAVING")

    qb = (QueryBuilder()
          .from_table("orders")
          .select("user_id", "SUM(total) AS revenue")
          .where("status", "completed")
          .group_by("user_id")
          .having("revenue", ">", 200)
          .order_by("revenue", "DESC"))
    rows = qb.execute(conn)
    sql_display(qb)
    check("HAVING revenue > 200 — 3 users", len(rows), 3)

    # ---- INSERT / UPDATE / DELETE ----
    section("INSERT (create)")

    qb = (QueryBuilder()
          .from_table("users")
          .create({"name": "Henri Test", "email": "henri@test.cm", "age": 25, "country": "CM"}))
    sql_display(qb)
    rowcount = qb.execute(conn)
    check("INSERT Henri — 1 ligne insérée", rowcount, 1)

    qb = QueryBuilder().from_table("users").select("name").where("email", "henri@test.cm")
    rows = qb.execute(conn)
    check("  → Henri retrouvable par SELECT", rows[0][0], "Henri Test")

    section("UPDATE")

    qb = (QueryBuilder()
          .from_table("users")
          .where("email", "henri@test.cm")
          .update({"name": "Henri Modifié", "age": 26}))
    sql_display(qb)
    qb.execute(conn)
    qb2 = QueryBuilder().from_table("users").select("name","age").where("email","henri@test.cm")
    rows = qb2.execute(conn)
    check("UPDATE name+age — nom mis à jour", rows[0][0], "Henri Modifié")
    check("  → âge mis à jour", rows[0][1], 26)

    section("DELETE")

    qb = (QueryBuilder()
          .from_table("users")
          .where("email", "henri@test.cm")
          .delete())
    sql_display(qb)
    qb.execute(conn)
    qb2 = QueryBuilder().from_table("users").select().where("email","henri@test.cm")
    rows = qb2.execute(conn)
    check("DELETE Henri — plus présent", len(rows), 0)

    # ---- create_or_update (UPSERT) ----
    section("create_or_update (UPSERT)")

    # 1er appel : insère Grace avec nouveau pays
    qb = (QueryBuilder()
          .from_table("users")
          .create_or_update(
              {"email": "grace@mail.com"},
              {"name": "Grace Osei", "age": 31, "country": "GH", "active": 1}
          ))
    sql_display(qb)
    qb.execute(conn)
    qb2 = QueryBuilder().from_table("users").select("age").where("email","grace@mail.com")
    rows = qb2.execute(conn)
    check("UPSERT grace — âge mis à jour à 31", rows[0][0], 31)

    # ---- Requête complexe ----
    section("Requête complexe multi-jointures")

    qb = (QueryBuilder()
          .from_table("order_items AS oi")
          .select("p.category", "SUM(oi.qty * oi.unit_price) AS ca")
          .join("products AS p", "oi.product_id = p.id")
          .join("orders AS o",   "oi.order_id = o.id")
          .where("o.status", "completed")
          .group_by("p.category")
          .having("ca", ">", 100)
          .order_by("ca", "DESC"))
    rows = qb.execute(conn)
    sql_display(qb)
    ok(f"CA par catégorie (commandes complétées, CA > 100) :")
    for cat, ca in rows:
        ok(f"  {cat:<20} {ca:>10.2f} XAF")
    check("Au moins 1 catégorie dans résultat", len(rows) >= 1, True)

    # ---- Résumé ----
    header("RÉSULTATS")
    color = GREEN if results["fail"] == 0 else RED
    print(f"  {color}{results['pass']} ✓  |  {results['fail']} ✗{RESET}\n")
    return results["fail"] == 0


# ======================================================================
# Main
# ======================================================================

if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # accès par nom de colonne si besoin

    print(f"\n{BOLD}Base de données : {DB_PATH}{RESET}")
    create_schema(conn)
    seed(conn)
    print(f"  {GREEN}✓{RESET} Schéma créé et données insérées.")

    success = run_tests(conn)
    conn.close()
    sys.exit(0 if success else 1)
