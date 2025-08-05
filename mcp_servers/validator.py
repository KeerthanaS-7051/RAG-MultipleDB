import re

def validate_sql(sql: str) -> bool:
    """
    Validate that the SQL query is safe:
    - Must start with SELECT
    - Cannot contain keywords like INSERT, UPDATE, DELETE, DROP, ALTER
    - No semicolons or multiple statements
    """

    sql_lower = sql.lower().strip()

    if not sql_lower.startswith("select"):
        return False

    blacklist = ["insert", "update", "delete", "drop", "alter", "create", "replace", "truncate"]
    if any(re.search(rf"\b{kw}\b", sql_lower) for kw in blacklist):
        return False

    # Disallow semicolons
    if ";" in sql_lower.replace(";", "", 1):
        return False

    # Disallow comments
    if "--" in sql_lower or "/*" in sql_lower or "*/" in sql_lower:
        return False

    return True
