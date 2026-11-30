import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ----------------------------- Parámetros -----------------------------
RUTA = "../datos/prueba2.csv"
V_MAX = 0.5          # m/s: velocidad máxima plausible de un robot
GAP_FACTOR = 3.0     # hueco = GAP_FACTOR * periodo típico de muestreo
N_CALENT = 8         # muestras a descartar al inicio de cada segmento (filtro alpha=0.3)
REANCLAR = 5         # tras N rechazos seguidos se acepta la muestra (evita quedar "atorado")
ROBOTS = {
    "protegido": ("x_prot", "y_prot", "th_prot", "tab:green"),
    "atacante":  ("x_atac", "y_atac", "th_atac", "tab:red"),
    "defensor":  ("x_def",  "y_def",  "th_def",  "tab:blue"),
}

# ----------------------------- Carga y segmentación -----------------------------
raw = pd.read_csv(RUTA)
es_ctrl = (raw["estado"] == "control").to_numpy()
idx_orig = raw.index[es_ctrl].to_numpy()          # posiciones originales en el CSV
df = raw[es_ctrl].reset_index(drop=True)

t = df["t"].to_numpy(float)
t_perdido = raw.loc[~es_ctrl, "t"].to_numpy(float)
t0 = t[0]
t = t - t0

dt_tip = np.median(np.diff(t))
gap = max(GAP_FACTOR * dt_tip, 0.1)
print(f"Filas: {len(raw)} | control: {es_ctrl.sum()} | perdido: {(~es_ctrl).sum()}")
print(f"Periodo típico: {dt_tip * 1000:.1f} ms ({1 / dt_tip:.1f} Hz) | umbral de hueco: {gap * 1000:.0f} ms")

# Segmento nuevo: hubo filas 'perdido' en medio, o un hueco temporal mayor que 'gap'
nuevo = np.r_[False, (np.diff(idx_orig) > 1) | (np.diff(t) > gap)]
seg = np.cumsum(nuevo)
k = pd.Series(seg).groupby(seg).cumcount().to_numpy()   # posición dentro del segmento
print(f"Segmentos continuos: {seg.max() + 1}")


# ----------------------------- Limpieza por robot -----------------------------
def mascara_valida(x, y, th):
    ok = np.isfinite(x) & np.isfinite(y) & np.isfinite(th) & (k >= N_CALENT)
    ultimo, seg_ult, rechazos = None, None, 0
    for i in np.flatnonzero(ok):
        if seg[i] != seg_ult:                       # segmento nuevo: reiniciar referencia
            ultimo, seg_ult, rechazos = None, seg[i], 0
        if ultimo is not None:
            dt = max(t[i] - t[ultimo], 1e-9)
            if np.hypot(x[i] - x[ultimo], y[i] - y[ultimo]) / dt > V_MAX:
                rechazos += 1
                if rechazos < REANCLAR:
                    ok[i] = False
                    continue
        rechazos = 0
        ultimo = i
    return ok


XY, OK = {}, {}
for nombre, (cx, cy, cth, _) in ROBOTS.items():
    x, y, th = (df[c].to_numpy(float) for c in (cx, cy, cth))
    ok = mascara_valida(x, y, th)
    XY[nombre] = (np.where(ok, x, np.nan), np.where(ok, y, np.nan), np.where(ok, th, np.nan))
    OK[nombre] = ok
    print(f"{nombre:10s}: {ok.sum()}/{len(ok)} válidas ({100 * (1 - ok.mean()):.1f}% descartadas)")


def por_segmento(valores_x, valores_y, ax, **kw):
    """Dibuja una línea por segmento para no unir a través de las pérdidas."""
    primero = True
    for s in np.unique(seg):
        m = seg == s
        ax.plot(valores_x[m], valores_y[m], label=kw.pop("label", None) if primero else None, **kw)
        primero = False


# ----------------------------- Gráficas -----------------------------
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [2, 1]})

for nombre, (_, _, _, color) in ROBOTS.items():
    x, y, th = XY[nombre]
    por_segmento(x, y, ax, color=color, lw=1.5, alpha=0.8, label=nombre)

    v = np.flatnonzero(OK[nombre])
    if v.size == 0:
        continue
    ax.scatter(x[v[0]], y[v[0]], marker="o", s=70, color=color, edgecolor="k", zorder=5)
    ax.scatter(x[v[-1]], y[v[-1]], marker="X", s=90, color=color, edgecolor="k", zorder=5)

    s = v[:: max(len(v) // 25, 1)]
    ax.quiver(x[s], y[s], np.cos(th[s]), np.sin(th[s]), color=color,
              angles="xy", scale_units="xy", scale=8, width=0.003, alpha=0.7)

# Objetivo del defensor (punto medio), solo donde atacante y protegido son válidos
ok_obj = OK["atacante"] & OK["protegido"]
xo = np.where(ok_obj, df["x_obj"].to_numpy(float), np.nan)
yo = np.where(ok_obj, df["y_obj"].to_numpy(float), np.nan)
por_segmento(xo, yo, ax, color="gold", lw=1, ls="--", alpha=0.7, label="objetivo (punto medio)")

ax.set_title("Trayectorias (○ inicio, ✕ fin)")
ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]")
ax.set_aspect("equal", adjustable="datalim")
ax.grid(alpha=0.3); ax.legend()

# Distancias entre robots, recalculadas con datos limpios
P, A, D = XY["protegido"], XY["atacante"], XY["defensor"]
pares = [("atacante–protegido", A, P, "tab:red"),
         ("defensor–protegido", D, P, "tab:green"),
         ("defensor–atacante",  D, A, "tab:blue")]
for etiqueta, R1, R2, c in pares:
    dist = np.hypot(R1[0] - R2[0], R1[1] - R2[1])
    por_segmento(t, dist, ax2, color=c, label=etiqueta)

# Marcar los intervalos con pérdida de marcador (filas 'perdido')
for tp in t_perdido - t0:
    ax2.axvline(tp, color="gray", alpha=0.05, lw=1)

ax2.set_title("Distancias entre robots")
ax2.set_xlabel("t [s]"); ax2.set_ylabel("distancia [m]")
ax2.grid(alpha=0.3); ax2.legend()

plt.tight_layout()
plt.show()
