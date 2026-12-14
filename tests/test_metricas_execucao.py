"""Contagem por processo, retificação do histórico, relógio e reexecução."""
import importlib.machinery
import importlib.util
from pathlib import Path
from unittest.mock import patch
import queue

b = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader('teste_metricas', str(b/'robosisbajud_integrado_5func_v1.PY'))
spec = importlib.util.spec_from_loader(loader.name, loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
x = m.MetricasExecucao()
assert x.valores(99) == (0, 0, 0, None)
x.iniciar(100)
x.registrar('linha', ('1', 'Em execução'), 102)
assert x.valores(105) == (5, 0, 0, None)
x.registrar('linha', ('1', 'Concluído: sem sigilo'), 110)
x.registrar('linha', ('1', 'Concluído: sem sigilo'), 110)
x.registrar('linha', ('2', 'Erro na etapa liberar'), 120)
x.registrar('linha', ('3', 'Interrompido pelo usuário'), 125)
assert x.valores(130) == (30, 1, 1, 15)
# Falha ao gravar histórico corrige o sucesso provisório, sem duplicação.
x.registrar('linha', ('1', 'Erro ao gravar histórico após execução'), 131)
assert x.valores(132) == (32, 0, 2, 16)
x.registrar('linha', ('4', 'Concluído: peças liberadas'), 140)
x.registrar('fim', None, 150)
assert x.valores(9999) == (50, 1, 2, 50/3)
x.encerrar(9999)
assert x.fim == 150
x.iniciar(200)
assert x.valores(201) == (1, 0, 0, None)
x.registrar('linha', ('1', 'Concluído'), 210)
x.registrar('linha', ('2', 'Concluído'), 215)
assert x.valores(220) == (20, 2, 0, 10)
assert m.formatar_duracao(3661.9) == '01:01:01'
assert m.formatar_duracao(360000) == '100:00:00'
# O callback do worker apenas enfileira: sem acesso ao Tk ou às métricas.
a = object.__new__(m.AplicativoVersao11)
a.eventos_metricas = queue.SimpleQueue()
a.metricas = m.MetricasExecucao()
a.metricas.iniciar(10)
with patch.object(m.AplicativoIntegrado, 'evento') as original, patch.object(m.time, 'monotonic', return_value=15):
    a.evento('linha', ('a', 'Concluído: OK'))
    original.assert_called_once_with('linha', ('a', 'Concluído: OK'))
assert a.metricas.valores(15)[1] == 0
a.consumir_metricas()
assert a.metricas.valores(15) == (5, 1, 0, 5)
print('PASSOU: relógio monotônico, sucesso por processo, erro incluído no divisor, interrupção excluída, correção de histórico, fim congelado, reinício e callback sem Tk.')
