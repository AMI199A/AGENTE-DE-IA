from src.db_connector import Database

# Crear instancia de Database para probar la conexión
db = Database()

# Verificar si la conexión fue exitosa
if db.conn:
    print("✅ La base de datos está conectada correctamente.")
else:
    print("❌ La base de datos no está conectada.")
