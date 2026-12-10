"""Pruebas del validador de la ficha. Ejecutar: python3 -m unittest discover -s tests"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import validar_ficha as vf  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


def copia_repo() -> Path:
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


class Textos(unittest.TestCase):
    def setUp(self):
        self.dir = copia_repo()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def _cambiar(self, viejo, nuevo):
        p = self.dir / "ficha-play.md"
        s = p.read_text(encoding="utf-8")
        self.assertIn(viejo, s)
        p.write_text(s.replace(viejo, nuevo, 1), encoding="utf-8")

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

    def test_falta_idioma_es_error(self):
        self._cambiar("## en-US", "## fr-FR")
        self.assertTrue(any("en-US" in e for e in vf.validar(self.dir).errores))


@unittest.skipIf(Image is None, "Pillow no instalado")
class Imagenes(unittest.TestCase):
    def setUp(self):
        self.dir = copia_repo()

    def tearDown(self):
        shutil.rmtree(self.dir)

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
        import builtins
        real_import = builtins.__import__

        def sin_pil(nombre, *a, **k):
            if nombre == "PIL" or nombre.startswith("PIL."):
                raise ImportError
            return real_import(nombre, *a, **k)

        builtins.__import__ = sin_pil
        try:
            i = vf.leer_imagen(RAIZ / "captura-01-inicio.png")
        finally:
            builtins.__import__ = real_import
        self.assertEqual((i.ancho, i.alto, i.modo), (1080, 2160, "RGB"))


class Coherencia(unittest.TestCase):
    def test_contradicciones_detectadas_en_repo(self):
        avisos = vf.validar(RAIZ).avisos
        self.assertTrue(any("Permisos contradictorios" in a for a in avisos))
        self.assertTrue(any("Público objetivo" in a for a in avisos))


if __name__ == "__main__":
    unittest.main()
