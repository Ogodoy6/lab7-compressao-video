# Laboratório 7: Análise de compressão de vídeo (quadros I, P e B)

UFABC · ESIF001 Codificação de Sinais Multimídia · Profs. Mário Minami e Celso Kurashima

Relatório em HTML: abra `index.html` ou a página do GitHub Pages deste repositório.

Comparação de H.261, H.263, H.264 (Baseline e Main) e H.265 em três trechos de vídeo gravados pelo grupo
(movimento lento, médio e rápido), com extração dos quadros I, P e B pelo FFmpeg, PSNR, razão de compressão,
análise visual ampliada e vídeos de comparação.

## Conteúdo

| Pasta / arquivo | O que tem |
|---|---|
| `index.html` | Relatório completo, com as respostas às 7 perguntas |
| `notebooks/lab7_roteiro_completo.ipynb` | Notebook do roteiro com Passos 1 a 4, experimento com três trechos e correções de `-ss` e proporção |
| `notebooks/colab_v1_laboratorio_executado.ipynb` | Execução original do V1 no Colab |
| `notebooks/colab_v2_corredor_executado.ipynb` | Execução original do V2 no Colab |
| `codigo/pipeline.py` | Reproduz as Células 2 a 5 para um trecho |
| `codigo/figuras.py`, `codigo/visual.py` | Geram as figuras e os vídeos |
| `dados/` | Resultados (CSV/JSON): tipo, tamanho e PSNR de cada quadro |
| `figuras/`, `videos/` | Figuras e vídeos do relatório |

## Como reproduzir

Requisitos: FFmpeg com h261, h263, libx264 e libx265; Python 3 com numpy, pandas, opencv-python e matplotlib.

```bash
python3 codigo/pipeline.py 00050.MTS 00:00:01 4 lento out_lento
python3 codigo/pipeline.py 00050.MTS 00:00:35 4 rapido out_rapido
```

Os vídeos originais não estão no repositório por causa do tamanho.
