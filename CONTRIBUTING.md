# Contributing

AI Venture Analyst is a financial-analysis application. Contributions should favor correctness, traceability, and explicit assumptions.

## Guidelines

- Add tests for financial formulas, valuation logic, and edge cases.
- Keep AI-generated claims grounded in retrieved project evidence and preserve citation behavior.
- Document changes to assumptions, model routing, APIs, or report generation.
- Never commit API keys, JWT secrets, database credentials, uploaded documents, or generated private reports.

## Pull requests

Describe the problem, implementation, validation, and any changes to financial assumptions or AI behavior. Prefer focused changes that can be reviewed independently.

## Pre-merge checklist

- [ ] Financial formulas include boundary-case coverage where applicable.
- [ ] New metrics define behavior for missing or zero-valued inputs.
- [ ] AI-generated claims remain traceable to source evidence.
- [ ] Changes to assumptions are explicitly documented.
