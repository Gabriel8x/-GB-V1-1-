import time
from pathlib import Path
import sys
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

sys.path.append(str(Path(__file__).resolve().parent))
from engine import PaperEngine

st.set_page_config(page_title="GB V1.1 LIVE PAPER", layout="wide")

if "engine" not in st.session_state:
    st.session_state.engine = PaperEngine()
engine = st.session_state.engine

st.title("GB V1.1 — LIVE PAPER")
st.caption("MODO PAPER • Banca virtual $10.000 • SEM EXECUÇÃO DE ORDENS REAIS")

with st.sidebar:
    st.header("Configuração")
    engine.stake = st.number_input("Entrada virtual ($)", 1.0, 500.0, float(engine.stake), 1.0)
    engine.expiry_seconds = st.selectbox("Expiração (segundos)", [30, 60, 90, 120], index=1)
    engine.stop_loss_daily = st.number_input("Stop diário ($)", 10.0, 2000.0, float(engine.stop_loss_daily), 10.0)
    engine.max_consecutive_losses = st.number_input("Máx. perdas consecutivas", 1, 20, int(engine.max_consecutive_losses), 1)

    if st.button("RESETAR SESSÃO", use_container_width=True):
        engine.reset()
        st.rerun()

    if st.button("ABRIR SINAL AGORA", use_container_width=True):
        engine.open_trade()

# Atualização do motor
engine.tick_price()
engine.settle()
direction, probability, features = engine.model_signal()

stats = engine.stats()
pending = engine.trades[0] if engine.trades else None
remaining = max(0, int(pending.expires_at-time.time())) if pending else 0

c1,c2,c3,c4,c5 = st.columns(5)
c1.metric("Banca", f"${stats['balance']:,.2f}")
c2.metric("P/L", f"${stats['pnl']:,.2f}")
c3.metric("Win rate", f"{stats['win_rate']*100:.1f}%")
c4.metric("Operações", stats["trades"])
c5.metric("Drawdown", f"${stats['drawdown']:,.2f}")

left, right = st.columns([2,1])

with left:
    st.subheader("Mercado")
    series = pd.Series(engine.price_history)
    fig = go.Figure()
    fig.add_trace(go.Scatter(y=series, mode="lines", name="Preço"))
    fig.update_layout(height=430, margin=dict(l=20,r=20,t=30,b=20))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Sinal GB V1.1")
    if pending:
        st.success(f"{pending.direction}")
        st.metric("Probabilidade estimada", f"{pending.probability*100:.1f}%")
        st.metric("Tempo restante", f"{remaining}s")
        st.write(f"Entrada: ${pending.entry:.5f}")
    else:
        if direction == "CALL":
            st.success("CALL")
        elif direction == "PUT":
            st.error("PUT")
        else:
            st.info("AGUARDAR")
        st.metric("Probabilidade estimada", f"{probability*100:.1f}%")
        st.write(f"Preço: ${engine.last_price:.5f}")
        st.write(f"RSI: {features['rsi']:.1f}")
        st.write(f"Tendência EMA proxy: {features['trend']*100:.3f}%")
        st.write("O botão 'ABRIR SINAL AGORA' cria apenas uma operação PAPER.")

st.subheader("Controle de risco")
r1,r2,r3 = st.columns(3)
r1.metric("P/L diário", f"${engine.daily_pnl:,.2f}")
r2.metric("Perdas consecutivas", engine.consecutive_losses)
r3.metric("Stop diário", f"${engine.stop_loss_daily:,.2f}")
st.info(engine.message)

st.subheader("Histórico")
if engine.closed:
    hist = pd.DataFrame(engine.closed)
    hist["opened_at"] = pd.to_datetime(hist["opened_at"], unit="s")
    hist["expires_at"] = pd.to_datetime(hist["expires_at"], unit="s")
    st.dataframe(hist[["id","opened_at","direction","probability","entry","exit_price","stake","result","pnl"]].sort_values("id", ascending=False), use_container_width=True)
else:
    st.write("Nenhuma operação encerrada ainda.")

# Recarrega a interface a cada segundo enquanto a sessão estiver aberta.
time.sleep(1)
st.rerun()
