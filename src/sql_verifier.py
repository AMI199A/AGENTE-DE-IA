def is_query_safe(sql):
    sql_lower = sql.lower()
    peligrosas = ["drop", "truncate", "alter"]

    # Bloquea instrucciones peligrosas
    if any(p in sql_lower for p in peligrosas):
        return False

    # Bloquea DELETE o UPDATE sin WHERE
    if "delete" in sql_lower or "update" in sql_lower:
        if "where" not in sql_lower:
            return False

        # Verifica que la cláusula WHERE tenga una condición básica
        where_index = sql_lower.find("where")
        condicion = sql_lower[where_index + 5:].strip()
        if not condicion or "=" not in condicion:
            return False

    return True





#MARLON ESTUARDO CHEN CACAO 0902-23-5365

