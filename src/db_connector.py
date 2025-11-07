import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

class Database:
    def __init__(self):
        try:
            self.conn = mysql.connector.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=3306,
                user=os.getenv("DB_USER", "root"),
                password=os.getenv("DB_PASSWORD", ""),
                database=os.getenv("DB_NAME", "")
            )
            self.cursor = self.conn.cursor(dictionary=True)
            print("✅ Conexión a la base de datos establecida")
        except mysql.connector.Error as err:
            print(f"❌ Error de conexión a la base de datos: {err}")
            self.conn = None
            self.cursor = None

    def execute(self, sql, params=None):  # ✅ Acepta parámetros
        if not self.cursor:
            return {"error": "No hay conexión a la base de datos"}

        try:
            self.cursor.execute(sql, params or ())  # ✅ Ejecuta con parámetros si existen

            if sql.strip().lower().startswith("select"):
                resultados = self.cursor.fetchall()
                return resultados

            self.conn.commit()
            return {"status": "ok"}

        except mysql.connector.Error as err:
            print(f"❌ Error al ejecutar SQL: {err}")
            return {"error": str(err)}
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
            return {"error": str(e)}




