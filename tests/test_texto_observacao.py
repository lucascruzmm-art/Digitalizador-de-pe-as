"""Simula a edição e a leitura do campo antes de Salvar; não acessa o SAJ."""
import ast
import numpy
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock, patch
from PIL import Image

p = Path(__file__).resolve().parents[1] / 'robo_observacao_v12.py'
arvore = ast.parse(p.read_text(encoding='utf-8-sig'))
classe = next(n for n in arvore.body if isinstance(n, ast.ClassDef) and n.name == 'Motor')
classe.bases = []
metodos = {'selecionar_texto_observacao', 'ler_texto_observacao', 'conferir_texto_observacao',
           'preencher_observacao', 'processar'}
classe.body = [n for n in classe.body if isinstance(n, ast.FunctionDef) and n.name in metodos]
Box = namedtuple('Box', 'left top width height')
ns = {'time': time, 'normalizar_regiao': lambda area, tamanho: area,
      'janela_saj_no_ponto': lambda ponto: NS(handle=10)}
exec(compile(ast.fix_missing_locations(ast.Module(body=[classe], type_ignores=[])), '<teste>', 'exec'), ns)

class Clipboard:
    texto = 'conteúdo anterior'
    def paste(self): return self.texto
    def copy(self, texto): self.texto = texto


def executar(status, nativo=True, copia=None, truncar=False):
    clip = Clipboard()
    campo = {'texto': ''}
    controle = NS(class_name=lambda: 'TMemo' if nativo else 'ControlePersonalizado',
                  rectangle=lambda: NS(left=100, top=160, right=450, bottom=400),
                  window_text=lambda: campo['texto'].replace('\n', '\r\n'))
    desktop = lambda **opcoes: NS(from_point=lambda x, y: controle)
    x = ns['Motor']()
    for nome in ('verificar', 'etapa', 'log', 'consultar_processo', 'selecionar_processo',
                 'verificar_foco_consulta', 'clicar', 'aguardar_sumir', 'nova_pesquisa'):
        setattr(x, nome, Mock())
    clock = [0.]
    x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0] + n))
    x.pg = Mock()
    x.pg.size.return_value = (1920, 1080)
    x.pg.screenshot.return_value = Image.new('RGB', (9, 9), 'white')
    x.localizar = Mock(return_value=Box(100, 100, 300, 30))
    x.regiao_janela = Mock(return_value=(90, 90, 400, 350))
    def hotkey(*teclas):
        assert teclas != ('ctrl', 'a'), 'Ctrl+A não pode ser enviado'
        if teclas == ('ctrl', 'v'):
            campo['texto'] = clip.paste()[:-1] if truncar else clip.paste()
        if teclas == copia:
            clip.copy(campo['texto'])
    x.pg.hotkey.side_effect = hotkey
    erro = None
    with patch.dict(sys.modules, pyperclip=clip, pywinauto=NS(Desktop=desktop), pyscreeze=NS(Box=Box)), \
         patch.object(time, 'monotonic', side_effect=lambda: clock[0]):
        try:
            x.processar({'status': status})
        except RuntimeError as exc:
            erro = exc
    assert clip.paste() == 'conteúdo anterior', 'A área de transferência deve ser restaurada'
    return x, campo, erro

# Ctrl+C sem resposta não bloqueia leitura direta do Memo e o salvamento.
for texto in ('INTEGRAL', 'PARCIAL', 'ÍRRISÓRIO\nsegunda linha\núltima linha com acentuação'):
    x, campo, erro = executar(texto)
    assert erro is None, erro
    assert campo['texto'] == texto
    assert ('obs_salvar',) in [c.args for c in x.clicar.call_args_list]
    assert ('obs_fechar',) in [c.args for c in x.clicar.call_args_list]
    x.nova_pesquisa.assert_called_once()
    assert not any(c.args == ('ctrl', 'c') for c in x.pg.hotkey.call_args_list)

# Controle sem leitura nativa pode usar Ctrl+Insert, mesmo sem Ctrl+C.
x, campo, erro = executar('INTEGRAL', nativo=False, copia=('ctrl', 'insert'))
assert erro is None, erro
assert ('obs_salvar',) in [c.args for c in x.clicar.call_args_list]

# Texto truncado não libera Salvar/Fechar nem Nova pesquisa.
x, campo, erro = executar('INTEGRAL', truncar=True)
assert erro is not None
assert ('obs_salvar',) not in [c.args for c in x.clicar.call_args_list]
assert ('obs_fechar',) not in [c.args for c in x.clicar.call_args_list]
x.nova_pesquisa.assert_not_called()

# Sem leitura por nenhum caminho, continua bloqueando o salvamento.
x, campo, erro = executar('INTEGRAL', nativo=False)
assert erro is not None
assert ('obs_salvar',) not in [c.args for c in x.clicar.call_args_list]
print('PASSOU: leitura direta do Memo sem Ctrl+C, Status completo com acentos/múltiplas linhas, Ctrl+Insert alternativo, Salvar/Fechar/Nova pesquisa, bloqueio de texto truncado e restauração do clipboard. Sem Ctrl+A.')
