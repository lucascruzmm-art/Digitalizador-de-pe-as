"""Erros reais separados da anotação e recuperação limitada antes de avançar."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_ignorar',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
p=m.LoteRetomavel(['1','2','3','4'],('assinatura',),('liberacao',))
p.registrar('linha',('1','Concluído: OK'));p.registrar('linha',('2','Erro na decisão'))
p.registrar('checkpoint_acao',('2','peticoes',True));p.registrar('linha',('3','Interrompido pelo usuário'))
assert p.somente_erros(['1','2','3','4'])==['2']
assert p.pendentes(['1','2','3','4'])==['2','3','4']
p.registrar('linha',('2','Em execução'));p.registrar('linha',('2','Interrompido pelo usuário'))
assert p.somente_erros(['1','2','3','4'])==['2'] # Continua passível de retentar.
p.registrar('linha',('2','Concluído: OK'));assert not p.somente_erros(['1','2','3','4'])
p.registrar('linha',('4','Erro na etapa liberar'));assert not p.somente_erros(['1','2','3'])
# A preparação filtra somente erros, não o conteúdo editável de Resultado.
a=object.__new__(m.AplicativoVersao11);a.lote_retomavel=p;a.conferencia=('assinatura',);a.assinatura_conferencia=Mock(return_value=('assinatura',))
a.registros={iid:dict(processo=iid*20,linha=int(iid)+1,erro='',resultado='Erro escrito manualmente') for iid in ('1','2','3','4')}
tarefas,_=a.preparar_tarefas_interface(True,'erros',('liberacao',));assert [i for i,_ in tarefas]==['4']
# Verifica o motor real passando uma falha e mantendo o resultado original.
for modo in ('continua','bloqueado','manual','mouse'):
 clock=[0.];eventos=[];tentados=[];x=object.__new__(m.MotorIntegrado)
 x.evento=lambda tipo,dados:eventos.append((tipo,dados));x.parar=threading.Event();x.fase='teste'
 class MouseStop(Exception):pass
 x.pg=NS(failSafeCheck=Mock(),FailSafeException=MouseStop)
 x.ignorar_erros=True;x.autos_hwnd=3;x.tela_atual='autos';x._arvore_pendente=True;x.decisao_pendente=True
 x.observador=NS();x.conferir_pendencia=Mock(return_value=False)
 def aguardar(t):
  clock[0]+=t
  if modo=='manual' and getattr(x,'_limite_recuperacao',None) is not None and clock[0]>=6:x.parar.set()
  x.verificar()
 x.aguardar=aguardar
 x.ativar_autos=Mock()
 x.localizar_unico=Mock(return_value=None)
 def limpar(**kw):
  if modo=='mouse':raise MouseStop('mouse')
  if modo in ('bloqueado','manual'):raise RuntimeError('SAJ bloqueado por modal')
 x.limpar_para_proximo=Mock(side_effect=limpar)
 def processo(reg,acoes):
  tentados.append(reg['processo']);x.tela_atual='autos';x.autos_hwnd=3
  if reg['processo']=='2':raise RuntimeError('falha original na decisão')
  return 'Concluído: OK'
 x.processo=processo
 tarefas=[(str(i),dict(processo=str(i),erro='')) for i in (1,2,3)]
 with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.principal,'gravar_historico') as historico:
  x.executar(tarefas,('liberacao',),False)
 assert any('falha original na decisão' in str(c.args[2]) for c in historico.call_args_list)
 assert any(t=='linha' and d[0]=='2' and d[1].startswith('Erro! Ações concluídas:') for t,d in eventos)
 if modo=='continua':
  assert tentados==['1','2','3'];assert not x._arvore_pendente and not x.decisao_pendente
  x.limpar_para_proximo.assert_called_once_with(recuperar=True)
 else:
  assert tentados==['1','2']
  if modo=='bloqueado':
   assert clock[0]>=25 # 5 s iniciais + prazo de recuperação.
   assert any(t=='fase' and 'SAJ não permite seguir' in d for t,d in eventos)
   assert not any(t=='log' and 'Recuperação interrompida pelo usuário.' in d for t,d in eventos)
  else:assert not x._bloqueio_recuperacao
 assert x._limite_recuperacao is None
# Desmarcado mantém a proteção anterior sem tentar limpar uma árvore inválida.
x=object.__new__(m.MotorIntegrado);x.ignorar_erros=False;x._arvore_pendente=True;x.recuperar_ignorando_erros=Mock()
try:x.recuperar_apos_erro()
except RuntimeError:pass
else:raise AssertionError('Padrão aprovado preservado')
x.recuperar_ignorando_erros.assert_not_called()
print('PASSOU: somente erros reais, exclusão de sucessos/não iniciados, tentativa incerta preservada, falha→limpeza→próximo, bloqueio com prazo e parada manual/mouse respeitados.')

# Se a falha ocorreu antes de confirmar os autos, recupera a pesquisa do Fluxo.
x=object.__new__(m.MotorIntegrado);x.tela_atual='abrindo_autos';x.autos_hwnd=None;x.autos_iniciados=False
x.garantir_fluxo=Mock();x.observador=NS(recuperar=Mock());x.log=Mock();x.ativar_autos=Mock()
x.preparar_proximo_apos_erro()
x.garantir_fluxo.assert_called_once();x.observador.recuperar.assert_called_once();x.ativar_autos.assert_not_called()
assert x.tela_atual=='fluxo' and not x.autos_iniciados and x.autos_hwnd is None

x.tela_atual='fluxo';x.autos_hwnd=3;x.autos_iniciados=True;x.autos_rotulo_relativo=(5,10,40,10)
x.preparar_proximo_apos_erro()
assert x.autos_hwnd==3 and x.autos_iniciados and x.autos_rotulo_relativo==(5,10,40,10)
