"""Task families. Importing this package registers every family, in this order."""

from . import jobshop, cvrp, knapsack, rostering, batching, jobshop_repair, roster_repair  # noqa: F401

#: Family names in registration order.
FAMILIES = (
    "jobshop",
    "cvrp",
    "knapsack",
    "rostering",
    "order_batching",
    "jobshop_repair",
    "roster_repair",
)
