"""Gera as figuras e tabelas do relatório a partir dos resultados dos três trechos."""
import json, os, subprocess
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch

OUT = "/home/claude/repo/figuras"; os.makedirs(OUT, exist_ok=True)
W, H = 352, 288
CODECS = ["H261", "H263", "H264_Base", "H264_Main", "H265"]
ROT = {"H261": "H.261", "H263": "H.263", "H264_Base": "H.264 Baseline", "H264_Main": "H.264 Main", "H265": "H.265"}
TRECHOS = ["lento", "medio", "rapido"]
NOME_T = {"lento": "Lento (V1, 0:01)", "medio": "Médio (V2, corredor)", "rapido": "Rápido (V1, 0:35)"}
COR_T = {"lento": "#A9C1EA", "medio": "#4F7FD3", "rapido": "#1B3A80"}   # um só matiz, claro -> escuro = mais movimento
COR_TIPO = {"I": "#14213D", "P": "#4F7FD3", "B": "#C9D6F0"}
INK, MUTED, GRID = "#14213D", "#5A6475", "#E3E1DA"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#B9B6AD",
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 12,
                     "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left"})

# ---------- dados ----------
def carrega(t):
    d = pd.read_csv(f"/home/claude/exp/out_{t}/resultados.csv")
    m = json.load(open(f"/home/claude/exp/out_{t}/movimento.json"))
    q = json.load(open(f"/home/claude/exp/out_{t}/quadros.json"))
    return d, m, q

dl, ml, ql = carrega("lento")
dr, mr, qr = carrega("rapido")
# V2 (médio): valores do notebook do V2 (tabelas de saída das Células 5, 6 e 9)
v2 = {  # codec: (psnr, psnr_min, kbps, razao) a 400 ; (razao_qp, kbps_qp, psnr_qp) ; (nI,nP,nB) ; (medI,medP,medB) ; (pctI,pctP,pctB) ; tempo médio
 "H261":      ((38.50, 35.26, 644.63, 56.62), (69.74, 523.32, 37.80), (11, 110, 0),  (10.10, 1.94, np.nan), (34.2, 65.8, 0.0), 0.26),
 "H263":      ((40.44, 37.72, 651.48, 56.02), (90.21, 404.57, 38.39), (11, 110, 0),  (11.29, 1.86, np.nan), (37.8, 62.2, 0.0), 0.34),
 "H264_Base": ((41.72, 37.65, 412.42, 88.49), (123.26, 296.10, 40.76), (3, 118, 0), (7.75, 1.56, np.nan),  (11.2, 88.8, 0.0), 1.05),
 "H264_Main": ((42.65, 38.65, 397.51, 91.81), (154.11, 236.82, 40.81), (3, 47, 71), (8.85, 2.83, 0.57),    (13.2, 66.4, 20.3), 1.32),
 "H265":      ((43.65, 40.63, 407.92, 89.47), (178.05, 204.98, 40.77), (3, 43, 75), (7.56, 3.49, 0.44),    (11.0, 72.9, 16.1), 1.90),
}
rows = []
for c, (a, b, n, s, pc, tm) in v2.items():
    rows.append(dict(trecho="medio", codec=c, ctrl="br400", N=121, kbps=a[2], razao=a[3], psnr=a[0], psnr_min=a[1],
                     tempo_s=tm, nI=n[0], nP=n[1], nB=n[2], med_I=s[0], med_P=s[1], med_B=s[2],
                     pct_I=pc[0], pct_P=pc[1], pct_B=pc[2], I_extra=0))
    rows.append(dict(trecho="medio", codec=c, ctrl="qp", N=121, kbps=b[1], razao=b[0], psnr=b[2], tempo_s=tm))
dm = pd.DataFrame(rows)
mm = dict(trecho="medio", inicio="00:00:01", duracao=4, quadros=121, mad=2.25, fluxo_medio=0.46, fluxo_p95=1.65)
df = pd.concat([dl, dm, dr], ignore_index=True)
mov = pd.DataFrame([ml, mm, mr]).set_index("trecho").loc[TRECHOS]
df.to_csv("/home/claude/repo/dados/resultados_tres_trechos.csv", index=False)
mov.to_csv("/home/claude/repo/dados/movimento_tres_trechos.csv")

def piv(col, ctrl):
    return df[df.ctrl == ctrl].pivot(index="codec", columns="trecho", values=col).reindex(index=CODECS, columns=TRECHOS)

def salva(fig, nome):
    fig.savefig(f"{OUT}/{nome}.png", dpi=150, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------- F1 movimento ----------
fig, axs = plt.subplots(1, 2, figsize=(10, 3.2))
for ax, col, tit, un in [(axs[0], "fluxo_medio", "Fluxo óptico médio", "px/quadro"), (axs[1], "mad", "Diferença média entre quadros (MAD)", "nível de cinza")]:
    v = mov[col]
    ax.bar(range(3), v, color=[COR_T[t] for t in TRECHOS], width=0.6)
    for i, x in enumerate(v): ax.text(i, x, f"{x:.2f}".replace(".", ","), ha="center", va="bottom", color=INK)
    ax.set_xticks(range(3), [NOME_T[t] for t in TRECHOS], fontsize=9); ax.set_title(tit); ax.set_ylabel(un)
    ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
fig.suptitle("Pelo fluxo óptico, o movimento cresce de 0,25 para 0,46 e 0,78 px/quadro", x=0.01, ha="left", fontweight="bold", color=INK)
fig.tight_layout(); salva(fig, "f1_movimento")

# ---------- F2 PSNR a 400 (dot plot) ----------
p = piv("psnr", "br400")
fig, ax = plt.subplots(figsize=(10, 3.8))
for i, c in enumerate(CODECS):
    ax.plot([p.loc[c].min(), p.loc[c].max()], [i, i], color=GRID, lw=3, zorder=1)
    for t in TRECHOS:
        ax.scatter(p.loc[c, t], i, s=90, color=COR_T[t], edgecolor="white", lw=1.5, zorder=3)
    ax.text(p.loc[c].max() + 0.25, i, (" · ".join(f"{p.loc[c, t]+1e-9:.1f}".replace(".", ",") for t in TRECHOS) + " dB"), va="center", fontsize=9, color=MUTED)
ax.set_yticks(range(5), [ROT[c] for c in CODECS]); ax.invert_yaxis(); ax.set_xlabel("PSNR médio da luminância (dB)")
ax.set_xlim(29.5, 47.5); ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
ax.legend([Line2D([], [], marker="o", ls="", color=COR_T[t], ms=9) for t in TRECHOS], [NOME_T[t] for t in TRECHOS],
          ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, fontsize=9)
ax.set_title("A 400 kbit/s, a qualidade sobe a cada geração nos três trechos (valores: lento · médio · rápido)", pad=28)
salva(fig, "f2_psnr_400")

# ---------- F3 taxa efetiva ----------
k = piv("kbps", "br400")
fig, ax = plt.subplots(figsize=(10, 3.4)); x = np.arange(5); w = 0.26
for j, t in enumerate(TRECHOS):
    ax.bar(x + (j - 1) * w, k[t], w * 0.92, color=COR_T[t], label=NOME_T[t])
ax.axhline(400, color="#A85410", lw=1.5, ls="--"); ax.text(4.45, 412, "alvo 400 kbit/s", color="#A85410", ha="right", fontsize=9)
for i, c in enumerate(CODECS): ax.text(i, k.loc[c].max() + 15, f"{k.loc[c].mean():.0f}", ha="center", fontsize=9, color=MUTED)
ax.set_xticks(x, [ROT[c] for c in CODECS]); ax.set_ylabel("taxa efetiva (kbit/s)"); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper right")
ax.set_title("H.261 e H.263 não respeitam o alvo: gastam de 1,6× a 1,7× os 400 kbit/s"); ax.set_ylim(0, 950)
salva(fig, "f3_taxa_efetiva")

# ---------- F4 razão de compressão com QP ----------
r = piv("razao", "qp")
fig, ax = plt.subplots(figsize=(10, 3.4))
for j, t in enumerate(TRECHOS):
    b = ax.bar(x + (j - 1) * w, r[t], w * 0.92, color=COR_T[t], label=NOME_T[t])
    ax.bar_label(b, labels=[f"{v:.0f}×" for v in r[t]], fontsize=8, color=MUTED, padding=2)
ax.set_xticks(x, [ROT[c] for c in CODECS]); ax.set_ylabel("razão de compressão (×)"); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper left"); ax.set_ylim(0, 205)
ax.set_title("Com QP constante, o H.265 gera arquivos de 2,6× a 3,4× menores que o H.261")
salva(fig, "f4_razao_qp")

# ---------- F5 distribuição dos bits I/P/B a 400 ----------
fig, ax = plt.subplots(figsize=(10, 3.9)); pos, lab = [], []
for i, c in enumerate(CODECS):
    for j, t in enumerate(TRECHOS):
        yy = i * 4 + j
        row = df[(df.codec == c) & (df.trecho == t) & (df.ctrl == "br400")].iloc[0]
        left = 0
        for tp in "IPB":
            v = row[f"pct_{tp}"]
            if v > 0:
                ax.barh(yy, v, left=left, color=COR_TIPO[tp], height=0.8, edgecolor="white", lw=1)
                if v >= 6: ax.text(left + v / 2, yy, f"{v:.0f}%", ha="center", va="center", fontsize=8, color="white" if tp != "B" else INK)
            left += v
        pos.append(yy); lab.append(f"{ROT[c]} · {dict(lento='lento', medio='médio', rapido='rápido')[t]}")
ax.set_yticks(pos, lab, fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("% dos bits do trecho")
ax.legend([Patch(color=COR_TIPO[t]) for t in "IPB"], ["quadros I", "quadros P", "quadros B"], ncol=3, frameon=False,
          loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=9)
ax.set_title("Com GOP fixo de 12, de 30% a 43% dos bits vão para quadros I; com GOP de até 60, de 11% a 17%", pad=26)
salva(fig, "f5_bits_por_tipo")

# ---------- F6 linha do tempo (lento e rápido) ----------
def linha_tempo(q, nome, titulo):
    fig, axs = plt.subplots(5, 1, figsize=(10, 7.5), sharex=True)
    for ax, c in zip(axs, CODECS):
        d = q[f"{c}|br400"]; tm = np.array(d["tam"]) / 1000
        ax.bar(range(len(tm)), tm, color=[COR_TIPO.get(t, "gray") for t in d["tipos"]], width=0.85)
        ax.set_ylabel("kB", fontsize=8); ax.text(0.995, 0.85, ROT[c], transform=ax.transAxes, ha="right", fontsize=9, color=INK, fontweight="bold")
        ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
    axs[0].legend([Patch(color=COR_TIPO[t]) for t in "IPB"], ["I", "P", "B"], ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9)
    axs[0].set_title(titulo, pad=22); axs[-1].set_xlabel("quadro (ordem de exibição)")
    fig.tight_layout(); salva(fig, nome)
linha_tempo(ql, "f6a_linha_tempo_lento", "Trecho lento: tamanho e tipo de cada quadro a 400 kbit/s")
linha_tempo(qr, "f6b_linha_tempo_rapido", "Trecho rápido: tamanho e tipo de cada quadro a 400 kbit/s")

# ---------- F7 PSNR quadro a quadro (pulsação) ----------
fig, axs = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True)
for ax, (q, t) in zip(axs, [(ql, "lento"), (qr, "rapido")]):
    for c, cor, lw in [("H261", "#8A94A6", 1.6), ("H265", "#1B3A80", 1.8)]:
        d = q[f"{c}|br400"]; ps = np.array(d["psnr"]); tp = d["tipos"][:len(ps)]
        ax.plot(ps, color=cor, lw=lw, label=ROT[c])
        ii = [i for i, x in enumerate(tp) if x == "I"]
        ax.scatter(ii, ps[ii], color=cor, s=28, zorder=3, marker="^")
    ax.set_ylabel("PSNR-Y (dB)"); ax.grid(color=GRID); ax.set_axisbelow(True)
    ax.text(0.005, 0.06, NOME_T[t], transform=ax.transAxes, fontsize=9, color=INK, fontweight="bold")
axs[0].legend(frameon=False, ncol=2, fontsize=9, loc="lower right")
axs[0].set_title("A qualidade do H.261 sobe a cada quadro I (triângulos) e cai até o próximo: a \"pulsação\"")
axs[-1].set_xlabel("quadro")
fig.tight_layout(); salva(fig, "f7_psnr_quadro_a_quadro")
print("figuras ok")
