"""Análise visual (Passos 1 a 4 do roteiro) para os trechos lento e rápido do V1."""
import json, subprocess, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT = "/home/claude/repo/figuras"; VID = "/home/claude/repo/videos"; os.makedirs(VID, exist_ok=True)
W, H = 352, 288
CODECS = ["H261", "H263", "H264_Base", "H264_Main", "H265"]
ROT = {"H261": "H.261", "H263": "H.263", "H264_Base": "H.264 Baseline", "H264_Main": "H.264 Main", "H265": "H.265"}
EXT = {"H261": "avi", "H263": "3gp", "H264_Base": "mp4", "H264_Main": "mp4", "H265": "mp4"}
REG = {"lento": (112, 48, 112, 84), "rapido": (232, 104, 112, 84)}
NOME = {"lento": "trecho lento", "rapido": "trecho rápido"}
INK = "#14213D"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 10, "axes.titlecolor": INK})

def quadro(arq, n):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-vf", f"select=eq(n\\,{n})", "-vsync", "0", "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(H, W, 3)

def psnr_y(a, b):
    w = np.array([0.299, 0.587, 0.114]); ya, yb = a.astype(float) @ w, b.astype(float) @ w
    mse = np.mean((ya - yb) ** 2); return 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)

def grade(ax, x0, y0, rw, rh, passo=8):
    for gx in range(-(x0 % passo), rw, passo): ax.axvline(gx - .5, color="yellow", lw=.4, alpha=.55)
    for gy in range(-(y0 % passo), rh, passo): ax.axhline(gy - .5, color="yellow", lw=.4, alpha=.55)

for t in ["lento", "rapido"]:
    base = f"/home/claude/exp/out_{t}"; ref = f"{base}/ref_{t}.y4m"
    q = json.load(open(f"{base}/quadros.json"))
    arq = {c: f"{base}/{c}_br400.{EXT[c]}" for c in CODECS}
    x0, y0, rw, rh = REG[t]
    n = 50   # mesmo quadro para todos os codecs
    R = quadro(ref, n); C = {c: quadro(arq[c], n) for c in CODECS}

    # Passo 1: referência x codificado, quadro inteiro
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.6))
    axs = axs.ravel(); axs[0].imshow(R); axs[0].set_title(f"Referência (quadro {n})")
    axs[0].add_patch(patches.Rectangle((x0, y0), rw, rh, fill=False, ec="#E0533A", lw=2))
    for k, c in enumerate(CODECS, 1):
        tp = q[f"{c}|br400"]["tipos"][n]; kb = q[f"{c}|br400"]["tam"][n] / 1000
        axs[k].imshow(C[c]); axs[k].set_title(f"{ROT[c]} · quadro {tp} · {kb:.2f} kB · {q[f'{c}|br400']['psnr'][n]:.1f} dB".replace(".", ","))
    for a in axs: a.axis("off")
    fig.suptitle(f"Passo 1 ({NOME[t]}): o mesmo quadro nos cinco codificadores a 400 kbit/s. Retângulo vermelho = região do Passo 2",
                 x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout(); fig.savefig(f"{OUT}/v1_passo1_{t}.png", dpi=130, facecolor="white"); plt.close(fig)

    # Passo 2: região ampliada com grade de 8x8
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.8)); axs = axs.ravel()
    axs[0].imshow(R[y0:y0+rh, x0:x0+rw], interpolation="nearest"); grade(axs[0], x0, y0, rw, rh); axs[0].set_title("Referência")
    for k, c in enumerate(CODECS, 1):
        cr = C[c][y0:y0+rh, x0:x0+rw]
        axs[k].imshow(cr, interpolation="nearest"); grade(axs[k], x0, y0, rw, rh)
        axs[k].set_title(f"{ROT[c]} · PSNR-Y da região {psnr_y(R[y0:y0+rh, x0:x0+rw], cr):.1f} dB".replace(".", ","))
    for a in axs: a.axis("off")
    fig.suptitle(f"Passo 2 ({NOME[t]}, quadro {n}): região de {rw}×{rh} px ampliada, com a grade de blocos 8×8 em amarelo",
                 x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout(); fig.savefig(f"{OUT}/v1_passo2_{t}.png", dpi=130, facecolor="white"); plt.close(fig)

    # Passo 3: I, P e B do H.264 Main (e I x P do H.261)
    tipos = q["H264_Main|br400"]["tipos"]; tam = q["H264_Main|br400"]["tam"]
    escolha = {}
    for tp in "IPB":
        idx = [i for i, x in enumerate(tipos) if x == tp and i >= 55]
        escolha[tp] = idx[0]
    tip1 = q["H261|br400"]["tipos"]; tam1 = q["H261|br400"]["tam"]
    i261 = [i for i, x in enumerate(tip1) if x == "I" and i >= 48][0]
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.8))
    for j, tp in enumerate("IPB"):
        m = escolha[tp]; a, r = quadro(arq["H264_Main"], m), quadro(ref, m)
        axs[0, j].imshow(a[y0:y0+rh, x0:x0+rw], interpolation="nearest")
        axs[0, j].set_title(f"H.264 Main · {tp} (quadro {m}) · {tam[m]/1000:.2f} kB · {q['H264_Main|br400']['psnr'][m]:.1f} dB".replace(".", ","))
    for j, m in enumerate([i261 - 1, i261, i261 + 1]):
        a, r = quadro(arq["H261"], m), quadro(ref, m)
        axs[1, j].imshow(a[y0:y0+rh, x0:x0+rw], interpolation="nearest")
        axs[1, j].set_title(f"H.261 · {tip1[m]} (quadro {m}) · {tam1[m]/1000:.2f} kB · {q['H261|br400']['psnr'][m]:.1f} dB".replace(".", ","))
    for a in axs.ravel(): a.axis("off")
    fig.suptitle(f"Passo 3 ({NOME[t]}): tipos de quadro do mesmo codec, região ampliada",
                 x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout(); fig.savefig(f"{OUT}/v1_passo3_{t}.png", dpi=130, facecolor="white"); plt.close(fig)

    # Passo 4: vídeo lado a lado (referência | H.261 | H.265), ampliado 2x, câmera lenta 0,5x
    out = f"{VID}/comparacao_{t}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", ref, "-i", arq["H261"], "-i", arq["H265"], "-filter_complex",
                    "[0:v]scale=iw*2:ih*2:flags=neighbor[a];[1:v]scale=iw*2:ih*2:flags=neighbor[b];[2:v]scale=iw*2:ih*2:flags=neighbor[c];"
                    "[a][b][c]hstack=3,setpts=2*PTS", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-an",
                    "-movflags", "+faststart", out], check=True)
    print(t, "ok", escolha, i261, os.path.getsize(out) // 1024, "KB")
