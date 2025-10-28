from src.groq_client import client
from src.db_connector import Database
from src.sql_verifier import is_query_safe

class Agent:
    def __init__(self):
        self.db = Database()

    def procesar_consulta(self, pregunta):
        print("✅ Usando prompt reforzado para SQL seguro")

        prompt = f"""
        Convierte esta solicitud en una consulta SQL válida para MySQL.
        Usa exclusivamente las siguientes tablas: clientes, proveedores, productos, ventas, detalle_venta.
        NO traduzcas ni inventes nombres de tablas o campos.
        Respóndeme solo con la consulta SQL, sin explicaciones ni comentarios.
        Solicitud: {pregunta}
        """

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )

        sql = response.choices[0].message.content.strip()
        print(f"🧠 SQL generado: {sql}")

        if not is_query_safe(sql):
            return "⚠️ Consulta bloqueada por motivos de seguridad.", sql

        try:
            resultado = self.db.execute(sql)

            if isinstance(resultado, dict) and "error" in resultado:
                return f"❌ Error al ejecutar SQL: {resultado['error']}", sql

            if isinstance(resultado, list):
                if not resultado:
                    return "✅ Consulta ejecutada, pero no hay resultados.", sql
                return resultado, sql  # Devuelve lista de diccionarios para st.dataframe()

            if isinstance(resultado, dict) and "status" in resultado:
                return "✅ Consulta ejecutada correctamente.", sql

            return "⚠️ Resultado inesperado.", sql

        except Exception as e:
            return f"❌ Error inesperado: {e}", sql




