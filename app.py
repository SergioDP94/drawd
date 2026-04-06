import streamlit as st
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
import datetime

# Configuración de la página
st.set_page_config(page_title="Analizador de Drawdown", layout="wide")

st.title("📉 Dashboard de Análisis de Drawdown y Riesgo")
st.markdown("""
Esta aplicación permite medir la profundidad, duración y recuperación de las caídas de un activo, 
basado en el concepto de **Índice de Riqueza**.
""")

# --- SIDEBAR: Entradas del usuario ---
st.sidebar.header("Configuración de Activo")
ticker = st.sidebar.text_input("Ticker (ej. NVDA, SPY, BTC-USD)", value="NVDA")
start_date = st.sidebar.date_input("Fecha de inicio", datetime.date(2023, 1, 1))
end_date = st.sidebar.date_input("Fecha de fin", datetime.date.today())

# --- LÓGICA DE CÁLCULO ---
@st.cache_data
def get_data(symbol, start, end):
    df = yf.download(symbol, start=start, end=end)
    if df.empty:
        return None
    # Manejo de MultiIndex si yfinance lo devuelve
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df['Close']

data = get_data(ticker, start_date, end_date)

if data is not None:
    # 1. Retornos e Índice de Riqueza
    rets = data.pct_change().dropna()
    wealth_index = (1 + rets).cumprod()
    previous_peaks = wealth_index.cummax()
    drawdowns = (wealth_index / previous_peaks) - 1
    
    # 2. Métricas Clave
    mdd = drawdowns.min()
    mdd_date = drawdowns.idxmin()
    
    # Cálculo de duración máxima
    duracion = []
    count = 0
    for d in drawdowns:
        if d == 0: count = 0
        else: count += 1
        duracion.append(count)
    max_duration = max(duracion)

    # --- VISUALIZACIÓN ---
    
    # Fila 1: Métricas principales
    col1, col2, col3 = st.columns(3)
    col1.metric("Max Drawdown", f"{mdd:.2%}")
    col2.metric("Fecha del Piso", mdd_date.strftime('%Y-%m-%d'))
    col3.metric("Duración Máxima (Días)", f"{max_duration} días")

    # Fila 2: Gráfico de Riqueza vs Picos
    st.subheader("Trayectoria del Capital vs. Máximos Históricos")
    fig1, ax1 = plt.subplots(figsize=(12, 5))
    ax1.plot(wealth_index, label="Índice de Riqueza", color="royalblue")
    ax1.plot(previous_peaks, label="Picos Acumulados", linestyle="--", color="orange")
    ax1.fill_between(wealth_index.index, wealth_index, previous_peaks, color='red', alpha=0.2)
    ax1.legend()
    st.pyplot(fig1)

    # Fila 3: Gráfico de Drawdown y Duración
    col_a, col_b = st.columns(2)
    
    with col_a:
        st.subheader("Profundidad de Caídas (Drawdown)")
        fig2, ax2 = plt.subplots()
        ax2.fill_between(drawdowns.index, drawdowns, 0, color="red", alpha=0.5)
        ax2.set_ylabel("Caída %")
        st.pyplot(fig2)

    with col_b:
        st.subheader("Distribución de Duración")
        fig3, ax3 = plt.subplots()
        pd.Series(duracion).plot(kind='hist', bins=20, ax=ax3, color="gray", edgecolor="white")
        ax3.set_xlabel("Días bajo el máximo")
        st.pyplot(fig3)

    # --- TABLA DE DATOS RECIENTES (Corregida) ---
    st.subheader("Datos Detallados (Últimos 10 días)")
    
    # Creamos el diccionario asegurando que todos tengan el mismo índice que 'rets'
    # que es el que ya no tiene el primer valor nulo.
    resumen = pd.DataFrame({
        "Precio": data.loc[rets.index], # Sincronizamos el precio con los retornos
        "Retorno": rets,
        "Drawdown": drawdowns,
        "Días en Caída": duracion
    }).tail(10)
    
    st.dataframe(resumen.style.format({
        "Precio": "{:.2f}", 
        "Retorno": "{:.2%}", 
        "Drawdown": "{:.2%}"
    }))

else:
    st.error("No se encontraron datos para el ticker ingresado. Verifica el símbolo.")
