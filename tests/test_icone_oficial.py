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
if __name__=='__main__':unittest.main()
