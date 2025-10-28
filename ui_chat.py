from src.agent import Agent
import streamlit as st

st.set_page_config(page_title="Agente IA SQL", page_icon="🤖", layout="wide")

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

agent = Agent()

st.title("🤖 Agente de IA SQL")
st.caption("Haz preguntas en lenguaje natural y el agente responderá con resultados de tu base de datos.")

for msg in st.session_state.mensajes:
    if msg["role"] == "user":
        st.markdown(f"**Tú:** {msg['content']}")
    else:
        st.markdown(f"**Agente:** {msg['content']}")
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

