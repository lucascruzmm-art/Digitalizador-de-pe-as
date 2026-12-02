import importlib.util
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace
p=Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec=importlib.util.spec_from_file_location('beta5',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
x=object.__new__(m.Motor)
x.processo_confirmado=True
for k in ('log','aguardar','clicar_ponto','esperar_desmarcado','salvar','registrar'):setattr(x,k,Mock())
x.salvas=x.conferidas=x.nao_identificadas=0
x.contexto=Mock()
x.ancora=SimpleNamespace(left=0,top=0);x.localizar=Mock(return_value=x.ancora);x.ponto_peticao_selecionada=Mock(return_value=(100,100))
x.linha=Mock(return_value='peticao');x.protocolo=Mock(return_value='protocolo1')
x.esperar_dados=Mock(side_effect=[(True,SimpleNamespace(left=10,top=20,width=8,height=8),'protocolo1'),(False,None,'protocolo1')])
x.inventario=Mock(side_effect=AssertionError('Não deve refazer inventário'))
x.processar_item(1,'peticao')
assert x.salvas==x.conferidas==1
x.salvar.assert_called_once_with('protocolo1');x.inventario.assert_not_called();x.registrar.assert_called_once()
# Executar conta uma vez, avança uma vez por item, fecha e atualiza.
x=object.__new__(m.Motor)
x.processo_confirmado=True
for k in ('log','aguardar','ativar_saj','abrir_cadastro','inicio_lista','avancar_peticao','processar_item','clicar','contexto','tecla'):setattr(x,k,Mock())
x.inventario=Mock(return_value=['a','b']);x.linha=Mock(side_effect=['a','b']);x.protocolo=Mock(side_effect=['p1','p1','p2','p2']);x.localizar=Mock(return_value=None);x.conferidas=2;x.salvas=2;x.nao_identificadas=0
x.executar();x.inventario.assert_called_once();assert x.avancar_peticao.call_count==2;assert x.processar_item.call_count==2;x.clicar.assert_called_once_with('fechar', pausa=.25);x.tecla.assert_called_once_with('f5')
# Recusa repetir a petição se Down não avançar.
x=object.__new__(m.Motor);x.estado_linha_visual=Mock(return_value=('a',10));x.tecla=Mock();x.verificar=Mock();clock=[0.];x.aguardar=Mock(side_effect=lambda n:clock.__setitem__(0,clock[0]+n));x.aguardar_avanco_visual=Mock(side_effect=RuntimeError('Sem avanço'))
try:x.avancar_peticao()
except RuntimeError:pass
else:raise AssertionError('Deve bloquear avanço sem mudança')
compile(p.read_text(),str(p),'exec')
print('PASSOU: salvamento reconferido sem inventário; percurso de duas petições com um inventário, Fechar/F5; bloqueio de avanço sem mudança; sintaxe válida.')
