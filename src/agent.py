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
        for tabla in TABLAS:
            if tabla in sql_lower:
                return tabla
        for tabla, campos in TABLAS.items():
            for campo in campos:
                if campo in sql_lower:
                    return tabla
        for tabla in TABLAS:
            id_field = f"id_{tabla[:-1]}" if tabla != "detalle_venta" else "id_detalle"
            if id_field in sql_lower:
                return tabla
        return None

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

    def procesar_consulta(self, pregunta):
        print("✅ Usando prompt reforzado para SQL seguro")

        pregunta = self.normalizar_texto(pregunta)

        prompt = f"""
        Convierte esta solicitud en una consulta SQL válida para MySQL.
        Puedes generar consultas tipo SELECT, INSERT, UPDATE o DELETE, pero asegúrate de incluir cláusulas WHERE cuando sea necesario.
        Usa exclusivamente las siguientes tablas: clientes, proveedores, productos, ventas, detalle_venta.
        Utiliza las claves primarias reales como condiciones en WHERE (por ejemplo: id_cliente, id_producto, etc.).
        NO traduzcas ni inventes nombres de tablas o campos.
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

        # 🔍 Verificación de tabla por valor en WHERE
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

        # ⚠️ Verificar impacto antes de ejecutar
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











