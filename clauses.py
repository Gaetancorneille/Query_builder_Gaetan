"""
clauses.py — Petites structures de données immuables représentant
             chaque clause d'une requête SQL.
             
Chaque dataclass stocke uniquement ce qui lui est propre :
- pas de logique de rendu ici, seulement des données.
- Le rendu SQL est centralisé dans grammar.py.
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple
from enums import JoinType, OrderDirection, WhereOperator


@dataclass
class WhereClause:
    """
    Représente une condition WHERE / HAVING.

    column   : nom de la colonne (ou expression brute si raw=True)
    operator : opérateur SQL  (=, >, LIKE, IN, BETWEEN …)
    value    : valeur liée (peut être None pour IS NULL / IS NOT NULL)
    connector: AND ou OR — détermine comment cette clause se chaîne
               à la précédente.
    raw      : si True, `column` est inséré tel quel dans la requête
               (utile pour des sous-expressions complexes).
    """
    column:    str
    operator:  str
    value:     Any
    connector: WhereOperator = WhereOperator.AND
    raw:       bool = False


@dataclass
class JoinClause:
    """Représente un JOIN."""
    join_type: JoinType
    table:     str
    on:        str          # ex. "users.id = orders.user_id"


@dataclass
class OrderClause:
    """Représente un ORDER BY sur une colonne."""
    column:    str
    direction: OrderDirection = OrderDirection.ASC


@dataclass
class HavingClause:
    """Représente une condition HAVING (identique à WhereClause structurellement)."""
    column:    str
    operator:  str
    value:     Any
    connector: WhereOperator = WhereOperator.AND
    raw:       bool = False
