"""
enums.py — Constantes et types utilisés dans le QueryBuilder.
"""

from enum import Enum, auto


class QueryType(Enum):
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class JoinType(Enum):
    INNER = "INNER JOIN"
    LEFT  = "LEFT JOIN"
    RIGHT = "RIGHT JOIN"
    FULL  = "FULL OUTER JOIN"
    CROSS = "CROSS JOIN"


class OrderDirection(Enum):
    ASC  = "ASC"
    DESC = "DESC"


class WhereOperator(Enum):
    AND = "AND"
    OR  = "OR"
