# -*- coding: utf-8 -*-
"""
Maqueta / borrador — Streamlit
Construcción comparada de un portafolio DOMÉSTICO (EE.UU.) y uno INTERNACIONAL,
para ejemplificar las dinámicas de planificación de portafolios internacionales
(Eun & Resnick): beneficio diversificador por baja correlación cross-border,
reducción del riesgo según número de activos, y desplazamiento de la frontera
eficiente al internacionalizar la cartera.

Deploy: repo en GitHub con app.py + requirements.txt -> Streamlit Cloud.
NOTA: es una maqueta con fines pedagógicos. Ver pestaña "Notas metodológicas".
"""

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio
from scipy.optimize import minimize

# ----------------------------------------------------------------------
# Configuración general
# ----------------------------------------------------------------------
st.set_page_config(page_title="Portafolio Doméstico vs Internacional",
                   layout="wide", page_icon="🌐")

# ----------------------------------------------------------------------
# Estilo visual inspirado en los informes de S&P Global Ratings
# (titulares serif, banda teal petróleo, paleta teal/dorado/magenta).
# Solo afecta la presentación; no cambia ningún cálculo.
# ----------------------------------------------------------------------
SP = {"teal": "#0E3A42", "teal2": "#1B6A78", "gold": "#E8A33D",
      "red": "#D6002A", "magenta": "#C2185B", "green": "#1E8449",
      "panel": "#DCE7EA"}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Lora:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
:root{
  --sp-teal:#0E3A42; --sp-teal2:#1B6A78; --sp-gold:#E8A33D;
  --sp-red:#D6002A; --sp-magenta:#C2185B; --sp-panel:#DCE7EA;
}

/* 1. Forzar color de texto negro en toda la app */
html, body, [class*="css"], p, span, div, h1, h2, h3, h4, h5, h6, li, a { 
    font-family:'Inter','Segoe UI',sans-serif; 
    color: #000000 !important; 
}

/* 2. Forzar fondo blanco en las tablas (DataFrames) */
[data-testid="stDataFrame"] > div, 
[data-testid="stDataFrame"] canvas,
[data-testid="stDataFrame"] div[data-testid="stDataFrameResizable"] {
    background-color: #FFFFFF !important;
}

.stApp{ background:#FFFFFF; }
.block-container{ padding-top:1.6rem; }
h1,h2,h3,h4{ font-family:'Lora',Georgia,serif !important; }
.stApp h2, .stApp h3{ border-bottom:2px solid var(--sp-teal); padding-bottom:5px; }
.stTabs [data-baseweb="tab-list"]{ gap:4px; border-bottom:2px solid var(--sp-teal); }
.stTabs [data-baseweb="tab"]{ font-family:'Inter'; font-weight:600; }

[data-testid="stSidebar"]{ background:#F4F7F8; border-right:1px solid #DCE7EA; }
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{ border:none !important; }

/* Banner y paneles */
/* Banner y paneles */
.sp-banner{ 
  padding:26px 30px; 
  margin-bottom:16px;
  background-image:linear-gradient(105deg,#0E3A42 62%,#5e131f 150%); 
}
.sp-banner-kicker{ 
  font-size:12px; 
  letter-spacing:2.5px; 
  font-weight:600; 
  color: #FFFFFF !important; /* Fuerza las letras a blanco */
}
.sp-banner-title{ 
  font-family:'Lora',Georgia,serif;
  font-size:34px; 
  font-weight:700; 
  margin:6px 0 2px 0; 
  border:none !important; 
  color: #FFFFFF !important; /* Fuerza las letras a blanco */
}
.sp-banner-sub{ 
  font-size:15px; 
  color: #FFFFFF !important; /* Fuerza las letras a blanco */
}
.sp-takeaways{ 
  background:var(--sp-panel); 
  border-left:5px solid var(--sp-teal);
  padding:14px 20px; 
  margin-bottom:10px; 
}
.sp-takeaways-h{ 
  font-family:'Lora',Georgia,serif;
  font-size:18px; 
  font-weight:700; 
  margin-bottom:4px; 
}
.sp-takeaways p{ 
  margin:0; 
  line-height:1.45; 
}
</style>
""", unsafe_allow_html=True)

# Código CSS para ocultar el menú de desarrollo, el footer y el icono de GitHub
hide_ui_style = """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    #GithubIcon {visibility: hidden;}
    /* Selectores adicionales para versiones modernas de Streamlit */
    div[data-testid="stToolbar"] {visibility: hidden;}
    div[data-testid="stDecoration"] {display: none;}
    </style>
"""
st.markdown(hide_ui_style, unsafe_allow_html=True)

# CSS personalizado para ocultar los elementos de la barra superior solo en móviles
hide_profile_mobile = """
    <style>
    /* Se activa solo en pantallas con un ancho máximo de 768px (móviles y tablets verticales) */
    @media (max-width: 768px) {
        /* Opción A: Ocultar completamente la barra superior (oculta menú, perfil y ahorra espacio vertical) */
        header[data-testid="stHeader"] {
            display: none !important;
        }
        
        /* Opción B: Ocultar solo los botones de desarrollo/perfil (si prefieres mantener el fondo de la barra) */
        div[data-testid="stToolbar"] {
            display: none !important;
        }
        
        #MainMenu {
            display: none !important;
        }
    }
    </style>
"""

# Inyectar el CSS en la aplicación
st.markdown(hide_profile_mobile, unsafe_allow_html=True)

# Template de Plotly con la tipografía y paleta del informe
# Template de Plotly con la tipografía en color BLANCO
_sp_tpl = go.layout.Template()
_sp_tpl.layout = go.Layout(
    # Cambia el color de los ejes, etiquetas y texto general a blanco
    font=dict(family="Inter, 'Segoe UI', sans-serif", color="#FFFFFF", size=13),
    
    # Cambia el título del gráfico a blanco
    title=dict(font=dict(family="Lora, Georgia, serif", color="#FFFFFF", size=18), x=0.01),
    
    paper_bgcolor="rgba(0,0,0,0)", 
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=[SP["teal2"], SP["gold"], SP["magenta"], SP["red"], SP["green"], SP["teal"]],
    xaxis=dict(gridcolor="#EAEDEE", zerolinecolor="#D7DDDE", linecolor="#C7CFD1"),
    yaxis=dict(gridcolor="#EAEDEE", zerolinecolor="#D7DDDE", linecolor="#C7CFD1"),
    
    # Cambia el texto del segmentador/leyenda a blanco
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#FFFFFF")), 
)
pio.templates["sp"] = _sp_tpl
pio.templates.default = "sp"
px.defaults.template = "sp"
px.defaults.color_discrete_sequence = [SP["teal2"], SP["gold"], SP["magenta"],
                                       SP["red"], SP["green"], SP["teal"]]
px.defaults.color_continuous_scale = "Teal"

TRADING_DAYS = 252

# Universos por defecto (editables en Setup). Ticker -> nombre descriptivo.
DOMESTIC_DEFAULT = {
    "SPY": "S&P 500 — large cap EE.UU.",
    "IWM": "Russell 2000 — small cap EE.UU.",
    "AGG": "Bonos agregados EE.UU.",
    "VNQ": "REITs EE.UU. (inmobiliario)",
}
INTERNATIONAL_EXTRA_DEFAULT = {
    "EWJ": "Japón (renta variable)",
    "EWY": "Corea del Sur (renta variable)",
    "EWT": "Taiwán (renta variable)",
    "EWG": "Alemania (renta variable)",
    "EWU": "Reino Unido (renta variable)",
    "EWQ": "Francia (renta variable)",
    "EWL": "Suiza (renta variable)",
    "EWN": "Países Bajos (renta variable)",
    "EWA": "Australia (renta variable)",
    "EWC": "Canadá (renta variable)",
    "EWS": "Singapur (renta variable)",
    "ECH": "Chile (renta variable, único emergente)",
    "BNDX": "Bonos internacionales (desarrollo ex-EE.UU.)",
    "EMB": "Bonos emergentes en USD (renta fija)",
    "GLD": "Oro (diversificador global)",
}
NAMES = {**DOMESTIC_DEFAULT, **INTERNATIONAL_EXTRA_DEFAULT}


# ----------------------------------------------------------------------
# Datos
# ----------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_prices(tickers, start, end):
    """Descarga precios ajustados de cierre. Devuelve DataFrame (col = ticker)."""
    if isinstance(tickers, str):
        tickers = [tickers]
    data = yf.download(tickers, start=start, end=end,
                       auto_adjust=True, progress=False)
    if data is None or len(data) == 0:
        return pd.DataFrame()
    if isinstance(data.columns, pd.MultiIndex):
        close = data["Close"]
    else:
        close = data[["Close"]].rename(columns={"Close": tickers[0]})
    return close.dropna(how="all")


def log_returns(prices):
    return np.log(prices / prices.shift(1))


def annualize(mean_daily, cov_daily):
    return mean_daily * TRADING_DAYS, cov_daily * TRADING_DAYS


def classify(tickers, dom):
    return ["Doméstico" if t in dom else "Internacional" for t in tickers]


# ----------------------------------------------------------------------
# Optimización
# ----------------------------------------------------------------------
def portfolio_stats(w, mu, cov, rf=0.0):
    w = np.asarray(w)
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    sharpe = (ret - rf) / vol if vol > 0 else 0.0
    return ret, vol, sharpe


def _cons_bounds(n):
    cons = ({"type": "eq", "fun": lambda w: np.sum(w) - 1},)
    bounds = tuple((0.0, 1.0) for _ in range(n))
    return cons, bounds


def min_variance(mu, cov):
    n = len(mu)
    cons, bounds = _cons_bounds(n)
    res = minimize(lambda w: w @ cov @ w, np.repeat(1 / n, n),
                   method="SLSQP", bounds=bounds, constraints=cons)
    return res.x


def max_sharpe(mu, cov, rf):
    n = len(mu)
    cons, bounds = _cons_bounds(n)
    neg = lambda w: -(w @ mu - rf) / np.sqrt(w @ cov @ w)
    res = minimize(neg, np.repeat(1 / n, n),
                   method="SLSQP", bounds=bounds, constraints=cons)
    return res.x


def max_return(mu):
    n = len(mu)
    w = np.zeros(n)
    w[int(np.argmax(mu))] = 1.0  # long-only, pesos suman 1 -> todo al mayor retorno
    return w


def efficient_frontier(mu, cov, n_points=60):
    """Frontera de mínima varianza para una grilla de retornos objetivo.
    Usa warm-start secuencial para una curva suave y bien convergida (la
    'bala' clásica de Markowitz, no una recta)."""
    n = len(mu)
    base, bounds = _cons_bounds(n)
    targets = np.linspace(mu.min(), mu.max(), n_points)
    vols, rets = [], []
    x0 = np.repeat(1 / n, n)
    for t in targets:
        cons = (base[0], {"type": "eq", "fun": lambda w, t=t: w @ mu - t})
        res = minimize(lambda w: w @ cov @ w, x0,
                       method="SLSQP", bounds=bounds, constraints=cons,
                       options={"maxiter": 1000, "ftol": 1e-10})
        if res.success:
            vols.append(float(np.sqrt(res.x @ cov @ res.x)))
            rets.append(float(t))
            x0 = res.x  # warm start -> mejor convergencia y curva suave
    return np.array(vols), np.array(rets)


def diversification_curve(returns_df, max_n=50, n_samples=300, seed=42):
    """Curva de riesgo (anualizado) vs número de activos equiponderados.
    Línea teórica:  sigma_p(n) = sqrt( var_prom/n + (1-1/n)*cov_prom ).
    El piso (n->inf) es sqrt(cov_prom) = riesgo sistemático no diversificable."""
    r = returns_df.dropna()
    cov = (r.cov() * TRADING_DAYS).values
    k = cov.shape[0]
    var_prom = np.diag(cov).mean()
    off = cov[np.triu_indices(k, 1)]
    cov_prom = off.mean() if off.size else var_prom
    ns = np.arange(1, max_n + 1)
    teo = np.sqrt(var_prom / ns + (1 - 1 / ns) * cov_prom)
    # Validación empírica: subcarteras aleatorias equiponderadas
    rng = np.random.default_rng(seed)
    emp_n, emp_v = [], []
    for n in range(1, k + 1):
        vols = []
        for _ in range(n_samples):
            idx = rng.choice(k, size=n, replace=False)
            sub = cov[np.ix_(idx, idx)]
            w = np.repeat(1 / n, n)
            vols.append(np.sqrt(w @ sub @ w))
        emp_n.append(n)
        emp_v.append(np.mean(vols))
    return ns, teo, np.array(emp_n), np.array(emp_v), float(np.sqrt(max(cov_prom, 0)))


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
st.sidebar.header("⚙️ Parámetros")
rf = st.sidebar.number_input("Tasa libre de riesgo anual (rf)",
                             0.0, 0.10, 0.04, 0.005, format="%.3f")
st.sidebar.caption("Maqueta con fines pedagógicos. Datos: Yahoo Finance (yfinance).")

st.markdown("""
<div class="sp-banner">
  <div class="sp-banner-kicker">PLANIFICACIÓN DE PORTAFOLIOS · MAQUETA ACADÉMICA</div>
  <div class="sp-banner-title">Portafolio doméstico (EE.UU.) vs internacional</div>
  <div class="sp-banner-sub">Dinámicas de diversificación internacional — Eun &amp; Resnick</div>
</div>
""", unsafe_allow_html=True)
st.markdown("""
<div class="sp-takeaways">
  <div class="sp-takeaways-h">Resumen</div>
  <p>Comparación para <b>mostrar las dinámicas de planificación de un portafolio
  internacional</b>: diversificación por baja correlación, reducción del riesgo
  según número de activos y desplazamiento de la frontera eficiente.</p>
</div>
""", unsafe_allow_html=True)

tab_setup, tab_rr, tab_corr, tab_div, tab_front, tab_notas = st.tabs(
    ["1 · Setup", "2 · Riesgo-Retorno", "3 · Correlaciones",
     "4 · Diversificación del riesgo", "5 · Frontera eficiente",
     "6 · Notas metodológicas"]
)


def period_selector():
    opts = ["1A", "2A", "3A", "5A", "10A", "Máx"]
    if hasattr(st, "segmented_control"):
        sel = st.segmented_control("Periodo de cálculo", opts, default="5A")
    else:
        sel = st.radio("Periodo de cálculo", opts, index=3, horizontal=True)
    return sel or "5A"


# ----------------------------------------------------------------------
# TAB 1 — Setup
# ----------------------------------------------------------------------
with tab_setup:
    st.subheader("Definición de los dos universos")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Portafolio doméstico (USD, economía EE.UU.)**")
        dom_tickers = st.multiselect("Activos domésticos",
                                     list(DOMESTIC_DEFAULT.keys()),
                                     default=list(DOMESTIC_DEFAULT.keys()))
    with c2:
        st.markdown("**Componente internacional (se suma al doméstico)**")
        intl_extra = st.multiselect("Activos internacionales",
                                    list(INTERNATIONAL_EXTRA_DEFAULT.keys()),
                                    default=list(INTERNATIONAL_EXTRA_DEFAULT.keys()))

    dom_tickers = list(dict.fromkeys(dom_tickers))
    intl_tickers = list(dict.fromkeys(dom_tickers + intl_extra))
    st.session_state["dom"] = dom_tickers
    st.session_state["intl"] = intl_tickers

    if not dom_tickers:
        st.warning("Selecciona al menos un activo doméstico para continuar.")
        st.stop()

    # Nombres de los activos involucrados
    st.markdown("**Activos involucrados**")
    info = pd.DataFrame(
        [{"Ticker": t, "Nombre": NAMES.get(t, t),
          "Tipo": "Doméstico" if t in dom_tickers else "Internacional"}
         for t in intl_tickers]
    )
    st.dataframe(info, hide_index=True, use_container_width=True)

    st.caption("📌 **Activos incluidos**: renta variable (por país), renta fija (bonos). "
               "Se pueden expandir con commodities (GSG, DBC), sectores adicionales "
               "(XLV, XLI, XLE), o fondos de dinero (BIL, SHV) según necesidad. "
               "Todos los datos vienen de Yahoo Finance vía yfinance.")
    period = period_selector()
    years_map = {"1A": 1, "2A": 2, "3A": 3, "5A": 5, "10A": 10, "Máx": 15}

    end = pd.Timestamp.today().normalize()
    full_start = end - pd.DateOffset(years=15)          # descarga amplia (cacheable)
    cutoff = end - pd.DateOffset(years=years_map[period])  # ventana seleccionada

    with st.spinner("Descargando precios..."):
        prices_full = get_prices(sorted(set(intl_tickers)), full_start, end)

    if prices_full.empty:
        st.error("No se pudieron descargar datos. Revisa los tickers o la conexión.")
        st.stop()

    # Robustez: descartar tickers sin datos (evita que una serie vacía rompa la app)
    prices_full = prices_full.dropna(axis=1, how="all")
    faltantes = [t for t in intl_tickers if t not in prices_full.columns]
    if faltantes:
        st.warning("Sin datos en Yahoo Finance (se omiten): " + ", ".join(faltantes))

    prices = prices_full[prices_full.index >= cutoff].dropna(how="all")
    st.session_state["prices"] = prices

    st.success(f"Ventana **{period}** — {prices.shape[0]} días hábiles · "
               f"{prices.index.min().date()} a {prices.index.max().date()} · "
               f"{prices.shape[1]} activos.")
    norm = prices / prices.iloc[0] * 100
    fig = px.line(norm, title="Precios normalizados (base 100)")
    fig.update_layout(legend_title_text="", yaxis_title="Índice (base 100)")
    st.plotly_chart(fig, use_container_width=True)


def _load():
    prices = st.session_state.get("prices")
    dom = st.session_state.get("dom")
    intl = st.session_state.get("intl")
    if prices is None:
        st.info("Ve primero a la pestaña **Setup** para cargar los datos.")
        st.stop()
    return prices, dom, intl


# ----------------------------------------------------------------------
# TAB 2 — Riesgo / Retorno individual
# ----------------------------------------------------------------------
with tab_rr:
    prices, dom, intl = _load()
    st.subheader("Riesgo–retorno por activo y línea del mercado de capitales (CML)")
    st.caption("La CML une la tasa libre de riesgo (Rf) con el portafolio tangente "
               "(máximo Sharpe) de cada mercado. Cada línea representa las oportunidades "
               "de riesgo–retorno exclusivas de ese universo: una para el mercado doméstico "
               "EE.UU., otra para el mercado internacional ex-EE.UU.")
    rets = log_returns(prices)
    mu = rets.mean() * TRADING_DAYS
    vol = rets.std() * np.sqrt(TRADING_DAYS)
    df = pd.DataFrame({"Retorno": mu, "Volatilidad": vol})
    df["Tipo"] = classify(df.index.tolist(), dom)
    df["Activo"] = df.index
    fig = px.scatter(df, x="Volatilidad", y="Retorno", color="Tipo", text="Activo",
                     title="σ vs μ por activo, con CML doméstica e internacional")
    fig.update_traces(textposition="top center", marker=dict(size=12))

    def _tangent(tickers):
        cols = [t for t in tickers if t in rets.columns]
        r = rets[cols].dropna()
        if r.shape[1] < 1:
            return None
        ms, cs = annualize(r.mean(), r.cov())
        w = max_sharpe(ms.values, cs.values, rf)
        return portfolio_stats(w, ms.values, cs.values, rf)  # (ret, vol, sharpe)

    foreign_only = [t for t in intl if t not in dom and t in rets.columns]
    xmax = float(vol.max()) * 1.15 if len(vol) else 0.30
    tan_d, tan_i = _tangent(dom), _tangent(foreign_only)

    if tan_d:
        slope = tan_d[2]  # Sharpe ratio del portafolio tangente
        # Extender la línea desde Rf (en x=0) más allá del punto tangente
        x_end = max(xmax, tan_d[1] * 1.15)
        fig.add_trace(go.Scatter(x=[0, x_end], y=[rf, rf + slope * x_end],
                                 mode="lines", name="CML doméstica",
                                 line=dict(color=SP["teal2"], dash="dash")))
        fig.add_trace(go.Scatter(x=[tan_d[1]], y=[tan_d[0]], mode="markers",
                                 name="Tangente doméstica",
                                 marker=dict(size=15, symbol="star", color=SP["teal2"])))
    if tan_i:
        slope = tan_i[2]  # Sharpe ratio del portafolio tangente
        # Extender la línea desde Rf (en x=0) más allá del punto tangente
        x_end = max(xmax, tan_i[1] * 1.15)
        fig.add_trace(go.Scatter(x=[0, x_end], y=[rf, rf + slope * x_end],
                                 mode="lines", name="CML internacional",
                                 line=dict(color=SP["gold"], dash="dash")))
        fig.add_trace(go.Scatter(x=[tan_i[1]], y=[tan_i[0]], mode="markers",
                                 name="Tangente internacional",
                                 marker=dict(size=15, symbol="star", color=SP["gold"])))
    fig.add_trace(go.Scatter(x=[0], y=[rf], mode="markers+text", text=["Rf"],
                             textposition="middle right", name="Rf",
                             marker=dict(size=11, symbol="x", color=SP["teal"])))
    fig.update_layout(xaxis_tickformat=".0%", yaxis_tickformat=".0%",
                      xaxis_range=[0, xmax])
    st.plotly_chart(fig, use_container_width=True)

    if tan_d and tan_i:
        c1, c2 = st.columns(2)
        c1.metric("Sharpe tangente — doméstico", f"{tan_d[2]:.2f}")
        c2.metric("Sharpe tangente — internacional", f"{tan_i[2]:.2f}",
                  delta=f"{tan_i[2] - tan_d[2]:+.2f}")

    st.dataframe(df[["Retorno", "Volatilidad"]].style.format("{:.2%}"),
                 use_container_width=True)


# ----------------------------------------------------------------------
# TAB 3 — Correlaciones
# ----------------------------------------------------------------------
with tab_corr:
    prices, dom, intl = _load()
    st.subheader("Correlación: el corazón del beneficio diversificador")
    st.caption("Las correlaciones intra-EE.UU. suelen ser más altas que las "
               "cross-border; ahí está la ganancia de diversificar.")
    rets = log_returns(prices)
    dom_only = [t for t in dom if t in rets.columns]
    intl_only = [t for t in intl if t in rets.columns]

    def mean_offdiag(corr):
        v = corr.values
        return v[np.triu_indices_from(v, 1)].mean() if v.shape[0] > 1 else np.nan

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Solo doméstico**")
        corr_d = rets[dom_only].corr()
        st.plotly_chart(px.imshow(corr_d, text_auto=".2f",
                                  color_continuous_scale="RdBu_r",
                                  zmin=-1, zmax=1, aspect="auto"),
                        use_container_width=True)
        st.metric("Correlación media (fuera de diagonal)", f"{mean_offdiag(corr_d):.2f}")
    with c2:
        st.markdown("**Doméstico + internacional**")
        corr_i = rets[intl_only].corr()
        st.plotly_chart(px.imshow(corr_i, text_auto=".2f",
                                  color_continuous_scale="RdBu_r",
                                  zmin=-1, zmax=1, aspect="auto"),
                        use_container_width=True)
        st.metric("Correlación media (fuera de diagonal)", f"{mean_offdiag(corr_i):.2f}")


# ----------------------------------------------------------------------
# TAB 4 — Diversificación del riesgo (réplica Eun & Resnick / Solnik)
# ----------------------------------------------------------------------
with tab_div:
    prices, dom, intl = _load()
    st.subheader("Reducción del riesgo según número de activos")
    st.caption("El riesgo de la cartera equiponderada cae al agregar activos y se "
               "estabiliza en un piso (riesgo sistemático no diversificable). Se "
               "comparan dos fuentes: **solo EE.UU.** y **solo internacional "
               "(ex-EE.UU.)** para ver "
               "dónde queda el piso límite de cada una.")
    rets = log_returns(prices)
    dom_only = [t for t in dom if t in rets.columns]
    foreign_only = [t for t in intl if t not in dom and t in rets.columns]
  

    fig = go.Figure()
    floors = []

    def add_curve(cols, label, color):
        if len(cols) < 1:
            return
        ns, teo, en, ev, floor = diversification_curve(rets[cols])
        fig.add_trace(go.Scatter(x=ns, y=teo, mode="lines",
                                 name=f"{label} (teórico)", line=dict(color=color)))
        fig.add_trace(go.Scatter(x=en, y=ev, mode="markers",
                                 name=f"{label} (empírico)",
                                 marker=dict(color=color, size=7)))
        floors.append((label, floor, color))

    add_curve(dom_only, "Solo EE.UU.", SP["teal2"])
    add_curve(foreign_only, "Internacional ex-EE.UU.", SP["gold"])
  

    for label, floor, color in floors:
        fig.add_hline(y=floor, line_dash="dot", line_color=color,
                      annotation_text=f"Piso {label} ≈ {floor:.1%}",
                      annotation_position="right")
    fig.update_layout(xaxis_title="Cantidad de activos",
                      yaxis_title="Riesgo del portafolio (volatilidad anual)",
                      yaxis_tickformat=".0%")
    st.plotly_chart(fig, use_container_width=True)

    if not foreign_only:
        st.info("Agrega activos internacionales en *Setup* para ver las tres curvas.")
    st.caption("Línea teórica: σ_p(n) = √( var_prom/n + (1−1/n)·cov_prom ); el piso "
               "es √cov_prom (riesgo sistemático). La curva **mixta** combina ambas "
               "fuentes: su piso refleja el promedio de covarianzas intra-EE.UU. "
               "(altas) y cross-border (bajas). Los puntos validan la teoría con "
               "subcarteras aleatorias equiponderadas.")


# ----------------------------------------------------------------------
# TAB 5 — Frontera eficiente (doméstico vs internacional)
# ----------------------------------------------------------------------
def render_portfolio_section(label, tickers, rets, rf, n_random=2500, seed=7):
    cols = [t for t in tickers if t in rets.columns]
    r = rets[cols].dropna()
    if r.shape[1] < 2:
        st.info(f"{label}: se necesitan al menos 2 activos.")
        return
    mu_s, cov_s = annualize(r.mean(), r.cov())
    mu, cov, names = mu_s.values, cov_s.values, mu_s.index.tolist()
    n = len(names)

    # Nube de portafolios aleatorios
    rng = np.random.default_rng(seed)
    W = rng.random((n_random, n))
    W /= W.sum(axis=1, keepdims=True)
    p_ret = W @ mu
    p_vol = np.sqrt(np.einsum("ij,jk,ik->i", W, cov, W))
    p_sh = (p_ret - rf) / p_vol

    # Portafolios destacados
    w_mv, w_ms, w_mr = min_variance(mu, cov), max_sharpe(mu, cov, rf), max_return(mu)
    s_mv = portfolio_stats(w_mv, mu, cov, rf)
    s_ms = portfolio_stats(w_ms, mu, cov, rf)
    s_mr = portfolio_stats(w_mr, mu, cov, rf)
    fv, fr = efficient_frontier(mu, cov)

    a_vol = np.sqrt(np.diag(cov))

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=p_vol, y=p_ret, mode="markers", name="Portafolios",
                             marker=dict(size=4, color=p_sh, colorscale="Teal",
                                         showscale=True, opacity=0.45,
                                         colorbar=dict(title="Sharpe")),
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=fv, y=fr, mode="lines", name="Frontera eficiente",
                             line=dict(color=SP["red"], width=3, shape="spline")))
    fig.add_trace(go.Scatter(x=a_vol, y=mu, mode="markers+text", text=names,
                             textposition="top center", name="Activos",
                             marker=dict(size=9, color="#8a9a9e", symbol="circle")))
    # Línea del mercado de capitales (Rf -> tangente)
    xmax = float(max(p_vol.max(), a_vol.max()))
    fig.add_trace(go.Scatter(x=[0, xmax], y=[rf, rf + s_ms[2] * xmax],
                             mode="lines", name="CML (Rf→tangente)",
                             line=dict(color=SP["teal"], dash="dash")))
    fig.add_trace(go.Scatter(x=[s_mv[1]], y=[s_mv[0]], mode="markers",
                             name="Mínima varianza",
                             marker=dict(size=15, symbol="diamond", color=SP["teal2"])))
    fig.add_trace(go.Scatter(x=[s_ms[1]], y=[s_ms[0]], mode="markers",
                             name="Máximo Sharpe (tangente)",
                             marker=dict(size=16, symbol="star", color=SP["gold"])))
    fig.add_trace(go.Scatter(x=[s_mr[1]], y=[s_mr[0]], mode="markers",
                             name="Máximo retorno",
                             marker=dict(size=14, symbol="triangle-up", color=SP["magenta"])))
    fig.add_hline(y=rf, line_dash="dot", line_color=SP["teal"], opacity=0.4)
    fig.update_layout(title=f"Frontera eficiente — {label}",
                      xaxis_title="Volatilidad anual", yaxis_title="Retorno anual",
                      xaxis_tickformat=".0%", yaxis_tickformat=".0%",
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, use_container_width=True)

    m1, m2, m3 = st.columns(3)
    m1.metric("Mín. varianza", f"σ {s_mv[1]:.1%}", f"Sharpe {s_mv[2]:.2f}")
    m2.metric("Máx. Sharpe", f"μ {s_ms[0]:.1%}", f"Sharpe {s_ms[2]:.2f}")
    m3.metric("Máx. retorno", f"μ {s_mr[0]:.1%}", f"Sharpe {s_mr[2]:.2f}")

    wdf = pd.DataFrame({"Mín. varianza": w_mv, "Máx. Sharpe": w_ms,
                        "Máx. retorno": w_mr}, index=names)
    wlong = wdf.reset_index().melt(id_vars="index", var_name="Portafolio",
                                   value_name="Peso")
    figw = px.bar(wlong, x="index", y="Peso", color="Portafolio", barmode="group",
                  labels={"index": "Activo"}, title="Ponderaciones por portafolio")
    figw.update_layout(yaxis_tickformat=".0%")
    st.plotly_chart(figw, use_container_width=True)
    with st.expander("Ver tabla de ponderaciones"):
        st.dataframe(wdf.style.format("{:.1%}"), use_container_width=True)
    return s_ms[2]


with tab_front:
    prices, dom, intl = _load()
    st.subheader("Frontera eficiente: el efecto de internacionalizar la cartera")
    st.caption("La nube son portafolios aleatorios (color = Sharpe); los activos "
               "individuales aparecen etiquetados. Compara las dos secciones: la "
               "cartera internacional debería ofrecer un mejor Sharpe alcanzable.")
    rets = log_returns(prices)

    st.markdown("### 🌍 Portafolio internacional")
    sh_intl = render_portfolio_section("Internacional", intl, rets, rf)

    st.divider()
    st.markdown("### 🇺🇸 Portafolio doméstico (EE.UU.)")
    sh_dom = render_portfolio_section("Doméstico", dom, rets, rf)

    if sh_intl is not None and sh_dom is not None:
        st.success(f"**Máximo Sharpe alcanzable** — Internacional {sh_intl:.2f} "
                   f"vs Doméstico {sh_dom:.2f}  "
                   f"(diferencia {sh_intl - sh_dom:+.2f}).")


# ----------------------------------------------------------------------
# TAB 6 — Notas metodológicas
# ----------------------------------------------------------------------
with tab_notas:
    st.subheader("Notas metodológicas")
    st.markdown(r"""
**Uso académico.** Esta app es una herramienta *ilustrativa* para una presentación
sobre planificación de portafolios internacionales. Su objetivo es mostrar
visualmente las dinámicas de la teoría de cartera (Markowitz) y de la
diversificación internacional (Solnik; Eun & Resnick): el beneficio de
correlaciones bajas, la reducción del riesgo con el número de activos y el
desplazamiento de la frontera eficiente. **No** es una herramienta de asesoría de
inversión ni un backtest de estrategia.

#### Procedimientos del cálculo
- **Retornos logarítmicos:** $r_t=\ln(P_t/P_{t-1})$. Son temporalmente aditivos y
  numéricamente más estables que los aritméticos.
- **Anualización:** media diaria × 252 y covarianza diaria × 252 (volatilidad × √252).
- **Optimización:** programación cuadrática vía `scipy.optimize` (SLSQP) con
  restricciones *long-only* ($w_i\ge 0$) y presupuesto pleno ($\sum w_i = 1$).
- **Frontera eficiente:** se minimiza la varianza para una grilla de retornos objetivo.
- **Curva de diversificación:** $\sigma_p^2(n)=\dfrac{\bar{\sigma}^2}{n}+\left(1-\dfrac1n\right)\bar{\sigma}_{cov}$,
  cuyo piso $\sqrt{\bar{\sigma}_{cov}}$ es el riesgo sistemático no diversificable.

#### Supuestos estadísticos y sesgos a vigilar
1. **Normalidad de los retornos.** Media-varianza asume retornos ~ normales (o
   utilidad cuadrática). En la práctica hay **colas pesadas y asimetría** →
   contrastar con **Jarque–Bera / Shapiro–Wilk**; considerar curtosis y skewness.
2. **Estacionariedad.** Los *precios* no son estacionarios; los *retornos* suelen
   serlo → test **ADF / KPSS** antes de estimar momentos.
3. **Independencia / no autocorrelación.** Markowitz asume retornos i.i.d. →
   **Ljung–Box**; la autocorrelación sesga la anualización por √252.
4. **Homocedasticidad.** La volatilidad real se agrupa (*volatility clustering*) →
   test **ARCH**; modelar con **GARCH** si se requiere precisión.
5. **Estabilidad de la matriz de covarianzas.** Con pocos datos es ruidosa y casi
   singular (*estimation risk*) → usar **shrinkage de Ledoit–Wolf** o factores.
6. **Dependencia del periodo (*sample period dependence*).** Los resultados cambian
   con la ventana; por eso la app incluye el **segmentador de periodo**: conviene
   reportar robustez en varias ventanas.
7. **Sesgo de supervivencia (*survivorship bias*).** Solo aparecen ETFs/índices que
   siguen vivos → sesga los retornos al alza.
8. **Sesgo de anticipación (*look-ahead*) y *data snooping*.** No usar información
   futura ni optimizar repetidamente sobre el mismo set hasta "encontrar" resultados.
9. **Correlaciones inestables.** Las correlaciones **suben en crisis**, justo cuando
   más se necesita diversificar; el beneficio observado *in-sample* puede no sostenerse.
10. **Riesgo cambiario no cubierto.** Los retornos internacionales medidos en USD ya
    incorporan el efecto FX; sin cobertura, el riesgo es mayor al del mercado local.
11. **Costos no modelados.** Comisiones, *spreads*, impuestos y liquidez no se incluyen.
12. **Restricciones del modelo.** *Long-only*, sin apalancamiento y pesos que suman 1;
    levantarlas cambia las soluciones.

#### Fuente de los datos
- **Yahoo Finance** mediante la librería `yfinance`.
- Precios **ajustados** (`auto_adjust=True`): incorporan dividendos y *splits*.
- Frecuencia **diaria**; ventana seleccionable en *Setup* (hasta ~15 años según
  disponibilidad de cada instrumento).
- Tasa libre de riesgo definida por el usuario en la barra lateral (parámetro, no dato).
""")
