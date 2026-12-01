"""Testes locais com imagens sintéticas; não interagem com o SAJ."""
import ast
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock, patch
from PIL import Image, ImageDraw, ImageEnhance

p = Path(__file__).resolve().parents[1] / 'robo_observacao_v12.py'
s = p.read_text(encoding='utf-8-sig')
tree = ast.parse(s)
classe = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Motor')
classe.bases = []
metodos = {'preparar_regiao_resultado', 'aguardar_consulta', 'selecionar_processo',
           'aguardar_caixa_marcada', 'caixa_resultado_visivel', 'linha_resultado_visivel'}
classe.body = [n for n in classe.body if isinstance(n, ast.FunctionDef) and n.name in metodos]
funcoes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
           and n.name in {'conferir_rodape', 'detectar_caixas_resultado'}]
Box = namedtuple('Box', 'left top width height')
sys.modules['pyscreeze'] = NS(Box=Box)
ns = {'time': time, 'TEMPO_CONSULTA': 15, 'INTERVALO_VERIFICACAO': .5,
      'normalizar_regiao': lambda r, t: r,
      'janela_saj_no_ponto': lambda r: NS(handle=10),
      'carregar_referencia': lambda chave: NS(width=21)}
exec(compile(ast.fix_missing_locations(ast.Module(body=funcoes + [classe], type_ignores=[])), '<teste>', 'exec'), ns)

ref = Image.open(p.parent / 'imagens_saj/obs_rodape.png').convert('RGB')
assert ns['conferir_rodape'](ref, ref)
assert ns['conferir_rodape'](ref, ImageEnhance.Brightness(ref).enhance(.88))
assert not ns['conferir_rodape'](ref, Image.new('RGB', ref.size, 'white'))
parcial = ref.copy()
ImageDraw.Draw(parcial).rectangle((82, 0, 89, 13), fill='white')
assert not ns['conferir_rodape'](ref, parcial)

def imagem(fundo, marcada=False):
    im = Image.new('RGB', (600, 300), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle((0, 70, 599, 95), fill=fundo)
    d.rectangle((20, 75, 33, 88), fill='white', outline=(100, 100, 100), width=2)
    if marcada:
        d.line((23, 81, 26, 85, 31, 78), fill='black', width=2)
    d.text((65, 76), '7', fill='black')
    return im

for fundo, nome in [((154, 201, 234), 'azul'), ('white', 'branco')]:
    for marcada in (False, True):
        caixas = ns['detectar_caixas_resultado'](imagem(fundo, marcada))
        assert len(caixas) == 1, caixas
        assert caixas[0][1] is marcada
        assert caixas[0][2] == nome
assert not ns['detectar_caixas_resultado'](Image.new('RGB', (600, 300), 'white'))
assert not ns['detectar_caixas_resultado'](imagem((210, 210, 210)))

def motor(fundo='azul', marcada=False):
    x = ns['Motor']()
    for nome in ('verificar', 'verificar_foco_consulta', 'log', 'etapa', 'aguardar'):
        setattr(x, nome, Mock())
    x.janela_consulta = NS(handle=10)
    x.pg = Mock()
    x.localizar = Mock(return_value=Box(100, 900, 90, 14))
    x.regiao_rodape = Mock(return_value=(0, 700, 1920, 380))
    x.caixa_resultado_visivel = Mock(return_value=(Box(300, 220, 14, 14), marcada, fundo))
    x.aguardar_caixa_marcada = Mock(return_value=True)
    return x

# Azul: um Espaço. Branco: dois com intervalo de meio segundo.
for fundo, quantidade in [('azul', 1), ('branco', 2)]:
    x = motor(fundo)
    x.selecionar_processo({})
    assert [c.args for c in x.pg.press.call_args_list] == [('space',)] * quantidade
    x.pg.click.assert_not_called()
    assert [c.args for c in x.aguardar.call_args_list] == [(.5,)] * quantidade

# Se já está marcada, não alterna sua seleção.
x = motor(marcada=True)
x.selecionar_processo({})
x.pg.press.assert_not_called()
x.pg.click.assert_not_called()

# Teclado não marcou: tenta o centro da mesma caixa, uma única vez.
x = motor('branco')
x.aguardar_caixa_marcada.side_effect = [False, True]
x.selecionar_processo({})
x.pg.click.assert_called_once_with(307, 227)
assert x.pg.press.call_count == 2

# Se a caixa desapareceu, não tenta um clique em coordenadas antigas.
x = motor()
x.aguardar_caixa_marcada.return_value = False
x.caixa_resultado_visivel.side_effect = [(Box(300, 220, 14, 14), False, 'azul'), (None, None, None)]
try:
    x.selecionar_processo({})
except RuntimeError:
    pass
else:
    raise AssertionError('Deve bloquear clique sem caixa reconhecida')
x.pg.click.assert_not_called()

# Persistência desmarcada após o mouse: informa falha, não repete cliques.
x = motor()
x.aguardar_caixa_marcada.return_value = False
try:
    x.selecionar_processo({})
except RuntimeError as exc:
    assert 'não foram acionados' in str(exc)
else:
    raise AssertionError('Não deve prosseguir com caixa desmarcada')
x.pg.click.assert_called_once()

# Rodapé sozinho continua insuficiente para selecionar/editar.
x = motor()
x.linha_resultado_visivel = Mock(return_value=None)
clock = [0.]
x.aguardar.side_effect = lambda n: clock.__setitem__(0, clock[0] + n)
with patch.object(time, 'monotonic', side_effect=lambda: clock[0]):
    assert not x.aguardar_consulta()
x.pg.press.assert_not_called()
x.pg.click.assert_not_called()

# Confirmação real: espera transição para marcada na mesma posição.
x = motor()
x.aguardar_caixa_marcada = ns['Motor'].aguardar_caixa_marcada.__get__(x)
x.caixa_resultado_visivel.side_effect = [
    (None, None, None),
    (Box(300, 220, 14, 14), False, 'azul'),
    (Box(300, 220, 14, 14), True, 'azul'),
]
clock = [0.]
x.aguardar.side_effect = lambda n: clock.__setitem__(0, clock[0] + n)
with patch.object(time, 'monotonic', side_effect=lambda: clock[0]):
    assert x.aguardar_caixa_marcada(Box(300, 220, 14, 14))

# Coordenadas retornadas respeitam a origem da região capturada.
x = motor()
x.caixa_resultado_visivel = ns['Motor'].caixa_resultado_visivel.__get__(x)
x.area_linha_resultado = (278, 168, 600, 300)
x.pg.screenshot.return_value = imagem((154, 201, 234))
caixa, estado, fundo = x.caixa_resultado_visivel()
assert caixa.left == 298 and caixa.top == 243 and estado is False and fundo == 'azul'

for f in p.parent.iterdir():
    if f.suffix.lower() == '.py':
        compile(f.read_text(encoding='utf-8-sig'), str(f), 'exec')
print('PASSOU: caixa branca/azul marcada/desmarcada, fundo cinza rejeitado, 1/2 Espaços, intervalo 0,5 s, clique de recuperação, bloqueio sem confirmação e rodapé sem linha.')
