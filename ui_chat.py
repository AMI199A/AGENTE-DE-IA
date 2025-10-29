import streamlit as st
from src.agent import Agent

st.set_page_config(page_title="Agente IA SQL", page_icon="🤖", layout="wide")

agent = Agent()

TABLAS = {
    "clientes": ["nombre", "telefono", "direccion"],
    "proveedores": ["nombre", "telefono", "direccion"],
    "productos": ["nombre", "precio", "stock", "id_proveedor"],
    "ventas": ["id_cliente", "fecha", "total"],
    "detalle_venta": ["id_venta", "id_producto", "cantidad", "subtotal"]
}

accion = st.sidebar.selectbox("Acción", ["Consultar", "Agregar", "Actualizar", "Eliminar"])
tabla = st.sidebar.selectbox("Tabla", list(TABLAS.keys()))

# 🧠 CONSULTAR (IA)
if accion == "Consultar":
    st.title("🤖 Agente de IA SQL")
    st.caption("Haz preguntas en lenguaje natural y el agente responderá con resultados de tu base de datos.")

    if "mensajes" not in st.session_state:
        st.session_state.mensajes = []

    for msg in st.session_state.mensajes:
        if msg["role"] == "user":
            st.markdown(f"**🧑 Tú:** {msg['content']}")
        else:
            st.markdown(f"**🤖 Agente:** {msg['content']}")
            if "sql" in msg:
                st.code(msg["sql"], language="sql")
            if "tabla" in msg:
                st.dataframe(msg["tabla"])

    consulta = st.chat_input("💬 Escribe tu consulta...")

    if consulta:
        st.session_state.mensajes.append({"role": "user", "content": consulta})
        with st.spinner("Procesando..."):
            respuesta, sql = agent.procesar_consulta(consulta)

        if isinstance(respuesta, list):
            st.session_state.mensajes.append({
                "role": "bot",
                "content": "✅ Resultados:",
                "sql": sql,
                "tabla": respuesta
            })
        else:
            st.session_state.mensajes.append({
                "role": "bot",
                "content": respuesta,
                "sql": sql
            })

        st.rerun()

# 🆕 AGREGAR
elif accion == "Agregar":
    st.subheader(f"🆕 Agregar en tabla '{tabla}'")
    campos = TABLAS[tabla]
    valores = {}
    for campo in campos:
        valores[campo] = st.text_input(f"{campo}")

    if st.button("Guardar"):
        columnas = ", ".join(campos)
        datos = "', '".join(valores[c] for c in campos)
        sql = f"INSERT INTO {tabla} ({columnas}) VALUES ('{datos}')"
        resultado = agent.db.execute(sql)
        if isinstance(resultado, dict) and "status" in resultado:
            st.success("✅ Registro agregado correctamente")
        else:
            st.error(f"❌ Error: {resultado.get('error', 'Desconocido')}")

# ✏️ ACTUALIZAR con vista previa y confirmación
elif accion == "Actualizar":
    st.subheader(f"✏️ Actualizar registro en '{tabla}'")
    id_field = f"id_{tabla[:-1]}" if tabla != "detalle_venta" else "id_detalle"
    id_valor = st.number_input(f"{id_field}", min_value=1, step=1)
    campos = TABLAS[tabla]
    nuevos = {}
    for campo in campos:
        nuevos[campo] = st.text_input(f"Nuevo {campo}")

    if st.button("Previsualizar actualización"):
        set_clause = ", ".join([f"{k} = '{v}'" for k, v in nuevos.items() if v])
        sql = f"UPDATE {tabla} SET {set_clause} WHERE {id_field} = {id_valor}"

        # Vista previa del registro actual
        preview_sql = f"SELECT * FROM {tabla} WHERE {id_field} = {id_valor}"
        preview = agent.db.execute(preview_sql)
        if isinstance(preview, list) and preview:
            st.write("🔍 Registro actual:")
            st.dataframe(preview)

        st.warning("⚠️ Esta acción modificará el registro permanentemente.")
        st.code(sql, language="sql")
        confirmar = st.checkbox("✅ Sí, confirmar actualización")

        if confirmar:
            resultado = agent.db.execute(sql)
            if isinstance(resultado, dict) and "status" in resultado:
                st.success("✅ Registro actualizado correctamente")
            else:
                st.error(f"❌ Error: {resultado.get('error', 'Desconocido')}")

# ❌ ELIMINAR con vista previa y confirmación
elif accion == "Eliminar":
    st.subheader(f"❌ Eliminar registro de '{tabla}'")
    id_field = f"id_{tabla[:-1]}" if tabla != "detalle_venta" else "id_detalle"
    id_valor = st.number_input(f"{id_field}", min_value=1, step=1)

    if st.button("Previsualizar eliminación"):
        sql = f"DELETE FROM {tabla} WHERE {id_field} = {id_valor}"

        # Vista previa del registro a eliminar
        preview_sql = f"SELECT * FROM {tabla} WHERE {id_field} = {id_valor}"
        preview = agent.db.execute(preview_sql)
        if isinstance(preview, list) and preview:
            st.write("🔍 Registro que será eliminado:")
            st.dataframe(preview)

        st.error("⚠️ Esta acción eliminará el registro permanentemente.")
        st.code(sql, language="sql")
        confirmar = st.checkbox("✅ Sí, confirmar eliminación")

        if confirmar:
            resultado = agent.db.execute(sql)
            if isinstance(resultado, dict) and "status" in resultado:
                st.success("✅ Registro eliminado correctamente")
            else:
                st.error(f"❌ Error: {resultado.get('error', 'Desconocido')}")









