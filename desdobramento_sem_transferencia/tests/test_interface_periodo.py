"""Interface integrada; execute com ROBO_TEST_RUNTIME apontando ao runtime Windows."""

def main():
 import sys,importlib.machinery,importlib.util,tkinter as tk,tempfile,time,os,json
 from pathlib import Path
 from unittest.mock import patch
 runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 b=Path(__file__).resolve().parents[2];sys.path.insert(0,str(b))
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 loader=importlib.machinery.SourceFileLoader('visual1359',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as temp:
  os.environ['LOCALAPPDATA']=temp
  r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
  try:
   r.geometry('1366x850+0+0');r.update();a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update()
   assert not a.des_sem_periodo.get()
   a.des_data_inicial.set('01/10/2026');a.des_data_final.set('10/12/2026')
   a.des_sem_periodo_caixa.invoke();r.update();assert a.des_sem_periodo.get()
   for w in (a.des_entrada_inicial,a.des_entrada_final):assert str(w.cget('state'))=='disabled'
   a.definir_executando(True);r.update();assert str(a.des_sem_periodo_caixa.cget('state'))=='disabled'
   a.definir_executando(False);r.update()
   for w in (a.des_entrada_inicial,a.des_entrada_final):assert str(w.cget('state'))=='disabled'
   a.des_sem_periodo_caixa.invoke();r.update()
   for w in (a.des_entrada_inicial,a.des_entrada_final):assert str(w.cget('state'))=='normal'
   assert a.des_data_inicial.get()=='01/10/2026'
   a.des_sem_periodo_caixa.invoke();r.update()
   entrada=Path(temp)/'entrada.xlsx';entrada.write_bytes(b'teste');a.planilha.set(str(entrada));a.des_arquivo_conferido=str(entrada);a.pasta.set(str(Path(temp)/'resultados'))
   a.des_dados=[dict(linha=2,processo='1500001-00.2026.8.26.0090',observacao='',resultado='Pronto para consultar',estado='PENDENTE',ordens=[],pdfs=[])]
   a.des_abas=[dict(id='teste',titulo='Teste',url='https://sisbajud.cnj.jus.br/ordem-judicial')];a.des_combo['values']=['Teste'];a.des_combo.current(0)
   a.des_sem_periodo.set(False);a.des_data_inicial.set('');a.des_data_final.set('');a.des_atualizar_periodo()
   with patch.object(m.principal.messagebox,'showerror') as aviso:
    a.iniciar(True);aviso.assert_called_once();assert not a.executando
   a.des_data_inicial.set('01/10/2026');a.des_data_final.set('10/12/2026');a.des_sem_periodo.set(True);a.des_atualizar_periodo()
   a.des_renderizar();_,_,servico=a.des_backend();chamadas=[]
   def executar(*args,**kw):chamadas.append(kw);return dict(motivo='TESTE CONCLUIDO')
   with patch.object(servico,'executar_sessao',side_effect=executar):
    a.iniciar(True)
    limite=time.monotonic()+10
    while a.executando and time.monotonic()<limite:r.update();time.sleep(.05)
   assert len(chamadas)==1 and chamadas[0]['periodo']==('',''),chamadas
   cfg=json.loads((a.des_config_dir/'preferencias.json').read_text());assert cfg['sem_restricao_periodo'] and cfg['data_inicial']=='01/10/2026'
   for largura,altura in ((1366,850),(1000,720)):
    r.geometry(f'{largura}x{altura}');r.update();assert a.des_sem_periodo_caixa.winfo_ismapped();assert a.des_tabela.winfo_height()>80
   from PIL import ImageGrab
   if os.environ.get('ROBO_TEST_SCREENSHOT'):
    r.geometry('1366x850');r.update();ImageGrab.grab((r.winfo_rootx(),r.winfo_rooty(),r.winfo_rootx()+r.winfo_width(),r.winfo_rooty()+r.winfo_height())).save(os.environ['ROBO_TEST_SCREENSHOT'])
   assert not erros,erros
   print('PASSOU: caixa sem periodo, datas desabilitadas, bloqueio durante execucao, restauracao das datas, parametros do worker e preferencias, duas resolucoes.',flush=True)
  finally:
   for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
   r.destroy()

if __name__=='__main__':main()
