"""Log / SQL parser: logs, SQL schemas and test reports -> chunks for the `logs_sql` segment."""

from .chunker import chunk_log_sql_file

__all__ = ["chunk_log_sql_file"]
