"""Teste Windows com runtime configurado; nenhuma operação judicial real."""

def main():
 import sys,os,importlib.machinery,importlib.util,tkinter as tk,tempfile,time,json
 from pathlib import Path
 runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 loader=importlib.machinery.SourceFileLoader('visual1360',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  os.environ['LOCALAPPDATA']=tmp
  dpi=int(sys.argv[1]) if len(sys.argv)>1 else 96
  r=tk.Tk();r.tk.call('tk','scaling',dpi/72);erros=[];r.report_callback_exception=lambda *e:erros.append(tuple(str(v) for v in e));a=m.AplicativoVisual(r)
  def pump():
   for _ in range(12):r.update();time.sleep(.05)
  try:
   pump();a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes()
   a.des_dados=[dict(linha=i+2,processo=f'150000{i:02d}-00.2026.8.26.0090',observacao=['IRRISÓRIO','PARCIAL','INTEGRAL','NEGATIVO','INTEGRAL COM EXCESSO'][i%5],resultado='Pendente | Conferir ordem',estado='AGUARDANDO',ordens=[],pdfs=[]) for i in range(20)];a.des_renderizar();pump()
   dados=[]
   for dpi in (dpi,):
    for w,h in ((1360,560),(1280,640),(1000,560),(1360,850)):
     r.geometry(f'{w}x{h}+0+0');a._exibicao.agendar();pump()
     t=a.des_tabela;vis=[i for i in t.get_children() if t.bbox(i)]
     dados.append(dict(dpi=dpi,tamanho=[w,h],compacto=a._exibicao.modo,frame=[a.des_frame.winfo_width(),a.des_frame.winfo_height()],tabela=[t.winfo_width(),t.winfo_height()],linhas=len(vis),botoes=[(str(x.cget('text')),x.winfo_x(),x.winfo_y(),x.winfo_width(),x.master.winfo_width()) for x in a._exibicao.botoes]));print(dados[-1],flush=True)
     assert len(vis)>=3,(dados[-1],erros)
     assert not erros,erros
     for x in a._exibicao.botoes:
      assert x.winfo_ismapped() and x.winfo_rooty()+x.winfo_height()<=r.winfo_rooty()+r.winfo_height(),('botao vertical',dados[-1],str(x))
      assert x.winfo_x()+x.winfo_width()<=x.master.winfo_width()+1,('botao horizontal',dados[-1],str(x))
     assert a.des_tabela.winfo_rooty()+a.des_tabela.winfo_height()<=r.winfo_rooty()+r.winfo_height(),dados[-1]
   # Seleção, datas e comandos são preservados ao trocar a apresentação.
   a.des_tabela.selection_set('2');a.des_data_inicial.set('01/10/2026');a.des_data_final.set('10/12/2026');a.des_sem_periodo.set(True);a.des_atualizar_periodo()
   a.des_aba.set('Aba selecionada');opcoes={k:v.get() for k,v in a.desdobrar_opcoes_vars.items()}
   r.geometry('1000x560');a._exibicao.agendar();pump()
   assert a.des_tabela.selection()==('2',) and a.des_data_inicial.get()=='01/10/2026'
   assert a.des_aba.get()=='Aba selecionada' and opcoes=={k:v.get() for k,v in a.desdobrar_opcoes_vars.items()}
   chamados=[]
   for copia,fonte in a._exibicao.atalhos:
    anterior=fonte.cget('command');fonte.configure(command=lambda f=fonte:chamados.append(str(f)))
    copia.invoke();assert chamados[-1]==str(fonte);fonte.configure(command=anterior)
   a.definir_executando(True);pump()
   assert a.des_sem_periodo_caixa.instate(['disabled'])
   for copia,fonte in a._exibicao.atalhos:assert copia.instate(['disabled'])==fonte.instate(['disabled'])
   a.definir_executando(False);pump()
   assert a.des_entrada_inicial.instate(['disabled'])
   a.sisbajud_vars['desdobrar'].set(False);a.atualizar_opcoes();pump();assert a.tabela.winfo_ismapped()
   a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();pump();assert a.des_tabela.winfo_ismapped() and len(a.des_dados)==20
   if dpi==96:
    r.geometry('1360x560+0+30');a._exibicao.agendar();pump()
    from PIL import ImageGrab
    ImageGrab.grab((r.winfo_rootx(),r.winfo_rooty(),r.winfo_rootx()+r.winfo_width(),r.winfo_rooty()+r.winfo_height())).save(os.environ.get('ROBO_TEST_SCREENSHOT',str(Path(tmp)/'notebook.png')))
   assert not erros,erros
   Path(os.environ.get('ROBO_TEST_GEOMETRIAS',str(Path(tmp)/'geometrias.json'))).write_text(json.dumps(dados,indent=2))
   print('PASSOU: quatro resolucoes na escala selecionada, tabela visivel e botoes acessiveis.',flush=True)
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()

if __name__=='__main__':main()
