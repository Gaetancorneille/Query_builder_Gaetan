"""
grammar.py — Traducteur : état interne → chaîne SQL.

La Grammar est séparée du QueryBuilder pour plusieurs raisons :
  1. Single Responsibility : le QueryBuilder accumule l'état,
     la Grammar sait comment le sérialiser.
  2. On pourrait avoir plusieurs Grammar (MySQLGrammar, PostgresGrammar…)
     sans toucher au QueryBuilder.
  3. Les tests unitaires peuvent cibler le rendu indépendamment.
"""

from __future__ import annotations
from typing import TYPE_CHECKING, List, Tuple, Any

from enums import QueryType, WhereOperator
from clauses import WhereClause, HavingClause

if TYPE_CHECKING:
    from query_builder import QueryBuilder


class Grammar:
    """Transforme l'état d'un QueryBuilder en SQL + liste de bindings."""

    # ------------------------------------------------------------------ #
    #  Point d'entrée                                                      #
    # ------------------------------------------------------------------ #

    def compile(self, qb: "QueryBuilder") -> Tuple[str, List[Any]]:
        """
        Retourne (sql_string, bindings_list).
        Les bindings sont dans l'ordre d'apparition des '?' dans la requête.
        """
        bindings: List[Any] = []

        if qb._query_type == QueryType.SELECT:
            sql = self._compile_select(qb, bindings)
        elif qb._query_type == QueryType.INSERT:
            sql = self._compile_insert(qb, bindings)
        elif qb._query_type == QueryType.UPDATE:
            sql = self._compile_update(qb, bindings)
        elif qb._query_type == QueryType.DELETE:
            sql = self._compile_delete(qb, bindings)
        else:
            raise ValueError(f"Type de requête inconnu : {qb._query_type}")

        return sql, bindings

    # ------------------------------------------------------------------ #
    #  SELECT                                                               #
    # ------------------------------------------------------------------ #

    def _compile_select(self, qb: "QueryBuilder", bindings: List[Any]) -> str:
        parts: List[str] = []

        # SELECT [DISTINCT] colonnes
        cols = ", ".join(qb._columns) if qb._columns else "*"
        distinct = "DISTINCT " if qb._distinct else ""
        parts.append(f"SELECT {distinct}{cols}")

        # FROM
        if not qb._table:
            raise ValueError("Aucune table spécifiée (.from_table()).")
        parts.append(f"FROM {qb._table}")

        # JOIN
        for j in qb._joins:
            parts.append(f"{j.join_type.value} {j.table} ON {j.on}")

        # WHERE
        where_sql = self._compile_where(qb._wheres, bindings)
        if where_sql:
            parts.append(f"WHERE {where_sql}")

        # GROUP BY
        if qb._groups:
            parts.append(f"GROUP BY {', '.join(qb._groups)}")

        # HAVING
        having_sql = self._compile_where(qb._havings, bindings)
        if having_sql:
            parts.append(f"HAVING {having_sql}")

        # ORDER BY
        if qb._orders:
            order_parts = [f"{o.column} {o.direction.value}" for o in qb._orders]
            parts.append(f"ORDER BY {', '.join(order_parts)}")

        # LIMIT / OFFSET
        if qb._limit is not None:
            parts.append(f"LIMIT {qb._limit}")
        if qb._offset is not None:
            parts.append(f"OFFSET {qb._offset}")

        return "\n".join(parts)

    # ------------------------------------------------------------------ #
    #  INSERT                                                               #
    # ------------------------------------------------------------------ #

    def _compile_insert(self, qb: "QueryBuilder", bindings: List[Any]) -> str:
        if not qb._table:
            raise ValueError("Aucune table spécifiée (.from_table()).")
        if not qb._data:
            raise ValueError("Aucune donnée à insérer.")

        cols = ", ".join(qb._data.keys())
        placeholders = ", ".join("?" for _ in qb._data)
        bindings.extend(qb._data.values())

        return f"INSERT INTO {qb._table} ({cols})\nVALUES ({placeholders})"

    # ------------------------------------------------------------------ #
    #  UPDATE                                                               #
    # ------------------------------------------------------------------ #

    def _compile_update(self, qb: "QueryBuilder", bindings: List[Any]) -> str:
        if not qb._table:
            raise ValueError("Aucune table spécifiée.")
        if not qb._data:
            raise ValueError("Aucune donnée à mettre à jour.")

        set_parts = [f"{col} = ?" for col in qb._data.keys()]
        bindings.extend(qb._data.values())

        sql = f"UPDATE {qb._table}\nSET {', '.join(set_parts)}"

        where_sql = self._compile_where(qb._wheres, bindings)
        if where_sql:
            sql += f"\nWHERE {where_sql}"

        return sql

    # ------------------------------------------------------------------ #
    #  DELETE                                                               #
    # ------------------------------------------------------------------ #

    def _compile_delete(self, qb: "QueryBuilder", bindings: List[Any]) -> str:
        if not qb._table:
            raise ValueError("Aucune table spécifiée.")

        sql = f"DELETE FROM {qb._table}"

        where_sql = self._compile_where(qb._wheres, bindings)
        if where_sql:
            sql += f"\nWHERE {where_sql}"

        return sql

    # ------------------------------------------------------------------ #
    #  Helpers partagés                                                     #
    # ------------------------------------------------------------------ #

    def _compile_where(
        self,
        clauses: List[WhereClause | HavingClause],
        bindings: List[Any],
    ) -> str:
        """
        Compile une liste de WhereClause / HavingClause en SQL.
        Le premier connecteur (AND/OR) est ignoré car c'est la première condition.
        """
        if not clauses:
            return ""

        parts: List[str] = []
        for i, clause in enumerate(clauses):
            if clause.raw:
                # Expression brute, pas de binding
                expr = clause.column
            elif str(clause.operator).upper() == "IN":
                vals = list(clause.value)
                placeholders = ", ".join("?" for _ in vals)
                bindings.extend(vals)
                expr = f"{clause.column} IN ({placeholders})"
            elif str(clause.operator).upper() == "NOT IN":
                vals = list(clause.value)
                placeholders = ", ".join("?" for _ in vals)
                bindings.extend(vals)
                expr = f"{clause.column} NOT IN ({placeholders})"
            elif str(clause.operator).upper() == "BETWEEN":
                lo, hi = clause.value
                bindings.extend([lo, hi])
                expr = f"{clause.column} BETWEEN ? AND ?"
            elif clause.value is None:
                op_upper = str(clause.operator).upper()
                if op_upper in ("IS NULL", "IS NOT NULL"):
                    expr = f"{clause.column} {op_upper}"
                else:
                    expr = f"{clause.column} IS NULL"
            else:
                bindings.append(clause.value)
                expr = f"{clause.column} {clause.operator} ?"

            if i == 0:
                parts.append(expr)
            else:
                connector = clause.connector.value   # "AND" ou "OR"
                parts.append(f"{connector} {expr}")

        return " ".join(parts)
