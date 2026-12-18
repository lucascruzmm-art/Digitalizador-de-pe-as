import hashlib,unittest
from pathlib import Path
from PIL import Image
class Icone(unittest.TestCase):
 def test_png_original_preservado(self):
  p=Path(__file__).resolve().parents[1]/'recursos/robo_sisbajud.png'
  self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'f702d9fc8b11aaba976c704bc68774bc229fd54a22a0a3679fee1907b7f8a3c0')
  with Image.open(p) as im:self.assertEqual(im.size,(1254,1254));self.assertEqual(im.mode,'RGBA');self.assertEqual(im.getchannel('A').getextrema(),(0,255))
 def test_ico_sete_tamanhos_e_alpha(self):
  p=Path(__file__).resolve().parents[1]/'recursos/robo_sisbajud.ico'
  with Image.open(p) as im:
   self.assertEqual(im.ico.sizes(),{(n,n) for n in (16,24,32,48,64,128,256)})
   for size in im.ico.sizes():self.assertEqual(im.ico.getimage(size).convert('RGBA').getchannel('A').getextrema(),(0,255))
 def test_barras_separadas_do_desktop(self):
  b=Path(__file__).resolve().parents[1]/'recursos'
  self.assertNotEqual((b/'robo_sisbajud.ico').read_bytes(),(b/'robo_sisbajud_barras.ico').read_bytes())
  with Image.open(b/'robo_sisbajud_barras.ico') as im:
   self.assertEqual(im.ico.sizes(),{(n,n) for n in (16,24,32,48,64,128,256)})
   for size in im.ico.sizes():self.assertEqual(im.ico.getimage(size).convert('RGBA').getchannel('A').getextrema(),(0,255))
 def test_compilacao_preserva_tamanhos_opticos_aprovados(self):
  import tempfile,shutil,importlib.util
  b=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('gerar_icone_teste',b/'instalador/gerar_icone.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  with tempfile.TemporaryDirectory() as tmp:
   raiz=Path(tmp);(raiz/'recursos').mkdir();shutil.copytree(b/'recursos/icones_barras',raiz/'recursos/icones_barras')
   destino=m.gerar(raiz,'robo_sisbajud_barras')
   self.assertEqual(destino.read_bytes(),(b/'recursos/robo_sisbajud_barras.ico').read_bytes())
   self.assertEqual(destino.read_bytes(),(raiz/'recursos/robo_sisbajud_barras_vetorial.ico').read_bytes())
   with Image.open(destino) as ico:
    for n in m.TAMANHOS:
     with Image.open(b/'recursos/icones_barras'/f'carinha_{n}.png') as png:
      self.assertEqual(ico.ico.getimage((n,n)).convert('RGBA').tobytes(),png.convert('RGBA').tobytes())
  with Image.open(b/'recursos/robo_sisbajud_barras.png') as grande:
   for n in (16,24):
    with Image.open(b/'recursos/icones_barras'/f'carinha_{n}.png') as pequeno:
     self.assertNotEqual(pequeno.convert('RGBA').tobytes(),grande.convert('RGBA').resize((n,n),Image.Resampling.LANCZOS).tobytes())
if __name__=='__main__':unittest.main()
