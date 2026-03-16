"""
query_builder.py — Classe principale du QueryBuilder.

Approche : Fluent Interface (méthode-chaînage).
Chaque méthode mutateur retourne `self`, ce qui permet d'écrire :

    qb.from_table("users").select("id", "name").where("age", ">", 18).limit(10)

L'état est stocké dans des attributs privés.
Le rendu SQL est délégué à Grammar.compile().
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Tuple

from enums import JoinType, OrderDirection, QueryType, WhereOperator
from clauses import HavingClause, JoinClause, OrderClause, WhereClause
from grammar import Grammar


class QueryBuilder:
    """
    Constructeur de requêtes SQL fluide.

    Usage minimal :
        qb = QueryBuilder()
        sql = qb.from_table("users").select("id", "name").toSql()
    """

    def __init__(self) -> None:
        self._grammar = Grammar()
        self._reset()

    # ================================================================== #
    #  État interne                                                        #
    # ================================================================== #

    def _reset(self) -> None:
        """Remet le builder à zéro."""
        self._table:      Optional[str]          = None
        self._query_type: QueryType              = QueryType.SELECT
        self._columns:    List[str]              = []
        self._distinct:   bool                   = False
        self._wheres:     List[WhereClause]      = []
        self._havings:    List[HavingClause]     = []
        self._joins:      List[JoinClause]       = []
        self._orders:     List[OrderClause]      = []
        self._groups:     List[str]              = []
        self._limit:      Optional[int]          = None
        self._offset:     Optional[int]          = None
        self._data:       Dict[str, Any]         = {}   # INSERT / UPDATE payload

    # ================================================================== #
    #  FROM — point de départ                                             #
    # ================================================================== #

    def from_table(self, table: str) -> "QueryBuilder":
        """Définit la table cible. Alias : .from_() pour éviter le mot-clé Python."""
        self._table = table
        return self

    # Alias car `from` est un mot-clé Python
    from_ = from_table

    # ================================================================== #
    #  SELECT                                                              #
    # ================================================================== #

    def select(self, *columns: str) -> "QueryBuilder":
        """
        Définit les colonnes à sélectionner.
        Sans argument → SELECT *
        """
        self._query_type = QueryType.SELECT
        self._columns = list(columns) if columns else []
        return self

    def add_select(self, *columns: str) -> "QueryBuilder":
        """Ajoute des colonnes à celles déjà définies."""
        self._columns.extend(columns)
        return self

    def distinct(self) -> "QueryBuilder":
        """Active le mot-clé DISTINCT."""
        self._distinct = True
        return self

    # ================================================================== #
    #  WHERE / OR WHERE                                                    #
    # ================================================================== #

    def where(
        self,
        column: str,
        operator: str = "=",
        value: Any = None,
    ) -> "QueryBuilder":
        """
        Ajoute une condition WHERE … AND …
        """
        # Sucre syntaxique : .where("col", value) → opérateur implicite "="
        if value is None and operator not in (
            "IS NULL", "IS NOT NULL", "is null", "is not null"
        ):
            value, operator = operator, "="

        self._wheres.append(
            WhereClause(column, operator, value, WhereOperator.AND)
        )
        return self

    def or_where(
        self,
        column: str,
        operator: str = "=",
        value: Any = None,
    ) -> "QueryBuilder":
        """Ajoute une condition WHERE … OR …"""
        if value is None and operator not in (
            "IS NULL", "IS NOT NULL", "is null", "is not null"
        ):
            value, operator = operator, "="

        self._wheres.append(
            WhereClause(column, operator, value, WhereOperator.OR)
        )
        return self

    def where_null(self, column: str) -> "QueryBuilder":
        """Raccourci : WHERE column IS NULL"""
        self._wheres.append(WhereClause(column, "IS NULL", None, WhereOperator.AND))
        return self

    def where_not_null(self, column: str) -> "QueryBuilder":
        """Raccourci : WHERE column IS NOT NULL"""
        self._wheres.append(WhereClause(column, "IS NOT NULL", None, WhereOperator.AND))
        return self

    def where_in(self, column: str, values: List[Any]) -> "QueryBuilder":
        """Raccourci : WHERE column IN (…)"""
        return self.where(column, "IN", values)

    def where_not_in(self, column: str, values: List[Any]) -> "QueryBuilder":
        """Raccourci : WHERE column NOT IN (…)"""
        return self.where(column, "NOT IN", values)

    def where_between(self, column: str, low: Any, high: Any) -> "QueryBuilder":
        """Raccourci : WHERE column BETWEEN low AND high"""
        return self.where(column, "BETWEEN", (low, high))

    def where_raw(self, expression: str) -> "QueryBuilder":
        """Insère une expression WHERE brute (aucun binding injecté)."""
        self._wheres.append(WhereClause(expression, "", None, WhereOperator.AND, raw=True))
        return self

    # ================================================================== #
    #  JOIN                                                                #
    # ================================================================== #

    def join(self, table: str, on: str, join_type: JoinType = JoinType.INNER) -> "QueryBuilder":
        """
        Ajoute un JOIN.

        Exemple : .join("orders", "users.id = orders.user_id")
        """
        self._joins.append(JoinClause(join_type, table, on))
        return self

    def left_join(self, table: str, on: str) -> "QueryBuilder":
        return self.join(table, on, JoinType.LEFT)

    def right_join(self, table: str, on: str) -> "QueryBuilder":
        return self.join(table, on, JoinType.RIGHT)

    # ================================================================== #
    #  GROUP BY / HAVING                                                   #
    # ================================================================== #

    def group_by(self, *columns: str) -> "QueryBuilder":
        self._groups.extend(columns)
        return self

    def having(self, column: str, operator: str = "=", value: Any = None) -> "QueryBuilder":
        if value is None:
            value, operator = operator, "="
        self._havings.append(HavingClause(column, operator, value, WhereOperator.AND))
        return self

    def or_having(self, column: str, operator: str = "=", value: Any = None) -> "QueryBuilder":
        if value is None:
            value, operator = operator, "="
        self._havings.append(HavingClause(column, operator, value, WhereOperator.OR))
        return self

    # ================================================================== #
    #  ORDER BY                                                            #
    # ================================================================== #

    def order_by(self, column: str, direction: str = "ASC") -> "QueryBuilder":
        """
        Exemple : .order_by("created_at", "DESC")
        """
        dir_enum = OrderDirection[direction.upper()]
        self._orders.append(OrderClause(column, dir_enum))
        return self

    def latest(self, column: str = "created_at") -> "QueryBuilder":
        """Raccourci : ORDER BY column DESC"""
        return self.order_by(column, "DESC")

    def oldest(self, column: str = "created_at") -> "QueryBuilder":
        """Raccourci : ORDER BY column ASC"""
        return self.order_by(column, "ASC")

    # ================================================================== #
    #  LIMIT / OFFSET                                                      #
    # ================================================================== #

    def limit(self, n: int) -> "QueryBuilder":
        self._limit = n
        return self

    def offset(self, n: int) -> "QueryBuilder":
        self._offset = n
        return self

    def take(self, n: int) -> "QueryBuilder":
        """Alias de limit()."""
        return self.limit(n)

    def skip(self, n: int) -> "QueryBuilder":
        """Alias de offset()."""
        return self.offset(n)

    # ================================================================== #
    #  INSERT / CREATE                                                     #
    # ================================================================== #

    def create(self, data: Dict[str, Any]) -> "QueryBuilder":
        """
        Prépare un INSERT.

        Exemple : .from_table("users").create({"name": "Alice", "age": 30})
        """
        self._query_type = QueryType.INSERT
        self._data = dict(data)
        return self

    # ================================================================== #
    #  UPDATE                                                              #
    # ================================================================== #

    def update(self, data: Dict[str, Any]) -> "QueryBuilder":
        """
        Prépare un UPDATE.

        Exemple : .from_table("users").where("id", 1).update({"name": "Bob"})
        """
        self._query_type = QueryType.UPDATE
        self._data = dict(data)
        return self

    # ================================================================== #
    #  DELETE                                                              #
    # ================================================================== #

    def delete(self) -> "QueryBuilder":
        """
        Prépare un DELETE.

        Exemple : .from_table("users").where("id", 1).delete()
        """
        self._query_type = QueryType.DELETE
        return self

    # ================================================================== #
    #  MÉTHODES COMPOSITES                                                 #
    # ================================================================== #

    def create_or_update(
        self,
        search: Dict[str, Any],
        data: Dict[str, Any],
    ) -> "QueryBuilder":
        """
        Equivalent d'un UPSERT :
          - Si une ligne correspondant à `search` existe → UPDATE avec `data`.
          - Sinon → INSERT avec search ∪ data.

        Génère un INSERT … ON CONFLICT (clés de search) DO UPDATE SET …
        (syntaxe SQLite / PostgreSQL).

        Paramètres :
            search : colonnes servant d'identifiant unique (ex. {"email": "a@b.com"})
            data   : colonnes à mettre à jour / insérer (ex. {"name": "Alice"})
        """
        self._query_type = QueryType.INSERT
        full_data = {**search, **data}
        self._data = full_data
        self._upsert_conflict_keys = list(search.keys())
        self._upsert_update_data   = data
        return self

    def create_or_first(
        self,
        search: Dict[str, Any],
        data: Dict[str, Any],
    ) -> "QueryBuilder":
        """
        Cherche d'abord une ligne correspondant à `search`.
        Si elle existe → retourne un SELECT sur ces critères.
        Sinon → prépare un INSERT avec search ∪ data.

        Concrètement, cette méthode génère deux requêtes :
          1. SELECT * FROM table WHERE <search conditions> LIMIT 1
          2. INSERT INTO table (…) VALUES (…)   [si la 1ère ne trouve rien]

        Ici on génère et affiche les deux, l'exécution réelle
        doit gérer la logique applicative.
        """
        self._query_type  = QueryType.INSERT
        self._data        = {**search, **data}
        self._cof_search  = search          # mémorisé pour build() / toSql()
        return self

    # ================================================================== #
    #  BUILD / toSQL / EXECUTE                                            #
    # ================================================================== #

    def build(self) -> Tuple[str, List[Any]]:
        """
        Compile la requête.
        Retourne (sql: str, bindings: list).

        Les bindings sont les valeurs à passer au pilote de base de données
        à la place des '?' pour éviter les injections SQL.
        """
        # Cas spécial : create_or_update → INSERT … ON CONFLICT …
        if hasattr(self, "_upsert_conflict_keys"):
            return self._build_upsert()

        # Cas spécial : create_or_first → affiche les deux requêtes
        if hasattr(self, "_cof_search"):
            return self._build_create_or_first()

        return self._grammar.compile(self)

    def _build_upsert(self) -> Tuple[str, List[Any]]:
        bindings: List[Any] = []
        cols = ", ".join(self._data.keys())
        placeholders = ", ".join("?" for _ in self._data)
        bindings.extend(self._data.values())

        conflict_cols = ", ".join(self._upsert_conflict_keys)
        update_parts  = [f"{k} = excluded.{k}" for k in self._upsert_update_data]
        update_str    = ", ".join(update_parts)

        sql = (
            f"INSERT INTO {self._table} ({cols})\n"
            f"VALUES ({placeholders})\n"
            f"ON CONFLICT ({conflict_cols})\n"
            f"DO UPDATE SET {update_str}"
        )
        return sql, bindings

    def _build_create_or_first(self) -> Tuple[str, List[Any]]:
        # --- Requête 1 : SELECT ---
        select_qb = QueryBuilder()
        select_qb._table = self._table
        select_qb._query_type = QueryType.SELECT
        select_qb._limit = 1
        for col, val in self._cof_search.items():
            select_qb.where(col, "=", val)
        select_sql, select_bindings = self._grammar.compile(select_qb)

        # --- Requête 2 : INSERT ---
        insert_qb = QueryBuilder()
        insert_qb._table = self._table
        insert_qb._query_type = QueryType.INSERT
        insert_qb._data = self._data
        insert_sql, insert_bindings = self._grammar.compile(insert_qb)

        combined_sql = (
            f"-- [1] Chercher d'abord :\n{select_sql}\n\n"
            f"-- [2] Si absent, insérer :\n{insert_sql}"
        )
        return combined_sql, select_bindings + insert_bindings

    def toSql(self) -> str:
        """
        Retourne uniquement la chaîne SQL (sans les bindings).
        Pratique pour le debug / logging.
        """
        sql, _ = self.build()
        return sql

    def to_sql_with_bindings(self) -> str:
        """
        Retourne une représentation lisible SQL + bindings,
        utile pour le débogage.
        """
        sql, bindings = self.build()
        return f"SQL     : {sql}\nBindings: {bindings}"

    def execute(self, connection=None):
        """
        Exécute la requête sur une connexion de base de données.

        `connection` doit être un objet compatible DB-API 2.0 (PEP 249),
        c'est-à-dire tout pilote Python standard :
            sqlite3, psycopg2, mysql-connector-python, pyodbc …

        Exemple :
            import sqlite3
            conn = sqlite3.connect("my.db")
            rows = qb.from_table("users").select("id","name").execute(conn)

        Si aucune connexion n'est fournie, lève NotImplementedError.
        """
        if connection is None:
            raise NotImplementedError(
                "execute() requiert une connexion DB-API 2.0.\n"
                "Exemple : execute(sqlite3.connect('my.db'))"
            )

        sql, bindings = self.build()
        cursor = connection.cursor()
        cursor.execute(sql, bindings)

        if self._query_type == QueryType.SELECT:
            return cursor.fetchall()
        else:
            connection.commit()
            return cursor.rowcount

    # ================================================================== #
    #  UTILITAIRES                                                         #
    # ================================================================== #

    def clone(self) -> "QueryBuilder":
        """Retourne une copie profonde du builder (utile pour brancher des sous-requêtes)."""
        return copy.deepcopy(self)

    def __repr__(self) -> str:
        try:
            return f"<QueryBuilder sql={self.toSql()!r}>"
        except Exception as e:
            return f"<QueryBuilder [erreur: {e}]>"
