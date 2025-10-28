def is_query_safe(sql):
    sql_lower = sql.lower()
    peligrosas = ["drop", "truncate", "alter", "delete from"]
    for palabra in peligrosas:
        if palabra in sql_lower and "where" not in sql_lower:
            return False
    return True