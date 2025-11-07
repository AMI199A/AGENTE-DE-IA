import streamlit as st
from src.agent import Agent
import time  #necesario para simular la pausa

st.set_page_config(page_title="AI ASISTENTE VENTA", page_icon="🤖", layout="wide")

# CSS para fondo RGB futurista con colores llamativos que cambian
st.markdown(
    """
    <style>
    @keyframes gradientShift {
        0% { background: linear-gradient(45deg, rgb(51, 0, 0), rgb(0, 51, 0), rgb(0, 0, 51)); }
        33% { background: linear-gradient(45deg, rgb(0, 51, 0), rgb(0, 0, 51), rgb(51, 0, 0)); }
        66% { background: linear-gradient(45deg, rgb(0, 0, 51), rgb(51, 0, 0), rgb(0, 51, 0)); }
        100% { background: linear-gradient(45deg, rgb(51, 0, 0), rgb(0, 51, 0), rgb(0, 0, 51)); }
    }
    .stApp {
        animation: gradientShift 5s infinite;
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True
)

agent = Agent()

st.title("AI ASISTENTE VENTA")
# Imagen del robot simulando IA
st.markdown("<div style='font-size: 150px; text-align: center;'>🤖</div>", unsafe_allow_html=True)
st.caption("Tu agente inteligente para explorar y consultar tu sistema de ventas.")

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

#Mostrar historial de mensajes 
for msg in st.session_state.mensajes:
    if msg["role"] == "user":
        st.markdown(
            f"""
            <div style='background-color:#222c3d; color:#a8dfff; padding:12px; border-left:5px solid #3399ff;
                        border-radius:10px; margin-bottom:12px; box-shadow: 0 0 8px rgba(51,153,255,0.3)'>
                <strong>🧑 Tú:</strong> {msg['content']}
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            f"""
            <div style='background-color:#1b1b1b; color:#e0ffff; padding:12px; border-left:5px solid #00c8c8;
                        border-radius:10px; margin-bottom:12px; box-shadow: 0 0 8px rgba(0,200,200,0.3)'>
                <strong>🤖 Agente:</strong> {msg['content']}
            </div>
            """,
            unsafe_allow_html=True
        )
        if "sql" in msg:
            st.code(msg["sql"], language="sql")
        if "tabla" in msg:
            tabla = msg["tabla"]
            if tabla:
                columnas = tabla[0].keys()

                #Detectar tipo de tabla por columnas
                icono = "📄 Resultados"
                if set(columnas) >= {"id_cliente", "nombre", "telefono", "direccion"}:
                    icono = "🧑 Clientes"
                elif set(columnas) >= {"nombre", "precio", "stock"}:
                    icono = "📦 Productos"
                elif set(columnas) >= {"id_cliente", "fecha", "total"}:
                    icono = "🧾 Ventas"
                elif set(columnas) >= {"id_venta", "id_producto", "cantidad"}:
                    icono = "🧮 Detalle de venta"
                elif set(columnas) >= {"nombre", "telefono", "direccion"}:
                    icono = "🏢 Proveedores"

                st.markdown(f"<h5 style='color:#ffaa00'>{icono}</h5>", unsafe_allow_html=True)

                html = """
                <style>
                .custom-table {
                    width: 100%;
                    border-collapse: collapse;
                    background-color: #1e1e1e;
                    color: #f0f0f0;
                    font-size: 14px;
                    border-radius: 8px;
                    overflow: hidden;
                }
                .custom-table th {
                    background-color: #2a2a2a;
                    padding: 10px;
                    text-align: left;
                    border-bottom: 1px solid #444;
                }
                .custom-table td {
                    padding: 10px;
                    border-bottom: 1px solid #333;
                }
                .custom-table tr:hover {
                    background-color: #292929;
                }
                </style>
                <table class='custom-table'>
                <thead><tr>
                """
                for col in columnas:
                    html += f"<th>{col}</th>"
                html += "</tr></thead><tbody>"
                for fila in tabla:
                    html += "<tr>"
                    for val in fila.values():
                        html += f"<td>{val}</td>"
                    html += "</tr>"
                html += "</tbody></table>"

                st.markdown(html, unsafe_allow_html=True)

#Entrada del usuario
consulta = st.chat_input("💬 Escribe tu consulta...   Ejemplo: Muestrame la tabla de clientes")

if consulta:
    st.session_state.mensajes.append({"role": "user", "content": consulta})

    #Efecto "escribiendo..." 
    placeholder = st.empty()
    for i in range(3):
        placeholder.markdown(
            f"""
            <div style='background-color:#1b1b1b; color:#00c8c8; padding:12px; border-left:5px solid #00c8c8;
                        border-radius:10px; margin-bottom:12px; box-shadow: 0 0 8px rgba(0,200,200,0.3)'>
                <strong>🤖 Agente está escribiendo{'.' * (i + 1)}</strong>
            </div>
            """,
            unsafe_allow_html=True
        )
        time.sleep(0.5)
    placeholder.empty()

    #Procesar consulta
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





