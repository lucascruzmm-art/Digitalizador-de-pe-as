"""Interface avulsa de validação; não importa nem altera o integrado."""
import copy,queue,threading,time,tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from dados import carregar,modelo
from planilha_base import HEADERS,validate,normalize_document
from navegador import abrir_navegador,listar_abas,verificar_conexao,escolher_pagina
from motor import Portal
from servico import executar
from tempos import MetricasExecucao,exportar

BASE=Path(__file__).resolve().parent
class Aplicativo:
    def __init__(self,root):
        self.root=root;self.dados=[];self.ativo=False;self.modo='NOVO';self.metricas=MetricasExecucao()
        self.fila=queue.Queue();self.parar=threading.Event();self.pausa=threading.Event()
        root.title('Minutar Sisbajud — Playwright — Beta 0.1.0');root.geometry('1180x720');root.minsize(820,560)
        root.configure(bg='#edf3fa');root.columnconfigure(0,weight=1);root.rowconfigure(3,weight=1)
        estilo=ttk.Style(root);estilo.theme_use('clam');estilo.configure('TButton',padding=(9,7));estilo.configure('Treeview',rowheight=27)
        cab=tk.Frame(root,bg='#0b396b',padx=18,pady=14);cab.grid(row=0,column=0,sticky='ew')
        tk.Label(cab,text='MINUTAR SISBAJUD',font=('Segoe UI',18,'bold'),fg='white',bg='#0b396b').pack(anchor='w')
        tk.Label(cab,text='Playwright • versão avulsa Beta 0.1.0 • sem calibragem por imagem',fg='#d7e8ff',bg='#0b396b').pack(anchor='w')
        config=ttk.Frame(root,padding=10);config.grid(row=1,column=0,sticky='ew');config.columnconfigure(1,weight=1)
        self.endereco=tk.StringVar(value='http://127.0.0.1:9223');self.pasta=tk.StringVar(value=str(BASE/'resultados'));self.vara=tk.StringVar(value='76834');self.natureza=tk.StringVar(value='Execução fiscal');self.senha=tk.StringVar()
        ttk.Label(config,text='Conexão').grid(row=0,column=0,sticky='w');ttk.Entry(config,textvariable=self.endereco).grid(row=0,column=1,sticky='ew')
        ttk.Button(config,text='Abrir navegador',command=self.abrir).grid(row=0,column=2,padx=4)
        ttk.Button(config,text='Verificar conexão',command=self.verificar).grid(row=0,column=3,padx=4)
        ttk.Button(config,text='Mapear página',command=self.mapear).grid(row=0,column=4,padx=4)
        ttk.Label(config,text='Pasta dos PDFs').grid(row=1,column=0,sticky='w');ttk.Entry(config,textvariable=self.pasta).grid(row=1,column=1,sticky='ew')
        ttk.Button(config,text='Escolher pasta',command=self.escolher_pasta).grid(row=1,column=2,padx=4)
        op=ttk.Frame(config);op.grid(row=2,column=0,columnspan=5,sticky='ew',pady=(8,0))
        for label,var,width in [('Vara/Juízo',self.vara,10),('Natureza',self.natureza,22),('Senha — se diálogo estiver vazio',self.senha,20)]:
            grupo=ttk.Frame(op);grupo.pack(side='left',padx=(0,14))
            ttk.Label(grupo,text=label).pack(anchor='w');ttk.Entry(grupo,textvariable=var,width=width,show='•' if var is self.senha else '').pack(fill='x')
        ttk.Label(config,text='A senha já preenchida no diálogo será respeitada. A senha desta interface é usada apenas se o campo do site estiver vazio.').grid(row=3,column=0,columnspan=5,sticky='w',pady=(4,0))
        arq=ttk.Frame(root,padding=(10,0,10,8));arq.grid(row=2,column=0,sticky='ew')
        ttk.Button(arq,text='Modelo XLSX',command=self.modelo).pack(side='left',padx=(0,6));ttk.Button(arq,text='Carregar planilha',command=self.carregar).pack(side='left')
        ttk.Label(arq,text='Duplo clique para editar uma célula. As alterações valem na interface.').pack(side='left',padx=15)
        painel=ttk.Panedwindow(root,orient='vertical');painel.grid(row=3,column=0,sticky='nsew',padx=10)
        table=ttk.Frame(painel);table.rowconfigure(0,weight=1);table.columnconfigure(0,weight=1)
        self.tabela=ttk.Treeview(table,columns=tuple(range(8)),show='headings',selectmode='extended')
        for i,nome in enumerate((*HEADERS,'Resultado','Protocolo')):
            self.tabela.heading(str(i),text=nome);self.tabela.column(str(i),width=180 if i!=6 else 360,stretch=False)
        self.tabela.grid(row=0,column=0,sticky='nsew');v=ttk.Scrollbar(table,orient='vertical',command=self.tabela.yview);v.grid(row=0,column=1,sticky='ns')
        h=ttk.Scrollbar(table,orient='horizontal',command=self.tabela.xview);h.grid(row=1,column=0,sticky='ew');self.tabela.configure(yscrollcommand=v.set,xscrollcommand=h.set)
        self.tabela.bind('<Double-1>',self.editar);painel.add(table,weight=4)
        self.log=tk.Text(painel,height=7,wrap='word',bg='#f7faff',fg='#12375d');painel.add(self.log,weight=1)
        botoes=ttk.Frame(root,padding=10);botoes.grid(row=4,column=0,sticky='ew')
        for nome,cmd in [('Iniciar lote',lambda:self.iniciar(False)),('Executar seleção',lambda:self.iniciar(False,True)),('Pausar / Continuar',self.pausar),('Parar',self.solicitar_parada),('Exportar XLSX',self.exportar)]:ttk.Button(botoes,text=nome,command=cmd).pack(side='left',padx=(0,7))
        self.status=tk.StringVar(value='Carregue a planilha e entre no Sisbajud pelo navegador conectado.')
        ttk.Label(root,textvariable=self.status,padding=(10,0,10,10),wraplength=1000).grid(row=5,column=0,sticky='ew')
        root.protocol('WM_DELETE_WINDOW',self.fechar);root.after(120,self.poll)
    def evento(self,tipo,dados):self.fila.put((tipo,dados))
    def escrever(self,t):self.log.insert('end',time.strftime('%H:%M:%S')+' > '+str(t)+'\n');self.log.see('end')
    def mostrar(self):
        for iid in self.tabela.get_children():self.tabela.delete(iid)
        for i,r in enumerate(self.dados):self.tabela.insert('','end',iid=str(i),values=(*r['values'],r['resultado'],r.get('protocolo','')))
    def carregar(self):
        if self.ativo:return
        nome=filedialog.askopenfilename(filetypes=[('Excel','*.xlsx')])
        if nome:
            try:self.dados=carregar(nome);self.entrada=Path(nome).resolve();self.modo='NOVO';self.mostrar();self.status.set(f'{len(self.dados)} linhas carregadas; {sum(bool(r["erro"]) for r in self.dados)} não aptas.')
            except Exception as e:messagebox.showerror('Planilha',str(e))
    def modelo(self):
        if self.ativo:return
        p=filedialog.asksaveasfilename(defaultextension='.xlsx',initialfile='MODELO_MINUTAR.xlsx',filetypes=[('Excel','*.xlsx')])
        if p:
            if Path(p).with_suffix('.xlsx').resolve()==getattr(self,'entrada',None):messagebox.showerror('Modelo','Escolha outro nome para preservar a planilha de entrada.');return
            modelo(p)
    def escolher_pasta(self):
        if self.ativo:return
        p=filedialog.askdirectory()
        if p:self.pasta.set(p)
    def abrir(self):
        if self.ativo:return
        try:self.escrever(abrir_navegador(self.endereco.get(),BASE/'perfil_navegador'))
        except Exception as e:messagebox.showerror('Navegador',str(e))
    def verificar(self):
        if self.ativo:return
        try:
            abas=listar_abas(self.endereco.get());self.escrever(f'{len(abas)} aba(s) do Sisbajud encontradas. Deixe somente a aba a utilizar.')
            self.status.set('Conectado' if len(abas)==1 else 'Deixe uma única aba de Ordens Judiciais aberta nesse navegador.')
        except Exception as e:messagebox.showerror('Conexão',str(e))
    def mapear(self):
        if self.ativo:return
        try:
            from playwright.sync_api import sync_playwright
            pasta=Path(self.pasta.get());pasta.mkdir(parents=True,exist_ok=True)
            with sync_playwright() as p:
                b=p.chromium.connect_over_cdp(verificar_conexao(self.endereco.get()));page=escolher_pagina(b)
                Portal(page).mapear(pasta/'mapa_campos.json')
            self.escrever('Mapa estrutural salvo em mapa_campos.json; não inclui valores preenchidos ou campo de senha.')
        except Exception as e:messagebox.showerror('Mapeamento',str(e))
    def editar(self,event):
        if self.ativo:return
        iid=self.tabela.identify_row(event.y);col=self.tabela.identify_column(event.x)
        if not iid or not col:return
        c=int(col[1:])-1
        if c>=6:return
        top=tk.Toplevel(self.root);top.title('Editar '+HEADERS[c]);top.transient(self.root)
        e=ttk.Entry(top,width=65);e.pack(padx=15,pady=12);e.insert(0,str(self.dados[int(iid)]['values'][c] or ''));e.focus_set()
        def salvar(*args):
            r=self.dados[int(iid)];r['values'][c]=e.get().strip()
            try:r['values'][4]=normalize_document(r['values'][4])
            except ValueError:pass
            erros=validate(r['values']);r['erro']=' | '.join(erros);r['resultado']='Não apto: '+r['erro'] if erros else 'Pronto';self.mostrar();top.destroy()
        ttk.Button(top,text='Salvar',command=salvar).pack(pady=(0,12));e.bind('<Return>',salvar);e.bind('<Escape>',lambda e:top.destroy())
    def config(self):return dict(endereco=self.endereco.get(),pasta=self.pasta.get(),vara=self.vara.get().strip(),natureza=self.natureza.get().strip())
    def iniciar(self,retomar=False,selecao=False):
        if self.ativo or not self.dados:return
        if not self.vara.get().strip() or not self.natureza.get().strip():messagebox.showerror('Preparação','Preencha vara e natureza.');return
        if retomar and getattr(self,'ultima_config',None) is not None and self.config()!=self.ultima_config:
            messagebox.showerror('Continuação','A configuração mudou. Restaure a configuração anterior ou inicie um novo lote.');return
        if retomar and hasattr(self,'ultimos_indices'):
            indices=self.ultimos_indices
        elif selecao:
            indices=[int(i) for i in self.tabela.selection()]
            if not indices:messagebox.showinfo('Seleção','Selecione pelo menos uma linha.');return
        else:indices=list(range(len(self.dados)))
        if (Path(self.pasta.get())/'RESULTADO.xlsx').resolve()==getattr(self,'entrada',None):
            messagebox.showerror('Pasta de resultados','Escolha outra pasta para não sobrescrever a planilha carregada.');return
        self.ultimos_indices=list(indices);self.ultima_config=self.config()
        self.indices=indices;dados=copy.deepcopy([self.dados[i] for i in indices]);config=self.config();senha=self.senha.get()
        self.parar.clear();self.pausa.clear();self.ativo=True;self.status.set('Executando. Não altere os dados da aba utilizada pelo robô.')
        def trabalho():
            try:
                modo,saida,metricas=executar(dados,config,senha,self.parar.is_set,self.pausa.is_set,self.evento,retomar,self.metricas)
                self.evento('fim',(modo,saida,metricas))
            except Exception as e:
                msg=str(e).replace(senha,'[senha protegida]') if senha else str(e)
                self.evento('falha',msg.split('Call log:')[0][:500])
        threading.Thread(target=trabalho,daemon=True).start()
    def pausar(self):
        if self.ativo:self.pausa.set();self.status.set('Pausa solicitada após concluir a linha atual.')
        else:self.iniciar(True)
    def solicitar_parada(self):
        if self.ativo:self.parar.set();self.status.set('Parada solicitada; aguardando o comando atual terminar.')
    def exportar(self):
        if self.ativo or not self.dados:return
        p=filedialog.asksaveasfilename(defaultextension='.xlsx',initialfile='RESULTADO_MINUTAR.xlsx',filetypes=[('Excel','*.xlsx')])
        if p:
            p=Path(p).with_suffix('.xlsx')
            if p.resolve()==getattr(self,'entrada',None):messagebox.showerror('Exportação','Escolha outro arquivo para preservar a entrada.');return
            linhas=[[r['linha'],*r['values'],r['resultado'],r.get('protocolo',''),r.get('pdf','')] for r in self.dados]
            exportar(p,['Linha',*HEADERS,'Resultado','Protocolo','PDF'],linhas,self.metricas.resumo(time.monotonic()),['Minutar avulso'])
            self.escrever('Relatório XLSX exportado.')
    def poll(self):
        try:
            while True:
                tipo,dado=self.fila.get_nowait()
                if tipo=='log':self.escrever(dado)
                elif tipo=='atual':self.status.set(dado)
                elif tipo=='linha':
                    indice=self.indices[dado['indice']];r=dado['registro'];self.dados[indice]=r
                    self.tabela.item(str(indice),values=(*r['values'],r['resultado'],r.get('protocolo','')))
                elif tipo=='linhas':
                    for i,r in zip(self.indices,dado):self.dados[i]=r
                    self.mostrar()
                elif tipo=='fim':
                    self.modo,saida,self.metricas=dado;self.ativo=False
                    for i,r in zip(self.indices,saida):self.dados[i]=r
                    self.mostrar();self.status.set('Lote concluído. Confira RESULTADO.xlsx.' if self.modo=='CONCLUIDO' else 'Lote pausado/interrompido. Use Continuar para retomar com o histórico.')
                    if self.modo=='CONCLUIDO':
                        self.root.attributes('-topmost',True)
                        try:messagebox.showinfo('Lote concluído','Lista finalizada. Confira resultados e pendências no relatório XLSX.',parent=self.root)
                        finally:self.root.attributes('-topmost',False)
                elif tipo=='falha':self.ativo=False;self.status.set('Execução interrompida; histórico preservado.');self.escrever(dado)
        except queue.Empty:pass
        self.root.after(120,self.poll)
    def fechar(self):self.parar.set();self.senha.set('');self.root.destroy()

if __name__=='__main__':
    root=tk.Tk();Aplicativo(root);root.mainloop()
