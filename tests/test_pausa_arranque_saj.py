"""Pausa recebida durante a preparação SAJ não pode ser apagada pelo arranque."""
import ast,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
from controle_execucao import SinalExecucao
arvore=ast.parse((b/'robosisbajud_integrado_5func_v1.PY').read_text())
metodo=next(n for n in ast.walk(arvore) if isinstance(n,ast.FunctionDef) and n.name=='executar_interface')
s=SinalExecucao();tarefas=[('2',dict(processo='1500001-00.2026.8.26.0090'))]
app=NS(executando=False,salvar_edicao_codigo=lambda:True,opcoes_execucao=lambda:('observacao',),preparar_tarefas_interface=lambda *args:(tarefas,'assinatura'),inicio=NS(get=lambda:False),consumir_metricas=Mock(),lote_retomavel=NS(ids=['2']),registros={'2':tarefas[0][1]},parar=s,progresso={},estado=NS(set=Mock()),root=NS(iconify=Mock()),ignorar_erros_var=NS(get=lambda:True),evento=Mock())
def definir(ativo):
 s.iniciar([(i,v['processo']) for i,v in tarefas]);s.interromper('EMERGENCIA')
app.definir_executando=definir;threads=[]
ns=dict(principal=NS(validar_referencias=lambda *args:[],imagens_necessarias=lambda *args:[],messagebox=Mock()),threading=NS(Thread=lambda **kw:NS(start=lambda:threads.append(kw['target']))))
exec(compile(ast.Module(body=[metodo],type_ignores=[]),'<arranque>','exec'),ns)
with patch.dict(sys.modules,{k:NS() for k in ('pyautogui','pyperclip','cv2','pywinauto')}):ns['executar_interface'](app,True,True)
assert s.is_set() and s.motivo=='PAUSA' and len(threads)==1
print('PASSOU: pausa no intervalo do início SAJ preservada; trabalhador recebe o sinal ativo e não deve iniciar ação.')
