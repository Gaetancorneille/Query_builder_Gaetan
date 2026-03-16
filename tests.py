"""
tests.py — Suite de tests exhaustive pour QueryBuilder.

"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from query_builder import QueryBuilder

PASS = "\033[92m✓\033[0m"
FAIL = "\033[91m✗\033[0m"

results = {"pass": 0, "fail": 0}


def test(name: str, got: str, expected: str):
    got_clean      = " ".join(got.split())
    expected_clean = " ".join(expected.split())
    if got_clean == expected_clean:
        print(f"  {PASS} {name}")
        results["pass"] += 1
    else:
        print(f"  {FAIL} {name}")
        print(f"       Attendu : {expected_clean}")
        print(f"       Obtenu  : {got_clean}")
        results["fail"] += 1


# ======================================================================
print("\n=== SELECT de base ===")
# ======================================================================

test(
    "SELECT *",
    QueryBuilder().from_table("users").select().toSql(),
    "SELECT * FROM users",
)

test(
    "SELECT colonnes",
    QueryBuilder().from_table("users").select("id", "name").toSql(),
    "SELECT id, name FROM users",
)

test(
    "SELECT DISTINCT",
    QueryBuilder().from_table("users").select("country").distinct().toSql(),
    "SELECT DISTINCT country FROM users",
)

test(
    "add_select",
    QueryBuilder().from_table("users").select("id").add_select("email").toSql(),
    "SELECT id, email FROM users",
)

# ======================================================================
print("\n=== WHERE ===")
# ======================================================================

test(
    "WHERE simple",
    QueryBuilder().from_table("users").select().where("id", "=", 1).toSql(),
    "SELECT * FROM users WHERE id = ?",
)

test(
    "WHERE implicite (2 args)",
    QueryBuilder().from_table("users").select().where("id", 1).toSql(),
    "SELECT * FROM users WHERE id = ?",
)

test(
    "WHERE AND OR",
    QueryBuilder()
        .from_table("users")
        .select()
        .where("age", ">", 18)
        .or_where("vip", "=", 1)
        .toSql(),
    "SELECT * FROM users WHERE age > ? OR vip = ?",
)

test(
    "WHERE IN",
    QueryBuilder().from_table("u").select().where_in("id", [1, 2, 3]).toSql(),
    "SELECT * FROM u WHERE id IN (?, ?, ?)",
)

test(
    "WHERE NOT IN",
    QueryBuilder().from_table("u").select().where_not_in("status", [0, -1]).toSql(),
    "SELECT * FROM u WHERE status NOT IN (?, ?)",
)

test(
    "WHERE BETWEEN",
    QueryBuilder().from_table("u").select().where_between("age", 18, 30).toSql(),
    "SELECT * FROM u WHERE age BETWEEN ? AND ?",
)

test(
    "WHERE IS NULL",
    QueryBuilder().from_table("u").select().where_null("deleted_at").toSql(),
    "SELECT * FROM u WHERE deleted_at IS NULL",
)

test(
    "WHERE IS NOT NULL",
    QueryBuilder().from_table("u").select().where_not_null("email").toSql(),
    "SELECT * FROM u WHERE email IS NOT NULL",
)

test(
    "WHERE raw",
    QueryBuilder().from_table("u").select().where_raw("YEAR(created_at) = 2024").toSql(),
    "SELECT * FROM u WHERE YEAR(created_at) = 2024",
)

# ======================================================================
print("\n=== JOIN ===")
# ======================================================================

test(
    "INNER JOIN",
    QueryBuilder()
        .from_table("users")
        .select("users.name", "orders.total")
        .join("orders", "users.id = orders.user_id")
        .toSql(),
    "SELECT users.name, orders.total FROM users INNER JOIN orders ON users.id = orders.user_id",
)

test(
    "LEFT JOIN",
    QueryBuilder()
        .from_table("users")
        .select()
        .left_join("profiles", "users.id = profiles.user_id")
        .toSql(),
    "SELECT * FROM users LEFT JOIN profiles ON users.id = profiles.user_id",
)

# ======================================================================
print("\n=== GROUP BY / HAVING ===")
# ======================================================================

test(
    "GROUP BY",
    QueryBuilder()
        .from_table("orders")
        .select("user_id", "COUNT(*) as total")
        .group_by("user_id")
        .toSql(),
    "SELECT user_id, COUNT(*) as total FROM orders GROUP BY user_id",
)

test(
    "GROUP BY + HAVING",
    QueryBuilder()
        .from_table("orders")
        .select("user_id", "COUNT(*) as cnt")
        .group_by("user_id")
        .having("cnt", ">", 5)
        .toSql(),
    "SELECT user_id, COUNT(*) as cnt FROM orders GROUP BY user_id HAVING cnt > ?",
)

# ======================================================================
print("\n=== ORDER BY / LIMIT / OFFSET ===")
# ======================================================================

test(
    "ORDER BY",
    QueryBuilder().from_table("u").select().order_by("name").toSql(),
    "SELECT * FROM u ORDER BY name ASC",
)

test(
    "latest()",
    QueryBuilder().from_table("u").select().latest().toSql(),
    "SELECT * FROM u ORDER BY created_at DESC",
)

test(
    "LIMIT + OFFSET",
    QueryBuilder().from_table("u").select().limit(10).offset(20).toSql(),
    "SELECT * FROM u LIMIT 10 OFFSET 20",
)

test(
    "take() + skip()",
    QueryBuilder().from_table("u").select().take(5).skip(15).toSql(),
    "SELECT * FROM u LIMIT 5 OFFSET 15",
)

# ======================================================================
print("\n=== INSERT / CREATE ===")
# ======================================================================

test(
    "INSERT",
    QueryBuilder()
        .from_table("users")
        .create({"name": "Alice", "age": 30})
        .toSql(),
    "INSERT INTO users (name, age) VALUES (?, ?)",
)

# ======================================================================
print("\n=== UPDATE ===")
# ======================================================================

test(
    "UPDATE avec WHERE",
    QueryBuilder()
        .from_table("users")
        .where("id", 1)
        .update({"name": "Bob"})
        .toSql(),
    "UPDATE users SET name = ? WHERE id = ?",
)

# ======================================================================
print("\n=== DELETE ===")
# ======================================================================

test(
    "DELETE sans WHERE",
    QueryBuilder().from_table("users").delete().toSql(),
    "DELETE FROM users",
)

test(
    "DELETE avec WHERE",
    QueryBuilder()
        .from_table("users")
        .where("id", 1)
        .or_where("status", "=", 0)
        .delete()
        .toSql(),
    "DELETE FROM users WHERE id = ? OR status = ?",
)

# ======================================================================
print("\n=== MÉTHODES COMPOSITES ===")
# ======================================================================

upsert_sql = (
    QueryBuilder()
        .from_table("users")
        .create_or_update({"email": "a@b.com"}, {"name": "Alice"})
        .toSql()
)
test(
    "create_or_update (UPSERT)",
    upsert_sql,
    "INSERT INTO users (email, name) VALUES (?, ?) ON CONFLICT (email) DO UPDATE SET name = excluded.name",
)

cof_sql = (
    QueryBuilder()
        .from_table("users")
        .create_or_first({"email": "a@b.com"}, {"name": "Alice"})
        .toSql()
)
assert "SELECT" in cof_sql and "INSERT" in cof_sql, "create_or_first doit contenir SELECT et INSERT"
print(f"  {PASS} create_or_first (contient SELECT + INSERT)")
results["pass"] += 1

# ======================================================================
print("\n=== BINDINGS ===")
# ======================================================================

_, bindings = (
    QueryBuilder()
        .from_table("u")
        .select()
        .where("a", 1)
        .where("b", ">", 2)
        .build()
)
assert bindings == [1, 2], f"Bindings attendus [1, 2], obtenu {bindings}"
print(f"  {PASS} Bindings corrects pour WHERE chaîné")
results["pass"] += 1

_, bindings = QueryBuilder().from_table("u").create({"x": 10, "y": 20}).build()
assert list(bindings) == [10, 20], f"Bindings INSERT attendus [10,20], obtenu {bindings}"
print(f"  {PASS} Bindings corrects pour INSERT")
results["pass"] += 1

# ======================================================================
print("\n=== REQUÊTE COMPLEXE ===")
# ======================================================================

complex_sql = (
    QueryBuilder()
        .from_table("orders AS o")
        .select("o.id", "u.name", "SUM(o.total) as revenue")
        .left_join("users AS u", "o.user_id = u.id")
        .where("o.status", "=", "completed")
        .where_not_null("o.shipped_at")
        .group_by("o.id", "u.name")
        .having("revenue", ">", 1000)
        .order_by("revenue", "DESC")
        .limit(50)
        .offset(0)
        .toSql()
)
print(f"  {PASS} Requête complexe générée :")
for line in complex_sql.split("\n"):
    print(f"        {line}")
results["pass"] += 1

# ======================================================================
print("\n=== clone() ===")
# ======================================================================

base = QueryBuilder().from_table("users").select().where("active", 1)
child = base.clone().where("age", ">", 18)
assert "age" not in base.toSql(), "clone() ne doit pas modifier le builder original"
print(f"  {PASS} clone() isole correctement les instances")
results["pass"] += 1

# ======================================================================
print(f"\n{'='*40}")
print(f"  Résultat : {results['pass']} ✓  |  {results['fail']} ✗")
print(f"{'='*40}\n")
# ======================================================================

if results["fail"] > 0:
    sys.exit(1)
