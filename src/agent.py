from src.groq_client import client
from src.db_connector import Database
from src.sql_verifier import is_query_safe
import unicodedata
import re

TABLAS = {
    "clientes": ["nombre", "telefono", "direccion"],
    "proveedores": ["nombre", "telefono", "direccion"],
    "productos": ["nombre", "precio", "stock", "id_proveedor"],
    "ventas": ["id_cliente", "fecha", "total"],
    "detalle_venta": ["id_venta", "id_producto", "cantidad", "subtotal"]
}

class Agent:
    def __init__(self):
        self.db = Database()

    def normalizar_texto(self, texto):
        return ''.join(
            c for c in unicodedata.normalize('NFD', texto)
            if unicodedata.category(c) != 'Mn'
        )

    def limpiar_sql(self, sql):
        if sql.startswith("```sql"):
            sql = sql.replace("```sql", "").strip()
        if sql.endswith("```"):
            sql = sql.replace("```", "").strip()
        return sql

    def detectar_tabla(self, sql):
        sql_lower = sql.lower()
        match_select = re.search(r"select\s+(.*?)\s+from\s+(\w+)\s*(\w+)?", sql_lower)
        if match_select:
            tabla = match_select.group(2)
            alias = match_select.group(3)
            for t in TABLAS:
                if tabla == t or (alias and alias.startswith(t[0])):
                    return t
        for tabla, campos in TABLAS.items():
            for campo in campos:
                if campo in sql_lower:
                    return tabla
        for tabla in TABLAS:
            id_field = f"id_{tabla[:-1]}" if tabla != "detalle_venta" else "id_detalle"
            if id_field in sql_lower:
                return tabla
        return None

    def detectar_aliases(self, sql):
        sql_lower = sql.lower()
        alias_map = {}
        matches = re.findall(r"(from|join)\s+(\w+)\s+(?:as\s+)?(\w+)", sql_lower)
        for _, tabla, alias in matches:
            if tabla in TABLAS:
                alias_map[alias] = tabla
        return alias_map

    def verificar_tabla_por_valor(self, campo, valor):
        for tabla, campos in TABLAS.items():
            if campo in campos:
                sql = f"SELECT * FROM {tabla} WHERE {campo} = %s LIMIT 1"
                resultado = self.db.execute(sql, [valor])
                if isinstance(resultado, list) and resultado:
                    return tabla
        return None

    def verificar_impacto(self, sql):
        if sql.lower().startswith(("delete", "update")):
            match = re.search(r"where\s+(.+)", sql.lower())
            if match:
                condition = match.group(1)
                tabla = self.detectar_tabla(sql)
                if tabla:
                    preview_sql = f"SELECT * FROM {tabla} WHERE {condition}"
                    resultado = self.db.execute(preview_sql)
                    if isinstance(resultado, list) and len(resultado) > 1:
                        return f"⚠️ Esta consulta afectará {len(resultado)} registros. ¿Estás seguro?"
        return None

    def es_mensaje_conversacional(self, texto):
        texto = texto.lower().strip()
        saludos = ["hola", "buenas", "qué tal", "hey", "saludos", "hi", "hello"]
        triviales = ["cómo estás", "gracias", "ok", "listo", "adiós", "bye"]
        return any(frase in texto for frase in saludos + triviales)

    def validar_campos(self, sql, tabla_principal):
        alias_map = self.detectar_aliases(sql)
        palabras_clave = {
            "select", "from", "where", "and", "or", "=", "*", "update", "delete", "insert", "into", "values",
            "set", "like", "limit", "group", "by", "order", "asc", "desc", "join", "on", "not", "null"
        }

        # Validar campos con alias (ej. pr.nombre)
        campos_con_alias = re.findall(r"\b(\w+)\.(\w+)", sql.lower())
        for alias, campo in campos_con_alias:
            if campo in palabras_clave or alias in palabras_clave:
                continue
            tabla = alias_map.get(alias)
            if not tabla:
                continue
            campos_validos = TABLAS.get(tabla, [])
            if campo not in campos_validos and campo not in [f"id_{tabla[:-1]}", "id_detalle"]:
                return f"⚠️ El campo '{campo}' no existe en la tabla '{tabla}'."

        # Validar campos sin alias (ej. nombre)
        campos_sin_alias = re.findall(r"\b(?:where|set|and|or)\s+(\w+)", sql.lower())
        campos_validos = TABLAS.get(tabla_principal, [])
        for campo in campos_sin_alias:
            if campo in palabras_clave or campo in alias_map:
                continue
            if campo not in campos_validos and campo not in [f"id_{tabla_principal[:-1]}", "id_detalle"]:
                return f"⚠️ El campo '{campo}' no existe en la tabla '{tabla_principal}'."

        return None

    def procesar_consulta(self, pregunta):
        print("✅ Usando prompt reforzado para SQL seguro")

        pregunta = self.normalizar_texto(pregunta)

        if self.es_mensaje_conversacional(pregunta):
            return (
                "👋 ¡Hola! Soy un agente creado para ayudarte a realizar consultas sobre tu base de datos. "
                "Puedes escribirme en lenguaje natural y yo me encargaré de convertirlo en SQL. ¿Qué te gustaría consultar hoy?",
                None
            )

        prompt = f"""
        Convierte esta solicitud en una consulta SQL válida para MySQL.
        Puedes generar consultas tipo SELECT, INSERT, UPDATE o DELETE, pero asegúrate de incluir cláusulas WHERE cuando sea necesario.
        Usa exclusivamente las siguientes tablas y sus campos:

        clientes(nombre, telefono, direccion)
        proveedores(nombre, telefono, direccion)
        productos(nombre, precio, stock, id_proveedor)
        ventas(id_cliente, fecha, total)
        detalle_venta(id_venta, id_producto, cantidad, subtotal)

        Utiliza las claves primarias reales como condiciones en WHERE (por ejemplo: id_cliente, id_producto, etc.).
        NO inventes ni reformules nombres de tablas o campos. Usa exactamente los nombres definidos arriba.
        Respóndeme solo con la consulta SQL, sin explicaciones ni comentarios.
        Solicitud: {pregunta}
        """

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )

        sql = self.limpiar_sql(response.choices[0].message.content.strip())
        print(f"🧠 SQL generado: {sql}")

        if not is_query_safe(sql):
            return "⚠️ Consulta bloqueada por motivos de seguridad.", sql

        tabla = self.detectar_tabla(sql)

        match = re.search(r"where\s+(\w+)\s*=\s*['\"]?([\w\s@.\-]+)['\"]?", sql.lower())
        if match:
            campo_where = match.group(1)
            valor_where = match.group(2)
            tabla_verificada = self.verificar_tabla_por_valor(campo_where, valor_where)
            if tabla_verificada and tabla_verificada != tabla:
                print(f"🔄 Corrigiendo tabla: {tabla} → {tabla_verificada}")
                sql = re.sub(rf"\b{tabla}\b", tabla_verificada, sql, count=1)
                tabla = tabla_verificada

        if not tabla:
            return "⚠️ No se pudo identificar la tabla objetivo.", sql

        error_campos = self.validar_campos(sql, tabla)
        if error_campos:
            return error_campos, sql

        advertencia = self.verificar_impacto(sql)
        if advertencia:
            print(advertencia)
            return advertencia, sql

        try:
            resultado = self.db.execute(sql)

            if isinstance(resultado, dict) and "error" in resultado:
                return f"❌ Error al ejecutar SQL: {resultado['error']}", sql

            if isinstance(resultado, list):
                if not resultado:
                    return "✅ Consulta ejecutada, pero no hay resultados.", sql
                return resultado, sql

            if isinstance(resultado, dict) and "status" in resultado:
                return "✅ Consulta ejecutada correctamente.", sql

            return "⚠️ Resultado inesperado.", sql

        except Exception as e:
            return f"❌ Error inesperado: {e}", sql







#MARLON ESTUARDO CHEN CACAO 0902-23-5365


















