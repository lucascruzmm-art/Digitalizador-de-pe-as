"""Relacionamento em janela pequena: lista, barras, ações e estados preservados."""

def main():
 import os,sys,time,tempfile,copy,json,importlib.machinery,importlib.util
 from pathlib import Path
 runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 import tkinter as tk
 from tkinter import ttk
 loader=importlib.machinery.SourceFileLoader('rel_adaptavel1363',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m);m.controle_execucao.posicao_mouse=lambda:(300,300)
 with tempfile.TemporaryDirectory() as tmp:
  os.environ['LOCALAPPDATA']=tmp
  dpi=int(sys.argv[1]) if len(sys.argv)>1 else 96
  r=tk.Tk();r.tk.call('tk','scaling',dpi/72);erros=[];r.report_callback_exception=lambda *e:erros.append(tuple(str(v) for v in e));a=m.AplicativoVisual(r)
  def pump():
   for _ in range(10):r.update();time.sleep(.03)
  try:
   pump();a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();pump()
   _,planilhas,_=a.rel_backend()
   a.rel_dados=[planilhas.preparar_registro(f'15000{i:02d}-00.2026.8.26.0090','01234567890',i+2) for i in range(40)]
   a.rel_renderizar();a.rel_aba.set('Aba selecionada');a.rel_conexao.set('Conectado');a.rel_tabela.selection_set('2');pump()
   original=copy.deepcopy(a.rel_dados);dados=[]
   for w,h in ((1360,560),(1280,640),(1000,560),(1360,850)):
    r.geometry(f'{w}x{h}+0+0');a._exibicao.agendar();pump()
    t=a.rel_tabela;t.yview_moveto(0);pump();vis=[i for i in t.get_children() if t.bbox(i)]
    dados.append(dict(dpi=dpi,tamanho=[w,h],compacto=a._exibicao.modo,tabela=[t.winfo_width(),t.winfo_height()],linhas=len(vis)))
    assert len(vis)>=3,(dados[-1],erros)
    barras=[x for x in t.master.winfo_children() if isinstance(x,ttk.Scrollbar)];assert len(barras)==2
    for x in [t,*barras,*a._exibicao.botoes]:
     assert x.winfo_ismapped(),('oculto',str(x),dados[-1])
     assert x.winfo_rooty()+x.winfo_height()<=r.winfo_rooty()+r.winfo_height(),('vertical',str(x),dados[-1])
     assert x.winfo_rootx()+x.winfo_width()<=r.winfo_rootx()+r.winfo_width()+1,('horizontal',str(x),dados[-1])
    t.yview_moveto(1);pump();assert t.bbox('41'),('ultima linha',dados[-1]);assert t.yview()[1]>.99
    t.xview_moveto(1);pump()
    if sum(t.column(c,'width') for c in ('#0',*t['columns']))>t.winfo_width():assert t.xview()[0]>0,('rolagem horizontal',dados[-1])
    t.xview_moveto(0)
    assert a.rel_tabela.selection()==('2',) and a.rel_dados==original and a.rel_aba.get()=='Aba selecionada'
    if a._exibicao.modo:
     assert a._exibicao.rel_linha.winfo_ismapped() and a._exibicao.rel_fim.winfo_ismapped()
    else:assert a.rel_summary.winfo_ismapped()
    assert not erros,erros
   r.geometry('1000x560');a._exibicao.agendar();pump()
   chamados=[]
   for copia,fonte in a._exibicao.rel_atalhos:
    anterior=fonte.cget('command');fonte.configure(command=lambda f=fonte:chamados.append(str(f)))
    copia.invoke();assert chamados[-1]==str(fonte);fonte.configure(command=anterior)
   a.definir_executando(True);pump()
   for copia,fonte in a._exibicao.rel_atalhos:assert copia.instate(['disabled'])==fonte.instate(['disabled'])
   a.definir_executando(False);pump()
   # As novas ocorrências entram no contador de erros e no botão Retomar erros.
   a.rel_plano=[x['processo'] for x in a.rel_dados[:4]];a.metricas.iniciar(time.monotonic())
   for row,status in zip(a.rel_dados,('ERRO_CADASTRO_RFB','CPF/CNPJ INVÁLIDO','CPF/CNPJ INEXISTENTE','LIMITE DE TENTATIVAS')):row.update(resultado=status,detalhe='Ocorrência simulada')
   a.rel_fila.put(('linhas',copy.deepcopy(a.rel_dados)));a.rel_poll();a.definir_executando(False);pump()
   assert set(a.rel_plano)==a.rel_falhas and not a.btn_retomar_erros.instate(['disabled'])
   if dpi==96:
    r.geometry('1360x560+0+30');a._exibicao.agendar();a.rel_tabela.yview_moveto(0);pump()
    from PIL import ImageGrab
    ImageGrab.grab((r.winfo_rootx(),r.winfo_rooty(),r.winfo_rootx()+r.winfo_width(),r.winfo_rooty()+r.winfo_height())).save(os.environ['ROBO_TEST_SCREENSHOT'])
   assert not erros,erros
   Path(os.environ['ROBO_TEST_GEOMETRIAS']).write_text(json.dumps(dados,indent=2))
   print('PASSOU: relacionamento em quatro resolucoes, lista e barras acessiveis, selecao/aba/dados preservados, atalhos e novas ocorrencias no controle de erros.',flush=True)
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()

if __name__=='__main__':main()
