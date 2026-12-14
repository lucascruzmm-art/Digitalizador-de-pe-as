"""Sem pendência/sigilo/liberação é sucesso; esperar apenas indisponibilidade real."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('sem_trabalho',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
assert not hasattr(m.MotorIntegrado,'aguardar_autos_prontos'),'A barreira obrigatória da 1.3.23 foi removida'
for caso in ('pronto','modal_fechando','pagina_desabilitada','arvore_tardia','handle_transitorio','timeout','outro_programa','parada'):
 clock=[0.];x=object.__new__(m.MotorIntegrado);x.autos_hwnd=3
 def verificar():
  if caso=='parada' and clock[0]>=.4:raise m.principal.ParadaSolicitada('parar')
 x.verificar=Mock(side_effect=verificar);x.log=Mock()
 x.aguardar=Mock(side_effect=lambda t:clock.__setitem__(0,clock[0]+t))
 x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=AssertionError('Não reler CNJ já confirmado'))
 x.reconhecer_autos_na_tela=Mock(side_effect=AssertionError('Não exigir OCR novamente'))
 def ativo():return 99 if caso=='outro_programa' else 9 if caso in ('modal_fechando','parada') and clock[0]<2 else 1
 def ret(h):
  if caso=='handle_transitorio' and clock[0]<.6:raise OSError('recriação')
  return (0,90,1366,720) if h==3 else (0,280,228,494)
 gui=NS(IsWindow=lambda h:True,GetForegroundWindow=ativo,GetAncestor=lambda h,f:h if h in (9,99) else 1,
   IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:not (caso=='pagina_desabilitada' and h in (1,3) and clock[0]<2),
   GetWindowRect=ret,GetClassName=lambda h:'TVirtualStringTree',
   EnumChildWindows=lambda h,cb,e:None if caso=='timeout' or (caso=='arvore_tardia' and clock[0]<3) else cb(20,e),
   IsChild=lambda p,c:False)
 pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
 with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
  try:achado=x.identificar_arvore_superior()
  except m.principal.ParadaSolicitada:assert caso=='parada'
  except RuntimeError as exc:
   assert caso in ('timeout','outro_programa'),(caso,str(exc))
   if caso=='timeout':assert clock[0]>=15 and x._arvore_pendente
   else:assert clock[0]==0
  else:
   assert caso not in ('timeout','outro_programa','parada')
   assert achado==(20,(0,280,228,494))
   if caso=='pronto':assert clock[0]==0;x.aguardar.assert_not_called()
   elif caso=='arvore_tardia':assert clock[0]>=3
   elif caso!='handle_transitorio':assert clock[0]>=2
  x.reconhecer_autos_pelo_cabecalho.assert_not_called();x.reconhecer_autos_na_tela.assert_not_called()
# Motor real em duas linhas sem nada para fazer: consulta Tab, resumo e Limpar.
x=object.__new__(m.MotorIntegrado);x.parar=threading.Event();clock=[0.];eventos=[];x.fase='teste'
x.evento=lambda tipo,dados:eventos.append((tipo,dados));x.verificar=x.log=x.etapa=Mock()
x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
x.pg=NS(write=Mock(),hotkey=Mock(),click=Mock(),screenshot=Mock(side_effect=AssertionError('Sem nova barreira de pixels')))
x.preparar_tela=x.clicar_campo_processo=x.tecla=Mock()
x.conferir_pendencia=Mock(return_value=False);x.pendencias_vistas=0
x.preparar_autos_do_processo=Mock(side_effect=lambda reg:x.carregar_processo(reg))
x.arrastar_documentos_ate_fim=Mock(return_value=(0,280,228,494))
x.localizar_grupo_sigilo=Mock(return_value=None)
x.preparar_foco_arvore=Mock();x.selecionar_todas=Mock(return_value=None)
x.retirar_sigilo_peticoes=Mock(side_effect=AssertionError('Não abrir Cadastro sem sigilo'))
x.tratar_sigilo=Mock(side_effect=AssertionError('Não buscar cadeado sem decisão sigilosa'))
x.limpar_para_proximo=Mock();x.clicar=Mock()
acoes=('transicao','peticoes','sigilo','liberacao')
tarefas=[(str(i),dict(processo=f'150000{i}-00.2026.8.26.0090',linha=i+1,erro='',status='',codigo='')) for i in (1,2)]
with patch.object(m.principal,'gravar_historico'),patch.object(m,'validar_calibracao_peticoes'),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
 x.executar(tarefas,acoes,False)
resultados=[dados[1] for tipo,dados in eventos if tipo=='linha' and dados[1].startswith('Concluído')]
assert len(resultados)==2,resultados
assert all(t == 'Concluído: Não havia pendência de transição de fila | sem petições sigilosas | sem decisão sigilosa | sem peças aguardando liberação' for t in resultados),resultados
assert x.limpar_para_proximo.call_count==2
x.clicar.assert_not_called();x.pg.hotkey.assert_not_called();x.pg.screenshot.assert_not_called()
assert not any(tipo=='linha' and dados[1].startswith('Erro') for tipo,dados in eventos)
metricas=m.MetricasExecucao();metricas.iniciar(0)
for tipo,dados in eventos:metricas.registrar(tipo,dados,clock[0])
assert metricas.valores(clock[0])[1:3]==(2,0)
print('PASSOU: árvore pronta sem espera/leitura de CNJ/pixels; indisponibilidade transitória aguardada; dois processos sem pendências/sigilo/liberação concluídos com sucesso, Limpar e próximo, sem liberar/cadeado/Cadastro.')
