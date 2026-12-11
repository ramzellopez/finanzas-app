import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import math
from datetime import datetime

# Configuración de página (ideal para móvil y PC)
st.set_page_config(page_title="Mis Finanzas", page_icon="💰", layout="centered")

# Conexión a Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

# --- FUNCIONES DE MEMORIA ---
def cargar_datos():
    df_saldos = conn.read(worksheet="Saldos", ttl=0)
    return df_saldos.iloc[0].to_dict()

def guardar_saldos(datos):
    df_nuevo = pd.DataFrame([datos])
    conn.update(worksheet="Saldos", data=df_nuevo)

def registrar_historial(tipo, cuenta, monto, detalle):
    try:
        df_hist = conn.read(worksheet="Historial", ttl=0)
    except Exception:
        df_hist = pd.DataFrame(columns=["Fecha", "Tipo", "Cuenta", "Monto", "Detalle"])
    
    nuevo_reg = pd.DataFrame([{
        "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Tipo": tipo,
        "Cuenta": cuenta,
        "Monto": round(monto, 2),
        "Detalle": detalle
    }])
    df_actualizado = pd.concat([df_hist, nuevo_reg], ignore_index=True)
    conn.update(worksheet="Historial", data=df_actualizado)

# Cargar estado actual
datos = cargar_datos()
libre = float(datos["Dinero_Libre"])
ahorro = float(datos["Ahorro"])
inversion = float(datos["Inversion"])
meta = float(datos["Meta"])
aporte_semanal = float(datos["Aporte_Semanal"])

# --- INTERFAZ PRINCIPAL ---
st.title("💰 Control de Cuentas y Meta")

# 1. Tarjetas de Saldos Actuales
col1, col2, col3 = st.columns(3)
col1.metric("🟢 Dinero Libre (34%)", f"S/ {libre:,.2f}")
col2.metric("🔵 Ahorro (33%)", f"S/ {ahorro:,.2f}")
col3.metric("🟡 Inversión (33%)", f"S/ {inversion:,.2f}")

st.divider()

# 2. Proyección de la Meta (Solo basada en Ahorro)
st.subheader("🎯 Progreso hacia la Meta (Ahorro)")
falta = max(0.0, meta - ahorro)
progreso = min(1.0, ahorro / meta) if meta > 0 else 1.0
st.progress(progreso, text=f"Avance: S/ {ahorro:,.2f} de S/ {meta:,.2f} ({progreso*100:.1f}%)")

if falta == 0:
    st.success("🎉 ¡Felicidades! Has alcanzado tu meta de ahorro.")
else:
    ahorro_semanal_esperado = aporte_semanal * 0.33
    if ahorro_semanal_esperado > 0:
        semanas = falta / ahorro_semanal_esperado
        bloques_4_sem = semanas / 4
        dias = semanas * 7
        anios = dias / 365

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Falta", f"S/ {falta:,.2f}")
        m2.metric("Semanas", f"{math.ceil(semanas)}")
        m3.metric("4 Semanas", f"{bloques_4_sem:.1f}")
        m4.metric("Días / Años", f"{math.ceil(dias)}d / {anios:.1f}a")
        st.caption(f"Calculado con un ingreso semanal de **S/ {aporte_semanal:.2f}** (S/ {ahorro_semanal_esperado:.2f}/sem a Ahorro).")
    else:
        st.warning("Configura un aporte semanal mayor a 0 para calcular el tiempo restante.")

st.divider()

# 3. Pestañas de Operaciones
tab_ingresar, tab_retirar, tab_config = st.tabs(["➕ Ingresar (Reparto)", "➖ Retirar por Sección", "⚙️ Ajustes"])

with tab_ingresar:
    st.write("Ingresa un monto total y se repartirá automáticamente (34% / 33% / 33%):")
    monto_ingreso = st.number_input("Monto total a ingresar (S/)", min_value=0.0, value=aporte_semanal, step=1.0)
    nota_in = st.text_input("Nota (opcional)", placeholder="Ej. Pago semanal")
    
    if st.button("Confirmar Ingreso", type="primary", use_container_width=True):
        if monto_ingreso > 0:
            add_libre = round(monto_ingreso * 0.34, 2)
            add_ahorro = round(monto_ingreso * 0.33, 2)
            # El resto exacto va a inversión para evitar pérdida de céntimos por redondeo
            add_inv = round(monto_ingreso - add_libre - add_ahorro, 2)
            
            datos["Dinero_Libre"] = round(libre + add_libre, 2)
            datos["Ahorro"] = round(ahorro + add_ahorro, 2)
            datos["Inversion"] = round(inversion + add_inv, 2)
            
            guardar_saldos(datos)
            registrar_historial("Ingreso", "Todas (Reparto)", monto_ingreso, f"L:{add_libre} | A:{add_ahorro} | I:{add_inv} - {nota_in}")
            st.success(f"¡Ingresado! +S/ {add_libre} Libre | +S/ {add_ahorro} Ahorro | +S/ {add_inv} Inversión")
            st.rerun()

with tab_retirar:
    st.write("Retira dinero individualmente de una de tus secciones:")
    seccion = st.selectbox("¿De qué sección vas a retirar?", ["Dinero Libre", "Ahorro", "Inversión"])
    mapa_col = {"Dinero Libre": "Dinero_Libre", "Ahorro": "Ahorro", "Inversión": "Inversion"}
    saldo_disp = float(datos[mapa_col[seccion]])
    
    st.info(f"Saldo disponible en **{seccion}**: S/ {saldo_disp:,.2f}")
    monto_retiro = st.number_input("Monto a retirar (S/)", min_value=0.0, max_value=saldo_disp, step=1.0)
    nota_out = st.text_input("Motivo del retiro (opcional)", placeholder="Ej. Compra / Emergencia")
    
    if st.button("Confirmar Retiro", type="primary", use_container_width=True):
        if monto_retiro > 0:
            datos[mapa_col[seccion]] = round(saldo_disp - monto_retiro, 2)
            guardar_saldos(datos)
            registrar_historial("Retiro", seccion, -monto_retiro, nota_out)
            st.success(f"Retiro de S/ {monto_retiro:.2f} registrado en {seccion}.")
            st.rerun()

with tab_config:
    st.write("Modifica tu meta o tu aporte semanal base:")
    nueva_meta = st.number_input("Meta de Ahorro (S/)", min_value=1.0, value=meta, step=50.0)
    nuevo_aporte = st.number_input("Aporte Semanal Total (S/)", min_value=1.0, value=aporte_semanal, step=5.0)
    
    if st.button("Guardar Configuración", use_container_width=True):
        datos["Meta"] = nueva_meta
        datos["Aporte_Semanal"] = nuevo_aporte
        guardar_saldos(datos)
        st.success("Parámetros actualizados.")
        st.rerun()
