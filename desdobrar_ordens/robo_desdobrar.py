"""Robô Sisbajud — Desdobrar ordens, versão 0.1.0 de teste independente."""
import json
import queue
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from regras import carregar_excel, exportar_excel
from motor import Motor, Interrompido, IMAGENS, REGIOES

PASTA=Path(__file__).resolve().parent
VERSAO='0.1.1 — teste separado'

class Aplicativo(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Robô Sisbajud • Desdobrar ordens • '+VERSAO)
        self.geometry('1180x740'); self.minsize(950,620)
        self.fila=queue.SimpleQueue(); self.parar=threading.Event(); self.rodando=False
        self.dados={}; self.inicio=None; self.final=None; self.botoes=[]
        self.configuracao={'tela':[], 'regioes':{}}
        if (PASTA/'calibracao.json').exists():
            try: self.configuracao=json.loads((PASTA/'calibracao.json').read_text(encoding='utf-8'))
            except Exception as exc: messagebox.showerror('Calibração',str(exc),parent=self)
        style=ttk.Style(self); style.theme_use('clam')
        style.configure('Treeview',rowheight=28)
        cab=tk.Frame(self,bg='#063567'); cab.pack(fill='x')
        tk.Label(cab,text='Robô Sisbajud | Desdobrar ordens',fg='white',bg='#063567',font=('Segoe UI',19,'bold')).pack(anchor='w',padx=18,pady=(12,3))
        tk.Label(cab,text=VERSAO+' • Consulta, classificação e PDF • Códigos ainda não definidos',fg='white',bg='#063567').pack(anchor='w',padx=18,pady=(0,12))
        comandos=ttk.Frame(self,padding=10); comandos.pack(fill='x')
        for texto,funcao in [('Carregar Excel',self.carregar),('Calibrar referências',self.calibrar),('Exportar Excel',self.exportar)]:
            self.botao(comandos,texto,funcao).pack(side='left',padx=4)
        self.arquivo=ttk.Label(comandos,text='Excel com uma coluna de processos'); self.arquivo.pack(side='left',padx=10)
        abas=ttk.Notebook(self); abas.pack(fill='both',expand=True,padx=12)
        painel=ttk.Frame(abas); abas.add(painel,text='Processos')
        colunas=('processo','status','codigo','resultado')
        self.tabela=ttk.Treeview(painel,columns=colunas,show='headings',selectmode='extended')
        for k,t,w in [('processo','Processo',220),('status','Status',190),('codigo','Código',65),('resultado','Resultado',590)]:
            self.tabela.heading(k,text=t); self.tabela.column(k,width=w,minwidth=60,stretch=k=='resultado')
        sy=ttk.Scrollbar(painel,orient='vertical',command=self.tabela.yview)
        sx=ttk.Scrollbar(painel,orient='horizontal',command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        self.tabela.grid(row=0,column=0,sticky='nsew'); sy.grid(row=0,column=1,sticky='ns'); sx.grid(row=1,column=0,sticky='ew')
        painel.rowconfigure(0,weight=1); painel.columnconfigure(0,weight=1)
        self.tabela.tag_configure('erro',foreground='#c32222'); self.tabela.tag_configure('ok',foreground='#08754a')
        self.historico=tk.Text(abas,wrap='word',font=('Consolas',10)); abas.add(self.historico,text='Histórico')
        rodape=ttk.Frame(self,padding=12); rodape.pack(fill='x')
        for texto,funcao in [('Iniciar lote',lambda:self.iniciar(False)),('Executar selecionados',lambda:self.iniciar(True))]:
            self.botao(rodape,texto,funcao).pack(side='left',padx=4)
        ttk.Button(rodape,text='Parar',command=self.solicitar_parada).pack(side='left',padx=4)
        self.metrica=ttk.Label(rodape,text='Aguardando'); self.metrica.pack(side='right')
        self.situacao=ttk.Label(self,text='Navegador já logado • Primeira versão para validar o fluxo ensinado.',padding=12)
        self.situacao.pack(fill='x')
        self.protocol('WM_DELETE_WINDOW',self.fechar)
        self.after(150,self.eventos)

    def botao(self,pai,texto,funcao):
        b=ttk.Button(pai,text=texto,command=funcao); self.botoes.append(b); return b

    def registrar(self,texto):
        linha=datetime.now().strftime('%H:%M:%S')+' > '+texto
        self.historico.insert('end',linha+'\n'); self.historico.see('end')
        pasta=PASTA/'historicos'; pasta.mkdir(exist_ok=True)
        with (pasta/(datetime.now().strftime('%Y-%m-%d')+'.log')).open('a',encoding='utf-8') as f: f.write(linha+'\n')

    def carregar(self):
        caminho=filedialog.askopenfilename(parent=self,filetypes=[('Excel','*.xlsx')])
        if not caminho: return
        try: processos=carregar_excel(caminho)
        except Exception as exc: messagebox.showerror('Excel',str(exc),parent=self); return
        self.tabela.delete(*self.tabela.get_children()); self.dados={}
        for i,p in enumerate(processos):
            iid=str(i); self.dados[iid]={'processo':p,'status':'','codigo':'','resultado':'Pronto para consulta'}
            self.tabela.insert('','end',iid=iid,values=(p,'','','Pronto para consulta'))
        self.arquivo.configure(text=Path(caminho).name+f' • {len(processos)} processos')

    def exportar(self):
        if not self.dados: return
        caminho=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='resultado_desdobrar.xlsx',filetypes=[('Excel','*.xlsx')])
        if caminho:
            caminho=str(Path(caminho).with_suffix('.xlsx'))
            try: exportar_excel(caminho,list(self.dados.values()))
            except Exception as exc: messagebox.showerror('Exportação',str(exc),parent=self)

    def salvar_parcial(self):
        pasta=PASTA/'resultados'; pasta.mkdir(exist_ok=True)
        exportar_excel(pasta/'ultimo_lote.xlsx',list(self.dados.values()))

    def calibrar(self):
        janela=tk.Toplevel(self); janela.title('Calibração — navegar manualmente e selecionar uma referência por vez')
        janela.geometry('780x330'); janela.transient(self)
        ttk.Label(janela,text='Abra no navegador a tela correspondente antes de capturar.\nMantenha navegador maximizado, mesma resolução, zoom e posição da rolagem.\nSelecione somente o botão/rótulo; nas regiões, inclua todo o conteúdo solicitado.',padding=12).pack(anchor='w')
        opcoes=[('imagem',k,v) for k,v in IMAGENS.items()]+[('regiao',k,v) for k,v in REGIOES.items()]
        escolha=ttk.Combobox(janela,state='readonly',width=100,values=[f'{k}: {v}' for _,k,v in opcoes]); escolha.pack(padx=12,pady=8); escolha.current(0)
        aviso=ttk.Label(janela,text=''); aviso.pack(padx=12,pady=8,anchor='w')
        def atualizar():
            nomes=[k for k in IMAGENS if (PASTA/'imagens'/f'{k}.png').exists()]
            aviso.configure(text=f'Imagens: {len(nomes)}/{len(IMAGENS)} | Regiões: {len(self.configuracao["regioes"])}/{len(REGIOES)}\nCaptura: arraste o retângulo e solte. Esc cancela. A próxima captura é manual.')
        def capturar():
            tipo,nome,_=opcoes[escolha.current()]
            janela.withdraw(); self.withdraw()
            def abrir():
                import pyautogui as pg
                from PIL import ImageTk
                imagem=pg.screenshot(); overlay=tk.Toplevel(self)
                overlay.overrideredirect(True); overlay.geometry(f'{imagem.width}x{imagem.height}+0+0'); overlay.attributes('-topmost',True)
                canvas=tk.Canvas(overlay,highlightthickness=0,cursor='crosshair'); canvas.pack(fill='both',expand=True)
                foto=ImageTk.PhotoImage(imagem); canvas.create_image(0,0,anchor='nw',image=foto); canvas.foto=foto
                inicio=[]; retangulo=[]
                def sair(): overlay.destroy(); self.deiconify(); janela.deiconify(); atualizar()
                def press(e):
                    inicio[:]=[e.x,e.y]
                    if retangulo: canvas.delete(retangulo.pop())
                    retangulo.append(canvas.create_rectangle(e.x,e.y,e.x,e.y,outline='red',width=2))
                def mover(e):
                    if inicio: canvas.coords(retangulo[0],*inicio,e.x,e.y)
                def soltar(e):
                    if not inicio: return
                    x,y= min(inicio[0],e.x),min(inicio[1],e.y); w,h=abs(e.x-inicio[0]),abs(e.y-inicio[1])
                    if w<4 or h<4: return
                    tela=[imagem.width,imagem.height]
                    anterior=self.configuracao.get('tela')
                    if anterior and anterior!=tela:
                        sair(); messagebox.showerror('Resolução','Apague calibracao.json e recalibre todas as referências na nova resolução.',parent=janela); return
                    self.configuracao['tela']=tela
                    if tipo=='imagem':
                        (PASTA/'imagens').mkdir(exist_ok=True); imagem.crop((x,y,x+w,y+h)).save(PASTA/'imagens'/f'{nome}.png')
                    else: self.configuracao['regioes'][nome]=[x,y,w,h]
                    (PASTA/'calibracao.json').write_text(json.dumps(self.configuracao,ensure_ascii=False,indent=2),encoding='utf-8')
                    sair()
                canvas.bind('<ButtonPress-1>',press); canvas.bind('<B1-Motion>',mover); canvas.bind('<ButtonRelease-1>',soltar)
                overlay.bind('<Escape>',lambda e:sair()); overlay.focus_force()
            self.after(500,abrir)
        ttk.Button(janela,text='Capturar referência escolhida',command=capturar).pack(padx=12,pady=10)
        atualizar()

    def iniciar(self,selecionados):
        if self.rodando: return
        ids=list(self.tabela.selection() if selecionados else self.tabela.get_children())
        if not ids: return
        # Não repetir PDFs concluídos; para nova rodada recarregue a planilha.
        ids=[iid for iid in ids if not self.dados[iid].get('resultado','').startswith('Concluído:')]
        if not ids: self.situacao.configure(text='Os processos escolhidos já foram concluídos.'); return
        if not (PASTA/'calibracao.json').exists(): messagebox.showerror('Calibração','Calibre as referências primeiro.',parent=self); return
        self.parar.clear(); self.rodando=True; self.inicio=time.monotonic(); self.final=None
        for b in self.botoes: b.state(['disabled'])
        processos=[(iid,self.dados[iid]['processo']) for iid in ids]
        self.situacao.configure(text='Início em 5 segundos. Coloque a aba do Sisbajud logado em primeiro plano.')
        def tarefa():
            iid=None
            try:
                m=Motor(PASTA,self.parar,lambda tipo,d:self.fila.put((tipo,d)))
                m.esperar(5)
                for iid,p in processos:
                    m.verificar(); self.fila.put(('atual',iid))
                    r=m.executar_processo(p); self.fila.put(('linha',(iid,r)))
            except Interrompido as exc: self.fila.put(('interrompido',(iid,str(exc))))
            except Exception as exc: self.fila.put(('erro',(iid,str(exc))))
            finally: self.fila.put(('fim',time.monotonic()))
        threading.Thread(target=tarefa,daemon=True).start()

    def solicitar_parada(self):
        self.parar.set()
        if self.rodando: self.situacao.configure(text='Parada solicitada; aguardando a operação atual encerrar.')

    def eventos(self):
        try:
            while True:
                tipo,d=self.fila.get_nowait()
                if tipo=='log': self.registrar(d)
                elif tipo=='atual': self.atual=d; self.tabela.selection_set(d); self.tabela.see(d); self.situacao.configure(text='Consultando '+self.dados[d]['processo'])
                elif tipo=='classificado':
                    self.dados[self.atual].update(d); self.atualizar(self.atual)
                elif tipo=='linha':
                    iid,r=d; self.dados[iid].update(r); self.atualizar(iid); self.salvar_parcial()
                elif tipo in ('erro','interrompido'):
                    iid,texto=d
                    if iid is not None:
                        self.dados[iid]['resultado']=('Erro! ' if tipo=='erro' else 'Interrompido: ')+texto
                        self.atualizar(iid); self.salvar_parcial()
                    self.registrar(texto); self.situacao.configure(text=texto)
                elif tipo=='fim':
                    self.rodando=False; self.final=d
                    for b in self.botoes: b.state(['!disabled'])
                    if all(v.get('resultado','').startswith('Concluído:') for v in self.dados.values()): self.situacao.configure(text='Lote concluído. Resultados salvos em resultados/ultimo_lote.xlsx.')
        except queue.Empty: pass
        except Exception as exc:
            self.parar.set(); self.situacao.configure(text='Falha ao registrar resultados: '+str(exc))
        if self.inicio is not None:
            t=int((self.final or time.monotonic())-self.inicio)
            ok=sum(v.get('resultado','').startswith('Concluído:') for v in self.dados.values())
            erros=sum(v.get('resultado','').startswith('Erro!') for v in self.dados.values())
            self.metrica.configure(text=f'Sucessos: {ok} | Erros: {erros} | Tempo: {t//3600:02}:{t//60%60:02}:{t%60:02}')
        self.after(150,self.eventos)

    def atualizar(self,iid):
        r=self.dados[iid]; resultado=r['resultado']
        self.tabela.item(iid,values=tuple(r.get(k,'') for k in ('processo','status','codigo','resultado')),tags=('erro' if resultado.startswith('Erro!') else 'ok' if resultado.startswith('Concluído:') else '',))

    def fechar(self):
        if self.rodando:
            self.solicitar_parada(); self.situacao.configure(text='Aguarde a parada antes de fechar para preservar o resultado.'); return
        self.destroy()

if __name__=='__main__':
    if sys.platform!='win32': raise SystemExit('Execute este robô no Windows com navegador já autenticado no Sisbajud.')
    # Coordenadas físicas consistentes entre captura e Tk em telas com escala de DPI.
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    Aplicativo().mainloop()
