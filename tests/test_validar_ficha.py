"""Pruebas del validador de la ficha. Ejecutar: python3 -m unittest discover -s tests"""
import builtins
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from collections.abc import Iterator
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import validar_ficha as vf

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


@contextlib.contextmanager
def sin_pillow() -> Iterator[None]:
    """Simula que Pillow no está instalado mientras dura el bloque."""
    real_import = builtins.__import__

    def falso_import(nombre: str, *a: Any, **k: Any) -> Any:
        if nombre == "PIL" or nombre.startswith("PIL."):
            raise ImportError(nombre)
        return real_import(nombre, *a, **k)

    builtins.__import__ = falso_import
    try:
        yield
    finally:
        builtins.__import__ = real_import


def copia_repo() -> Path:
    """Copia los .md y .png del repositorio a una carpeta temporal."""
    tmp = Path(tempfile.mkdtemp())
    for f in RAIZ.iterdir():
        if f.is_file() and (f.suffix in {".md", ".png"}):
            shutil.copy(f, tmp / f.name)
    return tmp


class RepoReal(unittest.TestCase):
    def test_ficha_actual_sin_errores(self):
        inf = vf.validar(RAIZ)
        self.assertEqual(inf.errores, [], inf.errores)

    def test_campos_extraidos(self):
        md = (RAIZ / "ficha-play.md").read_text(encoding="utf-8")
        sec = vf.extraer_secciones(md)
        es = vf.extraer_campos(sec["es-ES"], vf.ETIQUETAS["es-ES"])
        self.assertEqual(es["nombre"], "OsoGo: papel y lápiz")
        self.assertTrue(es["completa"].startswith("OsoGo es el juego"))
        self.assertTrue(es["completa"].endswith("se queda en tu móvil."))
        en = vf.extraer_campos(sec["en-US"], vf.ETIQUETAS["en-US"])
        self.assertEqual(en["nombre"], "OsoGo: Pencil & Paper")
        self.assertTrue(en["completa"].endswith("stays on your phone."))


class ConCopia(unittest.TestCase):
    """Base: cada prueba trabaja sobre una copia temporal del repositorio."""

    def setUp(self) -> None:
        self.dir = copia_repo()

    def tearDown(self) -> None:
        shutil.rmtree(self.dir)

    def _cambiar(self, viejo: str, nuevo: str, fichero: str = "ficha-play.md") -> None:
        """Sustituye la primera aparición de «viejo» (que debe existir) en un fichero de la copia."""
        p = self.dir / fichero
        s = p.read_text(encoding="utf-8")
        self.assertIn(viejo, s)
        p.write_text(s.replace(viejo, nuevo, 1), encoding="utf-8")


class Textos(ConCopia):

    def test_nombre_largo_es_error(self):
        self._cambiar("OsoGo: papel y lápiz", "OsoGo: papel y lápiz de toda la vida")
        self.assertTrue(any("Nombre" in e and "límite 30" in e for e in vf.validar(self.dir).errores))

    def test_corta_larga_es_error(self):
        self._cambiar("sin conexión.\n**Descripción completa", "sin conexión" + "x" * 20 + ".\n**Descripción completa")
        self.assertTrue(any("Descripción corta" in e for e in vf.validar(self.dir).errores))

    def test_completa_larga_es_error(self):
        self._cambiar("se queda en tu móvil.", "se queda en tu móvil." + "a" * 4000)
        self.assertTrue(any("Descripción completa" in e for e in vf.validar(self.dir).errores))

    def test_palabra_promocional_en_nombre_es_aviso(self):
        self._cambiar("OsoGo: papel y lápiz", "OsoGo gratis")
        inf = vf.validar(self.dir)
        self.assertEqual(inf.errores, [])
        self.assertTrue(any("gratis" in a for a in inf.avisos))

    def test_emoji_es_aviso(self):
        self._cambiar("OsoGo: papel y lápiz", "OsoGo \U0001F43B")
        self.assertTrue(any("emojis" in a for a in vf.validar(self.dir).avisos))

    def test_simbolo_en_corta_es_aviso(self):
        self._cambiar("El clásico OSO", "\u2605 El clásico OSO")
        self.assertTrue(any("Descripción corta" in a and "\u2605" in a for a in vf.validar(self.dir).avisos))

    def test_puntuacion_repetida_es_aviso(self):
        self._cambiar("sin conexión.\n**Descripción completa", "sin conexión!!\n**Descripción completa")
        self.assertTrue(any("repite signos" in a for a in vf.validar(self.dir).avisos))

    def test_mayusculas_en_corta_es_aviso(self):
        self._cambiar("El clásico OSO de libreta", "El MEJOR OSO de libreta")
        avisos = [a for a in vf.validar(self.dir).avisos if "mayúsculas" in a]
        self.assertEqual(len(avisos), 1, avisos)
        self.assertIn(": MEJOR", avisos[0])  # OSO es el nombre del juego: no cuenta

    def test_nombre_en_mayusculas_es_aviso(self):
        self._cambiar("OsoGo: papel y lápiz", "OSOGO: PAPEL Y LÁPIZ")
        self.assertTrue(any("Nombre" in a and "OSOGO, PAPEL, LÁPIZ" in a for a in vf.validar(self.dir).avisos))

    def test_repo_sin_avisos_de_estilo(self):
        avisos = vf.validar(RAIZ).avisos
        self.assertFalse([a for a in avisos if a.startswith("[")], avisos)

    def test_falta_idioma_es_error(self):
        self._cambiar("## en-US", "## fr-FR")
        self.assertTrue(any("en-US" in e for e in vf.validar(self.dir).errores))


class Ficheros(ConCopia):
    def test_crlf_y_bom_dan_el_mismo_resultado(self):
        antes = vf.validar(self.dir)
        for nombre in ("ficha-play.md", "respuestas-play-console.md"):
            p = self.dir / nombre
            p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes().replace(b"\n", b"\r\n"))
        despues = vf.validar(self.dir)
        self.assertEqual((despues.ok, despues.avisos, despues.errores), (antes.ok, antes.avisos, antes.errores))

    def test_falta_ficha(self):
        (self.dir / "ficha-play.md").unlink()
        self.assertIn("No existe ficha-play.md", vf.validar(self.dir).errores)

    def test_falta_respuestas_es_aviso(self):
        (self.dir / "respuestas-play-console.md").unlink()
        inf = vf.validar(self.dir)
        self.assertEqual(inf.errores, [])
        self.assertTrue(any("No existe respuestas-play-console.md" in a for a in inf.avisos))

    def test_faltan_imagenes(self):
        for f in self.dir.glob("*.png"):
            f.unlink()
        errores = vf.validar(self.dir).errores
        for esperado in ("Falta icono-512.png", "Falta grafico-1024x500.png", "Hay 0 capturas; Play pide al menos 2"):
            self.assertIn(esperado, errores)


class Paridad(ConCopia):
    def _avisos_paridad(self) -> list[str]:
        return [a for a in vf.validar(self.dir).avisos if a.startswith("Paridad")]

    def test_repo_sin_avisos_de_paridad(self):
        inf = vf.validar(RAIZ)
        self.assertFalse([a for a in inf.avisos if a.startswith("Paridad")])
        self.assertTrue(any(m.startswith("Paridad") for m in inf.ok))

    def test_numero_distinto(self):
        self._cambiar("una IA con 10 niveles", "una IA con 12 niveles")
        avisos = self._avisos_paridad()
        self.assertEqual(len(avisos), 1, avisos)
        self.assertIn("solo en es-ES: 12; solo en en-US: 10", avisos[0])

    def test_vinetas_distintas(self):
        self._cambiar("• A daily gift and pencil challenges to keep you coming back.\n", "")
        self.assertTrue(any("viñetas" in a for a in self._avisos_paridad()))

    def test_afirmacion_solo_en_un_idioma(self):
        self._cambiar(" No ads.", "")
        avisos = self._avisos_paridad()
        self.assertTrue(any("sin anuncios" in a and "en-US" in a for a in avisos), avisos)

    def test_titular_distinto(self):
        self._cambiar("MAKE YOUR NOTEBOOK YOURS", "Make your notebook yours")
        self.assertTrue(any("titulares" in a for a in self._avisos_paridad()))


@unittest.skipIf(Image is None, "Pillow no instalado")
class Imagenes(ConCopia):
    def test_icono_mal_tamano(self):
        Image.new("RGBA", (500, 500)).save(self.dir / "icono-512.png")
        self.assertTrue(any("icono" in e for e in vf.validar(self.dir).errores))

    def test_icono_con_alfa_sin_aviso(self):
        Image.new("RGBA", (512, 512)).save(self.dir / "icono-512.png")
        self.assertFalse(any("icono" in a for a in vf.validar(self.dir).avisos))

    def test_grafico_con_alfa_es_error(self):
        Image.new("RGBA", (1024, 500)).save(self.dir / "grafico-1024x500.png")
        self.assertTrue(any("alfa" in e for e in vf.validar(self.dir).errores))

    def test_captura_proporcion_excesiva(self):
        Image.new("RGB", (400, 1000)).save(self.dir / "captura-03.png")
        self.assertTrue(any("proporción" in e for e in vf.validar(self.dir).errores))

    def test_una_sola_captura_es_error(self):
        (self.dir / "captura-02-partida-local.png").unlink()
        self.assertTrue(any("al menos 2" in e for e in vf.validar(self.dir).errores))

    def test_lectura_sin_pillow_coincide(self):
        with sin_pillow():
            i = vf.leer_imagen(RAIZ / "captura-01-inicio.png")
        self.assertEqual((i.ancho, i.alto, i.modo), (1080, 2160, "RGB"))

    def test_captura_jpeg_valida(self):
        Image.new("RGB", (1080, 2160)).save(self.dir / "captura-03.jpg")
        inf = vf.validar(self.dir)
        self.assertEqual(inf.errores, [])
        self.assertTrue(any("3 capturas" in m for m in inf.ok))

    def test_jpeg_sin_pillow(self):
        for nombre, opciones in (("base.jpg", {}), ("progresivo.jpg", {"progressive": True})):
            Image.new("RGB", (1080, 2160)).save(self.dir / nombre, **opciones)
            with sin_pillow():
                i = vf.leer_imagen(self.dir / nombre)
            self.assertEqual((i.ancho, i.alto, i.modo, i.formato), (1080, 2160, "RGB", "JPEG"), nombre)

    def test_paleta_con_transparencia_es_alfa(self):
        Image.new("P", (1080, 2160)).save(self.dir / "captura-03.png", transparency=0)
        self.assertTrue(any("captura-03.png" in e and "alfa" in e for e in vf.validar(self.dir).errores))
        with sin_pillow():
            self.assertEqual(vf.leer_imagen(self.dir / "captura-03.png").modo, "PA")
            self.assertTrue(any("captura-03.png" in e and "alfa" in e for e in vf.validar(self.dir).errores))

    def test_paleta_sin_transparencia_no_es_alfa(self):
        Image.new("P", (1080, 2160)).save(self.dir / "captura-03.png")
        with sin_pillow():
            self.assertEqual(vf.leer_imagen(self.dir / "captura-03.png").modo, "P")
        self.assertEqual(vf.validar(self.dir).errores, [])

    def test_icono_jpeg_es_error(self):
        Image.new("RGB", (512, 512)).save(self.dir / "icono-512.png", format="JPEG")
        self.assertTrue(any("debe ser PNG" in e for e in vf.validar(self.dir).errores))

    def test_imagen_corrupta_es_error_sin_excepcion(self):
        (self.dir / "captura-03.png").write_bytes(b"esto no es una imagen")
        (self.dir / "grafico-1024x500.png").write_bytes(vf.PNG_FIRMA + b"\0\0")  # PNG truncado
        for contexto in (contextlib.nullcontext(), sin_pillow()):
            with contexto:
                errores = vf.validar(self.dir).errores
            self.assertTrue(any("captura-03.png" in e and "no se puede leer" in e for e in errores), errores)
            self.assertTrue(any("grafico" in e and "no se puede leer" in e for e in errores), errores)


class Coherencia(ConCopia):
    RESP = "respuestas-play-console.md"

    def _avisos(self) -> list[str]:
        return [a for a in vf.validar(self.dir).avisos if a.startswith("La descripción")]

    def test_contradicciones_detectadas_en_repo(self):
        avisos = vf.validar(RAIZ).avisos
        self.assertTrue(any("Permisos contradictorios" in a for a in avisos))
        self.assertTrue(any("Público objetivo" in a for a in avisos))

    def test_afirmaciones_del_repo_coinciden(self):
        inf = vf.validar(RAIZ)
        self.assertFalse([a for a in inf.avisos if a.startswith("La descripción")])
        self.assertEqual(sum("coinciden" in m for m in inf.ok), 3)

    def test_anuncios_si_contradice(self):
        self._cambiar("| Anuncios | **No contiene anuncios**", "| Anuncios | **Sí, contiene anuncios**", self.RESP)
        avisos = self._avisos()
        self.assertEqual(len(avisos), 1, avisos)
        self.assertIn("sin anuncios", avisos[0])

    def test_compras_si_contradice(self):
        self._cambiar("permite compras digitales **No**", "permite compras digitales **Sí**", self.RESP)
        self.assertTrue(any("sin compras" in a and "«Sí»" in a for a in self._avisos()))

    def test_fila_ausente_es_aviso(self):
        self._cambiar("| Acceso a la aplicación |", "| Acceso |", self.RESP)
        self.assertTrue(any("sin cuenta" in a and "no encuentro" in a for a in self._avisos()))

    def test_sin_afirmacion_no_se_compara(self):
        self._cambiar(" Sin anuncios.", "")
        self._cambiar("| Anuncios | **No contiene anuncios**", "| Anuncios | **Sí**", self.RESP)
        self.assertFalse(any("sin anuncios" in a for a in self._avisos()))


class LineaDeOrdenes(ConCopia):
    def _main(self, *args: str) -> tuple[int, str]:
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            codigo = vf.main([str(self.dir), *args])
        return codigo, salida.getvalue()

    def test_avisos_no_fallan_por_defecto(self):
        codigo, salida = self._main()
        self.assertEqual(codigo, 0)
        self.assertIn("AVISO", salida)

    def test_estricto_falla_con_avisos(self):
        self.assertEqual(self._main("--estricto")[0], 1)

    def test_errores_fallan(self):
        (self.dir / "icono-512.png").unlink()
        self.assertEqual(self._main()[0], 1)

    def test_json(self):
        codigo, salida = self._main("--json")
        datos = json.loads(salida)
        self.assertEqual(codigo, 0)
        self.assertEqual(set(datos), {"carpeta", "ok", "avisos", "errores"})
        self.assertEqual(datos["errores"], [])
        self.assertTrue(any("Permisos contradictorios" in a for a in datos["avisos"]))

    def test_carpeta_inexistente(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            vf.main([str(self.dir / "no-existe")])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
