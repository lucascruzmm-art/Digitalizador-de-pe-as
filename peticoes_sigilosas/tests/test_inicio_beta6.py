"""Testes simulados de ativação e leitura dos autos. Não acessam o SAJ."""
import importlib.util
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta6', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
NUMERO = '0000001000000' + '8260000'

class Clipboard:
    text = 'conteúdo anterior'
    def paste(self): return self.text
    def copy(self, text): self.text = text

clip = Clipboard()
estado = {'campo': '0000001-00.0000', 'classe': 'TMaskEdit',
          'pid': os.getpid() + 1000, 'titulo': 'Sistema de Automação da Justiça', 'habilitado': True}
controle = NS(class_name=lambda: estado['classe'],
              rectangle=lambda: NS(left=0, top=0, right=100, bottom=20),
              window_text=lambda: estado['campo'])
focar = Mock()
desktop = lambda **kw: NS(from_point=lambda *args: controle,
                          window=lambda **kw: NS(set_focus=focar))
gui = NS(WindowFromPoint=lambda p: 11, GetAncestor=lambda h, modo: 10,
         GetWindowText=lambda h: estado['titulo'], GetWindow=lambda h, modo: 0,
         GetParent=lambda h: 0, IsWindowEnabled=lambda h: estado['habilitado'])
processo = NS(GetWindowThreadProcessId=lambda h: (1, estado['pid']))
clock = [0.]

def motor():
    x = object.__new__(m.Motor)
    x.processo = NUMERO
    x.pg = Mock()
    for nome in ('verificar', 'log', 'contexto', 'clicar_ponto', 'selecionar_campo', 'tecla'):
        setattr(x, nome, Mock())
    x.area = Mock(return_value=(0, 0, 100, 20))
    x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0] + n))
    clip.text = 'conteúdo anterior'
    return x

with patch.dict(sys.modules, pyperclip=clip, pywinauto=NS(Desktop=desktop),
                win32gui=gui, win32process=processo), \
     patch.object(time, 'monotonic', side_effect=lambda: clock[0]):
    # Lê o campo mascarado diretamente, sem clicar nem copiar.
    x = motor()
    x.conferir_autos()
    x.clicar_ponto.assert_not_called()
    x.pg.hotkey.assert_not_called()
    assert clip.paste() == 'conteúdo anterior'
    estado['campo'] = NUMERO
    x.conferir_autos()

    # Número diferente permanece bloqueado.
    estado['campo'] = '0000002-00.0000'
    try:
        x.conferir_autos()
    except RuntimeError as exc:
        assert 'diferente' in str(exc)
    else:
        raise AssertionError('Não pode aceitar outro processo')

    # Ctrl+Insert pode funcionar mesmo quando Ctrl+C não responde.
    estado['classe'] = 'CustomControl'
    x = motor()
    def atalho(*keys):
        assert keys != ('ctrl', 'a')
        if keys == ('ctrl', 'insert'):
            clip.copy('0000001-00.0000')
    x.atalho = Mock(side_effect=atalho)
    x.conferir_autos()
    assert x.atalho.call_count == 2
    assert clip.paste() == 'conteúdo anterior'

    # Sem leitura, mensagem pede somente a calibragem do campo.
    x = motor()
    x.atalho = Mock()
    try:
        x.conferir_autos()
    except RuntimeError as exc:
        assert 'Recalibre somente' in str(exc)
    else:
        raise AssertionError('Não pode ignorar campo ilegível')
    assert clip.paste() == 'conteúdo anterior'

    # Ativa somente a janela reconhecida como SAJ.
    x = motor()
    x.ativar_saj()
    focar.assert_called_once()
    for chave, valor in [('pid', os.getpid()), ('titulo', 'Outro programa'), ('habilitado', False)]:
        anterior = estado[chave]
        estado[chave] = valor
        focar.reset_mock()
        try:
            x.ativar_saj()
        except RuntimeError:
            pass
        else:
            raise AssertionError('Deve recusar janela inválida')
        focar.assert_not_called()
        estado[chave] = anterior

compile(p.read_text(), str(p), 'exec')
print('PASSOU: leitura direta de campo mascarado, número completo, processo divergente bloqueado, Ctrl+Insert alternativo, clipboard restaurado, ativação apenas do SAJ e erro claro sem leitura. Sem Ctrl+A.')
