# QueryBuilder 🛠️

> Constructeur de requêtes SQL fluide en Python  
> **Évaluation de rattrapage — Programmation Orientée Objet**

---

| | |
|---|---|
| **Étudiant** | Embong Kayo Gaetan Corneille |
| **Filière** | Génie Informatique & Télécommunications |
| **Option** | Analyste Programmeur |
| **Niveau** | Licence 3 |
| **Examinateur** | M. NCHINE Samy |

---

## Présentation

Le **QueryBuilder** est une bibliothèque Python permettant de construire des requêtes SQL de manière programmatique, grâce à une API en **chaînage de méthodes** (Fluent Interface). Il remplace la concaténation manuelle de chaînes — source d'erreurs et d'injections SQL — par une interface claire, sécurisée et testable.

```python
from query_builder import QueryBuilder

sql = (
    QueryBuilder()
    .from_table("users")
    .select("id", "name", "email")
    .where("active", 1)
    .where("age", ">", 18)
    .order_by("name")
    .limit(10)
    .toSql()
)
# SELECT id, name, email
# FROM users
# WHERE active = ? AND age > ?
# ORDER BY name ASC
# LIMIT 10
```

---

## Concepts POO illustrés

| Concept | Application dans le projet |
|---|---|
| **Encapsulation** | L'état interne (`_wheres`, `_joins`…) est privé, modifiable uniquement via l'API publique |
| **SRP** | `QueryBuilder` accumule l'état · `Grammar` gère le rendu SQL · `clauses.py` stocke les données |
| **DRY** | Toute logique partagée est extraite dans des helpers privés — aucun code n'est dupliqué |
| **OCP** | On peut ajouter une `MySQLGrammar` ou `PostgresGrammar` sans modifier le `QueryBuilder` |
| **Fluent Interface** | Chaque méthode retourne `self` pour permettre le chaînage d'appels |

---

## Structure du projet

```
query_builder/
│
├── query_builder.py   # Classe principale — API publique, chaînage des méthodes
├── grammar.py         # Traducteur : état interne → SQL + bindings paramétrés
├── clauses.py         # Dataclasses immuables (WhereClause, JoinClause, OrderClause…)
├── enums.py           # Constantes typées (QueryType, JoinType, OrderDirection…)
│
├── tests.py           # 31 tests unitaires (sans base de données)
├── seed.py            # Peuplement SQLite + 22 tests d'intégration réels
└── test.db            # Base SQLite générée automatiquement par seed.py
```

---

## Installation

Aucune dépendance externe. Python 3.10+ suffit.

```bash
git clone https://github.com/<votre-pseudo>/query_builder.git
cd query_builder
```

---

## Utilisation

### SELECT

```python
# SELECT *
QueryBuilder().from_table("users").select().toSql()

# Colonnes spécifiques
QueryBuilder().from_table("users").select("id", "name", "email").toSql()

# DISTINCT
QueryBuilder().from_table("users").select("country").distinct().toSql()

# Ajouter des colonnes après coup
QueryBuilder().from_table("users").select("id").add_select("name", "email").toSql()
```

### WHERE

```python
qb = QueryBuilder().from_table("users").select()

qb.where("age", ">", 18)              # opérateur explicite
qb.where("id", 5)                     # opérateur "=" implicite
qb.where("active", 1).or_where("vip", 1)

qb.where_in("country", ["FR", "CM", "DE"])
qb.where_not_in("status", [0, -1])
qb.where_between("age", 18, 30)

qb.where_null("deleted_at")
qb.where_not_null("email")

qb.where_raw("YEAR(created_at) = 2024")   # expression brute
```

### JOIN

```python
QueryBuilder()
    .from_table("orders AS o")
    .select("o.id", "u.name", "o.total")
    .join("users AS u", "o.user_id = u.id")          # INNER JOIN
    .left_join("profiles AS p", "u.id = p.user_id")  # LEFT JOIN
    .toSql()
```

### GROUP BY / HAVING

```python
QueryBuilder()
    .from_table("orders")
    .select("user_id", "SUM(total) AS revenue")
    .where("status", "completed")
    .group_by("user_id")
    .having("revenue", ">", 500)
    .order_by("revenue", "DESC")
    .toSql()
```

### ORDER BY / Pagination

```python
qb.order_by("created_at", "DESC")
qb.latest()               # ORDER BY created_at DESC
qb.oldest()               # ORDER BY created_at ASC
qb.limit(10).offset(20)
qb.take(10).skip(20)      # alias
```

### CRUD

```python
# INSERT
QueryBuilder().from_table("users").create({"name": "Alice", "email": "alice@mail.com"})

# UPDATE
QueryBuilder().from_table("users").where("id", 1).update({"name": "Alice B."})

# DELETE
QueryBuilder().from_table("users").where("id", 1).delete()
```

### Méthodes composites

```python
# UPSERT — INSERT, ou UPDATE si la clé existe déjà
QueryBuilder()
    .from_table("users")
    .create_or_update(
        {"email": "alice@mail.com"},    # clé de conflit
        {"name": "Alice", "active": 1}  # données à insérer/mettre à jour
    )
# → INSERT INTO users (email, name, active) VALUES (?, ?, ?)
#   ON CONFLICT (email) DO UPDATE SET name = excluded.name, active = excluded.active

# create_or_first — cherche d'abord, insère si absent
QueryBuilder()
    .from_table("users")
    .create_or_first(
        {"email": "alice@mail.com"},
        {"name": "Alice", "active": 1}
    )
```

### Compilation et exécution

```python
# SQL uniquement (débogage / tests)
qb.toSql()

# SQL + bindings
sql, bindings = qb.build()

# Exécution réelle — tout pilote DB-API 2.0 (sqlite3, psycopg2, mysql-connector…)
import sqlite3
conn = sqlite3.connect("test.db")
rows = qb.execute(conn)

# Cloner un builder pour en dériver plusieurs variantes
base     = QueryBuilder().from_table("users").select().where("active", 1)
fr_users = base.clone().where("country", "FR")
cm_users = base.clone().where("country", "CM")
```

---

## Tests

### Tests unitaires

```bash
python3 tests.py
```

31 cas couvrant tous les types de SELECT, WHERE, JOIN, GROUP BY, HAVING, ORDER BY, LIMIT, INSERT, UPDATE, DELETE, UPSERT, bindings paramétrés et `clone()`.

### Tests d'intégration

```bash
python3 seed.py
```

Crée `test.db` (4 tables liées, 7 utilisateurs, 7 produits, 7 commandes, 11 lignes de commande) puis exécute 22 requêtes réelles via le QueryBuilder en vérifiant chaque résultat en base.

---

## Sécurité SQL

Le QueryBuilder ne concatène **jamais** de valeurs dans la chaîne SQL. Toutes les valeurs utilisateur transitent par des **bindings paramétrés** (`?`) gérés par le pilote de base de données, ce qui protège contre les injections SQL :

```python
sql, bindings = QueryBuilder().from_table("users").select().where("name", "Alice").build()
# sql      → "SELECT * FROM users WHERE name = ?"
# bindings → ["Alice"]
```

---

## Limitations connues

- Pas de support natif des sous-requêtes — utiliser `where_raw()` pour les cas simples
- Syntaxe `ON CONFLICT` compatible SQLite / PostgreSQL uniquement (pas MySQL)
- Les transactions sont à gérer dans le code appelant
- Les bindings nommés (`:name`) ne sont pas supportés — adaptable dans `grammar.py`

---

## Licence

Projet académique — Évaluation de rattrapage POO, 2025.
