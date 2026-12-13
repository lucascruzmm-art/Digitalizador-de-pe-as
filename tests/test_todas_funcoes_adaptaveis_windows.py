"""Exibição das funções SAJ e Histórico, sem executar atos no sistema."""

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
 from openpyxl import Workbook
 loader=importlib.machinery.SourceFileLoader('todas_adaptaveis1363',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  os.environ['LOCALAPPDATA']=tmp;dpi=int(sys.argv[1]) if len(sys.argv)>1 else 96
  r=tk.Tk();r.tk.call('tk','scaling',dpi/72);erros=[];r.report_callback_exception=lambda *e:erros.append(tuple(str(v) for v in e));a=m.AplicativoVisual(r)
  def pump():
   for _ in range(8):r.update();time.sleep(.03)
  def visivel(widget):
   assert widget.winfo_ismapped(),('oculto',str(widget))
   assert widget.winfo_rooty()+widget.winfo_height()<=r.winfo_rooty()+r.winfo_height(),('vertical',str(widget))
   assert widget.winfo_rootx()+widget.winfo_width()<=r.winfo_rootx()+r.winfo_width()+1,('horizontal',str(widget))
  dados=[]
  try:
   pump();p=Path(tmp);arq=p/'entrada.xlsx';wb=Workbook();ws=wb.active;ws.append(['Processo','Status','Observação'])
   for i in range(40):
    processo=f'15000{i:02d}-00.2026.8.26.0090';ws.append([processo,'IRRISÓRIO','Texto próprio de demonstração']);(p/(processo+'.pdf')).write_bytes(b'%PDF-1.4\n')
   wb.save(arq);wb.close();a.planilha.set(str(arq));a.pasta.set(tmp)
   acoes=('transicao','juntada','peticoes','sigilo','liberacao','observacao')
   for caso in [(x,) for x in acoes]+[acoes]:
    for k,var in a.acoes_vars.items():var.set(k in caso)
    a.subopcoes_vars['sigilo']['decisao'].set('sigilo' in caso);a.subopcoes_vars['transicao']['transicao_fila'].set('transicao' in caso)
    a.atualizar_opcoes();a.conferir();r.geometry('1000x560+0+0');a._exibicao.agendar();pump()
    t=a.tabela;vis=[i for i in t.get_children() if t.bbox(i)];assert len(vis)>=3,(caso,dpi,len(vis),erros)
    for x in [t,a.btn_excluir,*a._exibicao.botoes]:visivel(x)
    assert len(a.registros)==40 and not any(x['erro'] for x in a.registros.values())
    dados.append(dict(dpi=dpi,funcoes=caso,linhas=len(vis)))
   primeiro=t.get_children()[0];ultimo=t.get_children()[-1];t.selection_set(primeiro);original=copy.deepcopy(a.registros)
   for w,h in ((1360,560),(1280,640),(1000,560),(1360,850)):
    r.geometry(f'{w}x{h}+0+0');a._exibicao.agendar();pump()
    assert t.selection()==(primeiro,) and a.registros==original
    for x in [t,a.btn_excluir,*a._exibicao.botoes]:visivel(x)
    barras=[x for x in t.master.winfo_children() if isinstance(x,ttk.Scrollbar)];assert len(barras)==2
    for x in barras:
     if str(x.cget('orient'))=='vertical' or sum(t.column(c,'width') for c in ('#0',*t['columns']))>t.winfo_width():visivel(x)
    t.yview_moveto(1);pump();assert t.bbox(ultimo);t.yview_moveto(0)
    if a._exibicao.modo:assert a._exibicao.saj_linha.winfo_ismapped()
    else:assert all(x.winfo_ismapped() for x in a._exibicao.saj_cards)
    # Histórico possui sua própria barra e continua disponível em qualquer função.
    a.abas.select(a.aba_historico);pump();visivel(a.log)
    sy=next(x for x in a.aba_historico.winfo_children() if isinstance(x,ttk.Scrollbar));visivel(sy)
    a.abas.select(0);pump()
   r.geometry('1000x560');a._exibicao.agendar();pump()
   canvas=a._exibicao.canvas;canvas.yview_moveto(1);pump()
   sidebar=next(x for x in canvas.master.winfo_children() if isinstance(x,ttk.Scrollbar));visivel(sidebar)
   # Todos os controles da lateral podem ser alcançados por rolagem.
   assert canvas.yview()[1]>.99
   canvas.yview_moveto(0);pump()
   if dpi==96:
    from PIL import ImageGrab
    r.geometry('1360x560+0+30');a._exibicao.agendar();pump()
    ImageGrab.grab((r.winfo_rootx(),r.winfo_rooty(),r.winfo_rootx()+r.winfo_width(),r.winfo_rooty()+r.winfo_height())).save(os.environ['ROBO_TEST_SCREENSHOT'])
   assert not erros,erros
   Path(os.environ['ROBO_TEST_GEOMETRIAS']).write_text(json.dumps(dados,indent=2))
   print('PASSOU: seis funcoes SAJ individuais e combinadas, quatro tamanhos, Historico, barras e selecao/dados preservados.',flush=True)
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()

if __name__=='__main__':main()
