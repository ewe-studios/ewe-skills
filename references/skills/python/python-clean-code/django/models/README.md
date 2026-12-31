# Design and query Django models

Use [Python Django Models](SKILL.md) for database relationships, transaction boundaries and slow queries.
A transaction groups related database changes so they can succeed or fail together.

## What to provide

Name the models, their relationships and the operation that reads or changes them.
For a slow page, provide a typical record count and the data the page displays.

## Example request

> The order list reads each customer separately. Load customer names and order lines together. Compare query counts before and after the change.

## What to expect

1. The agent checks the project's base models and traces which relationships the page reads.
2. It considers `select_related` for a single customer and `prefetch_related` for collections of order lines.
3. It compares returned data and query counts with a real test database.

Ask for the updated query and the measured counts.
An empty database can hide repeated queries. Include several orders with different customers and line counts.

See [query optimization](examples/query-optimization.md), [base models](examples/base-models-guide.md) and [database testing](examples/testing-with-docker.md).
