# Ficha de Google Play de OsoGo

Material de trabajo para la ficha de OsoGo (`com.novajota.oso`) en Google Play. No contiene código de la app.

| Fichero | Qué es |
|---|---|
| `ficha-play.md` | Textos de la ficha (es-ES y en-US) y declaraciones |
| `respuestas-play-console.md` | Respuestas campo a campo para Play Console |
| `icono-512.png` | Icono 512×512 |
| `grafico-1024x500.png` | Gráfico de funciones |
| `captura-*.png` | Capturas de teléfono (1080×2160) |
| `scripts/validar_ficha.py` | Validador de solo lectura (límites, imágenes, coherencia) |
| `tests/` | Pruebas del validador |

## Validar antes de subir a Play Console

```bash
python3 scripts/validar_ficha.py
```

Sale con código 1 si hay errores (texto demasiado largo, imagen con medidas o formato no admitidos o ilegible). Los avisos (contradicciones entre documentos, diferencias entre es-ES y en-US, recomendaciones de Play) no bloquean, salvo con `--estricto`. Con `--json` el informe sale en JSON. Pillow es opcional: sin él, las medidas se leen de las cabeceras PNG y JPEG.

```bash
python3 scripts/validar_ficha.py --estricto   # falla también con avisos
python3 scripts/validar_ficha.py --json       # informe para otras herramientas
```

```bash
python3 -m unittest discover -s tests -v
```
