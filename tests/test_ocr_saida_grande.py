"""Exercita pipes reais: JSON por palavra maior que o buffer e encerramento seguro."""
import importlib.machinery
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch
from PIL import Image

base = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader('teste_pipe_ocr', str(base/'robosisbajud_integrado_5func_v1.PY'))
spec = importlib.util.spec_from_loader(loader.name, loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
popen_real = subprocess.Popen
filhos = []

def executar(script):
    def iniciar(*args, **kwargs):
        # O teste usa Python como produtor; os pipes/communicate são os reais.
        p = popen_real([sys.executable, '-c', script], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        filhos.append(p)
        return p
    return iniciar

linha = dict(text='Decisão', left=20, top=40, width=60, height=20,
             words=[dict(text='Decisão', left=20, top=40, width=60, height=20)])
dados = [linha]*3000
payload = json.dumps(dados).encode()
assert len(payload) > 262144
imagem = Image.new('RGB', (600, 300), 'white')
produtor = "import sys,time; sys.stderr.write('x'*262144); sys.stderr.flush(); time.sleep(.12); sys.stdout.buffer.write("+repr(payload)+"); sys.stdout.flush()"
# Arquivo evita o limite de argumentos do Windows para a carga de teste.
import tempfile
with tempfile.TemporaryDirectory() as pasta:
    caminho = Path(pasta)/'dados.json'
    caminho.write_bytes(payload)
    produtor = "import sys,time; sys.stderr.write('x'*262144); sys.stderr.flush(); time.sleep(.12); sys.stdout.buffer.write(open("+repr(str(caminho))+",'rb').read()); sys.stdout.flush()"
    with patch.object(m.sys, 'platform', 'win32'), patch('subprocess.Popen', side_effect=executar(produtor)):
        linhas = m.ler_arvore_com_ocr_windows(imagem, lambda: None, tempo=5)
assert len(linhas) == 3000
assert linhas[0]['words'][0]['left'] == 10
assert filhos[-1].returncode == 0

with patch.object(m.sys, 'platform', 'win32'), patch('subprocess.Popen', side_effect=executar('import time; time.sleep(10)')):
    inicio = time.monotonic()
    try:
        m.ler_arvore_com_ocr_windows(imagem, lambda: None, tempo=.15)
    except RuntimeError as exc:
        assert 'excedeu o prazo' in str(exc)
    else:
        raise AssertionError('Prazo deve encerrar o produtor')
    assert time.monotonic()-inicio < 3
assert filhos[-1].poll() is not None

class Parada(Exception): pass
chamadas = 0
def verificar():
    global chamadas
    chamadas += 1
    if chamadas >= 3: raise Parada()
with patch.object(m.sys, 'platform', 'win32'), patch('subprocess.Popen', side_effect=executar('import time; time.sleep(10)')):
    try:
        m.ler_arvore_com_ocr_windows(imagem, verificar, tempo=5)
    except Parada: pass
    else: raise AssertionError('Parada deve ser respeitada durante a leitura')
assert filhos[-1].poll() is not None
print('PASSOU: JSON >256 KiB e stderr >256 KiB sem bloqueio, coordenadas preservadas, prazo e parada encerram o produtor.')
