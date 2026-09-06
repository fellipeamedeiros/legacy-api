"""Application layer of the customer management system.

This package replaces the monolithic ``legacy_system.py`` script with a
structure with separated responsibilities:

- ``models``: domain entities.
- ``config``: configuration via environment variables.
- ``repository``: data access (currently in memory, easily replaceable).
- ``services``: business rules (interest, discount, reports).
- ``mcp_server``: exposing the functionality as MCP tools.
"""
