"""Verifica orçamento de pausas e capturas compartilhadas sem acessar o SAJ."""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
import cv2
import numpy as np
from PIL import Image, ImageDraw

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta8', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
Box = namedtuple('Box', 'left top width height')
class NaoEncontrado(Exception): pass

def referencia(marcada):
    im = Image.new('RGB', (70, 22), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle((2, 3, 15, 16), outline='black', fill=(0, 120, 215) if marcada else 'white')
    if marcada: d.line((4, 9, 7, 13, 13, 5), fill='white', width=2)
    d.text((19, 4), 'Sigilo', fill='black')
    return im
refs = {'sigilo_marcado': referencia(True), 'sigilo_desmarcado': referencia(False)}
refs['salvar'] = Image.new('RGB', (45, 20), (210, 210, 210))
ImageDraw.Draw(refs['salvar']).text((2, 2), 'Salvar', fill='black')

def tela(estado, salvando=False):
    im = Image.new('RGB', (200, 110), 'white')
    if estado is not None:
        im.paste(refs['sigilo_marcado' if estado else 'sigilo_desmarcado'], (15, 15))
    ImageDraw.Draw(im).text((13, 64), 'PROTOCOLO-TESTE', fill='black')
    if salvando: im.paste(refs['salvar'], (140, 15))
    return im

def localizar(ref, captura, **kw):
    a = np.asarray(captura.convert('RGB'))
    b = np.asarray(ref.convert('RGB'))
    res = cv2.matchTemplate(a, b, cv2.TM_CCOEFF_NORMED)
    _, maximo, _, ponto = cv2.minMaxLoc(res)
    if maximo < .95: return []
    return [Box(ponto[0], ponto[1], ref.width, ref.height)]

def motor(estado=False):
    x = object.__new__(m.Motor)
    for nome in ('contexto', 'verificar', 'log'):
        setattr(x, nome, Mock())
    x.ref = lambda chave: refs[chave]
    areas = {'sigilo_marcado': (10, 10, 100, 35), 'sigilo_desmarcado': (10, 10, 100, 35),
             'salvar': (135, 10, 60, 30), 'protocolo': (10, 60, 125, 24)}
    x.area = lambda chave, margem=0: areas[chave]
    x.pg = Mock()
    x.pg.ImageNotFoundException = NaoEncontrado
    x.pg.locateAll.side_effect = localizar
    x.pg.screenshot.return_value = tela(estado)
    clock = [0.]
    x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0] + n))
    return x, clock

with patch.dict(sys.modules, pyscreeze=NS(Box=Box, ImageNotFoundException=NaoEncontrado)):
    for estado in (True, False):
        x, clock = motor(estado)
        with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
            resultado = x.esperar_dados()
        assert resultado[0] is estado
        # Uma captura por amostra serve à caixa e ao protocolo.
        assert x.pg.screenshot.call_count == 2
        assert clock[0] < .5
    x, clock = motor(None)
    with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
        assert x.esperar_dados() == (None, None, None)
    assert clock[0] <= .500001

    # Salvar tem pausa .25; se o SAJ demora, aguarda sem repetir o clique.
    x, clock = motor(False)
    protocolo = x.protocolo(tela(False))
    x.clicar = Mock()
    x.aguardar_saj_apos_salvar = Mock()  # Espera nativa coberta no teste Beta 14.
    x.pg.screenshot.side_effect = [tela(False, True)] * 4 + [tela(False), tela(False)]
    with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
        x.salvar(protocolo)
    x.clicar.assert_called_once_with('salvar', pausa=.25)
    x.aguardar_saj_apos_salvar.assert_called_once_with()
    assert x.pg.screenshot.call_count == 6
    assert all(c.args[0] <= .02 for c in x.aguardar.call_args_list)

    # Referências são abertas uma vez por execução, não a cada petição.
    with TemporaryDirectory() as temp:
        refs['sigilo_marcado'].save(Path(temp) / 'sigilo_marcado.png')
        x = object.__new__(m.Motor)
        with patch.object(m, 'IMAGENS', Path(temp)):
            assert x.ref('sigilo_marcado') is x.ref('sigilo_marcado')

assert m.TEMPO_CONFERENCIA == .5 and m.PAUSA_CLIQUE == .25
compile(p.read_text(), str(p), 'exec')
print('PASSOU: conferência marcada/desmarcada com duas capturas compartilhadas, desconhecida limitada a 0,5 s, Salvar com pausa 0,25 s sem repetição, espera pela resposta do SAJ e cache de referências.')
