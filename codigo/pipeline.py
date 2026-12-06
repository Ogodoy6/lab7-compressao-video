"""Reproduz as Células 2 a 5 do notebook do Lab 7 para um trecho e salva resultados.
Uso: python3 pipeline.py <entrada> <inicio hh:mm:ss> <duracao s> <nome> <pasta_saida>
"""
import os, re, sys, json, math, time, subprocess
from fractions import Fraction
import numpy as np, pandas as pd, cv2

ENTRADA, INICIO, DURACAO, NOME, SAIDA = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
os.makedirs(SAIDA, exist_ok=True)
W, H = 352, 288
BFRAMES, BR, GOP, GOP_ADAPT = 2, 400, 12, 60
QP = {"H261": 8, "H263": 8, "H264": 28, "H265": 28}
POLITICA = {"H261": "fixo", "H263": "fixo", "H264_Base": "adaptativo", "H264_Main": "adaptativo", "H265": "adaptativo"}
CODECS, CONTROLES = list(POLITICA), ["br400", "qp"]
GOP_COD = {"H261": GOP, "H263": GOP, "H264_Base": GOP_ADAPT, "H264_Main": GOP_ADAPT, "H265": GOP_ADAPT}

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def ler_fps(arq):
    for campo in ("avg_frame_rate", "r_frame_rate"):
        s = sh(f'ffprobe -v error -select_streams v:0 -show_entries stream={campo} -of default=nw=1:nk=1 "{arq}"').stdout.strip().splitlines()[0]
        try:
            f = Fraction(s)
            if f > 0:
                return f
        except (ValueError, ZeroDivisionError):
            pass
    raise RuntimeError("fps")

fpsf = ler_fps(ENTRADA); FPS = float(fpsf); FPS_STR = f"{fpsf.numerator}/{fpsf.denominator}"
ref = f"{SAIDA}/ref_{NOME}.y4m"
r = sh(f'ffmpeg -y -v error -i "{ENTRADA}" -ss {INICIO} -map 0:v:0 -t {DURACAO} '
       f'-vf "yadif=deint=interlaced,crop=min(iw\\,ih*4/3/sar):min(ih\\,iw*sar*3/4),scale={W}:{H}:flags=lanczos,setsar=1" '
       f'-r {FPS_STR} -an -pix_fmt yuv420p "{ref}"')
assert r.returncode == 0, r.stderr

# movimento
p = subprocess.run(["ffmpeg", "-v", "error", "-i", ref, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
g = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W)
mad, fm, f95 = [], [], []
for i in range(1, len(g)):
    mad.append(np.abs(g[i].astype(np.int16) - g[i-1]).mean())
    fl = cv2.calcOpticalFlowFarneback(g[i-1], g[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
    mag = np.linalg.norm(fl, axis=2); fm.append(mag.mean()); f95.append(np.percentile(mag, 95))
mov = dict(trecho=NOME, inicio=INICIO, duracao=DURACAO, quadros=len(g), mad=float(np.mean(mad)),
           fluxo_medio=float(np.mean(fm)), fluxo_p95=float(np.mean(f95)))
pd.DataFrame({"t": np.arange(1, len(g))/FPS, "fluxo": fm, "mad": mad}).to_csv(f"{SAIDA}/movimento_serie.csv", index=False)

def montar(cod, ctrl, base):
    fam, cqp = cod.split("_")[0], (ctrl == "qp")
    if fam in ("H261", "H263"):
        rc = f"-qscale:v {QP[fam]}" if cqp else f"-b:v {BR}k"
        if fam == "H261":
            return f'-c:v h261 -g {GOP} {rc} -vstats_file "{base}.vstats"', "avi"
        return f"-c:v h263 -g {GOP} {rc}", "3gp"
    rc = "" if cqp else f"-b:v {BR}k"
    if fam == "H264":
        bp = cod.endswith("Base"); b = 0 if bp else BFRAMES
        prm = f"keyint={GOP_ADAPT}:min-keyint=1:scenecut=40:bframes={b}:b-adapt=2:ref=1"
        if cqp: prm += f":qp={QP[fam]}"
        return f'-c:v libx264 -profile:v {"baseline" if bp else "main"} -g {GOP_ADAPT} {rc} -x264-params "{prm}"', "mp4"
    prm = f"keyint={GOP_ADAPT}:min-keyint=1:scenecut=40:bframes={BFRAMES}:b-adapt=2:open-gop=0:ref=1:log-level=error"
    if cqp: prm += f":qp={QP[fam]}"
    return f'-c:v libx265 -profile:v main -g {GOP_ADAPT} {rc} -tag:v hvc1 -x265-params "{prm}"', "mp4"

def tipos(arq, cod, base):
    fr = json.loads(sh(f'ffprobe -v error -select_streams v:0 -show_entries frame=pict_type,pkt_size -of json "{arq}"').stdout)["frames"]
    tp = [f.get("pict_type", "?") for f in fr]; tm = [int(f["pkt_size"]) for f in fr]
    if cod == "H261":
        v = base + ".vstats"
        te = re.findall(r"type=\s*([IPB])", open(v).read()) if os.path.exists(v) else []
        tp = te if len(te) == len(tp) else ["I" if i % GOP == 0 else "P" for i in range(len(tm))]
    return tp, tm

def psnr(arq):
    r = sh(f'ffmpeg -v info -i "{arq}" -i "{ref}" -lavfi "psnr=stats_file={arq}.psnr.log" -f null -')
    m = re.search(r"PSNR y:\S+ u:\S+ v:\S+ average:(\S+) min:(\S+)", r.stderr)
    per = [float(x) for x in re.findall(r"psnr_y:(\S+)", open(f"{arq}.psnr.log").read())]
    return float(m.group(1)), float(m.group(2)), per

linhas, quadros, arquivos = [], {}, {}
for cod in CODECS:
    for ctrl in CONTROLES:
        base = f"{SAIDA}/{cod}_{ctrl}"; par, ext = montar(cod, ctrl, base); arq = f"{base}.{ext}"
        t0 = time.time(); r = sh(f'ffmpeg -y -v error -i "{ref}" {par} "{arq}"'); dt = time.time() - t0
        assert r.returncode == 0, (cod, ctrl, r.stderr[-300:])
        tp, tm = tipos(arq, cod, base); ps, pmin, per = psnr(arq)
        quadros[(cod, ctrl)] = (tp, tm, per); arquivos[(cod, ctrl)] = arq
        N, tot = len(tm), sum(tm)
        row = dict(trecho=NOME, codec=cod, ctrl=ctrl, N=N, kbps=tot*8/1000/(N/FPS), razao=N*W*H*1.5/tot,
                   psnr=ps, psnr_min=pmin, tempo_s=dt)
        for t in "IPB":
            idx = [i for i, x in enumerate(tp) if x == t]; s = sum(tm[i] for i in idx)
            row[f"n{t}"] = len(idx); row[f"med_{t}"] = s/len(idx)/1000 if idx else np.nan; row[f"pct_{t}"] = 100*s/tot
        row["I_extra"] = row["nI"] - math.ceil(N/GOP_COD[cod])
        linhas.append(row)
df = pd.DataFrame(linhas); df.to_csv(f"{SAIDA}/resultados.csv", index=False)
json.dump(mov, open(f"{SAIDA}/movimento.json", "w"))
json.dump({f"{c}|{k}": {"tipos": v[0], "tam": v[1], "psnr": v[2]} for (c, k), v in quadros.items()},
          open(f"{SAIDA}/quadros.json", "w"))
print(json.dumps(mov))
pd.set_option("display.width", 220)
print(df[["codec", "ctrl", "N", "kbps", "razao", "psnr", "psnr_min", "tempo_s", "nI", "nP", "nB", "med_I", "med_P", "med_B", "pct_I", "pct_B", "I_extra"]].round(2).to_string())
