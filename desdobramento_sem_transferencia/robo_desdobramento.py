"""Desdobramento sem transferência — versão avulsa 0.1.0."""
import json
import os
import queue
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from planilhas import ler_planilha,modelo_excel,exportar_excel,SUCESSOS
from navegador import abrir_navegador,listar_abas
from servico import executar_sessao
from regras import periodo_valido

BASE=Path(__file__).resolve().parent
DIR_CONFIG=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.config')))/'RoboSisbajudDesdobramentoSemTransferencia'
VERSAO='0.1.7'

class Aplicativo(tk.Tk):
    def __init__(self):
        super().__init__();self.title('Robô Sisbajud • Desdobramento sem transferência • '+VERSAO)
        self.geometry('1220x820');self.minsize(980,720)
        self.fila=queue.SimpleQueue();self.parar=threading.Event();self.ocupado=False;self.rodando=False
        self.periodo_lote=None;self.registros=[];self.abas=[];self.pasta_atual=None
        self.tempo_acumulado=0;self.inicio=None;self.fim=None;self.processos_rodada=set();self.controles=[]
        self.cfg={}
        try:
            if (DIR_CONFIG/'preferencias.json').exists():self.cfg=json.loads((DIR_CONFIG/'preferencias.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):pass
        self.excel=tk.StringVar();self.pasta=tk.StringVar(value=self.cfg.get('pasta',str(BASE/'saidas')))
        self.data_inicial=tk.StringVar(value=self.cfg.get('data_inicial',''));self.data_final=tk.StringVar(value=self.cfg.get('data_final',''))
        self.porta=tk.StringVar(value=str(self.cfg.get('porta',9223)));self.aba=tk.StringVar()
        self.estado=tk.StringVar(value='Carregue a planilha e abra o navegador de consulta.')
        self.resumo=tk.StringVar(value='Nenhum processo carregado');self.tempo=tk.StringVar(value='Tempo: 00:00:00')
        s=ttk.Style(self);s.theme_use('clam');s.configure('Treeview',rowheight=30,font=('Segoe UI',10));s.configure('Treeview.Heading',font=('Segoe UI',10,'bold'))
        s.configure('TButton',padding=(9,6));s.configure('Primary.TButton',foreground='white',background='#0868c5');s.map('Primary.TButton',background=[('active','#167fdc')])
        cab=tk.Frame(self,bg='#08366b');cab.pack(fill='x')
        tk.Label(cab,text='Sisbajud | Desdobramento sem transferência',font=('Segoe UI',18,'bold'),bg='#08366b',fg='white').pack(anchor='w',padx=16,pady=(12,4))
        tk.Label(cab,text='Versão '+VERSAO+' • Avulso para testes • NEGATIVO / IRRISÓRIO / PARCIAL / INTEGRAL',font=('Segoe UI',9),bg='#08366b',fg='#dceaff').pack(anchor='w',padx=17,pady=(0,12))
        campos=ttk.Frame(self,padding=12);campos.pack(fill='x');campos.columnconfigure(1,weight=1)
        ttk.Label(campos,text='Planilha de entrada').grid(row=0,column=0,sticky='w',padx=(0,8))
        ttk.Entry(campos,textvariable=self.excel,state='readonly').grid(row=0,column=1,sticky='ew')
        self.botao(campos,'Carregar Excel / CSV',self.carregar).grid(row=0,column=2,padx=(6,0))
        self.botao(campos,'Modelo Excel',self.modelo).grid(row=0,column=3,padx=(6,0))
        ttk.Label(campos,text='Pasta dos resultados').grid(row=1,column=0,sticky='w',pady=7)
        ttk.Entry(campos,textvariable=self.pasta,state='readonly').grid(row=1,column=1,sticky='ew')
        self.botao(campos,'Escolher pasta',self.escolher_pasta).grid(row=1,column=2,padx=(6,0))
        datas=ttk.Frame(campos);datas.grid(row=2,column=0,columnspan=4,sticky='w',pady=(0,6))
        ttk.Label(datas,text='Período do protocolamento inicial (obrigatório):').pack(side='left',padx=(0,8))
        for titulo,variavel in (('Data inicial',self.data_inicial),('Data final',self.data_final)):
            ttk.Label(datas,text=titulo).pack(side='left',padx=(5,4))
            entry=ttk.Entry(datas,textvariable=variavel,width=13);entry.pack(side='left');self.controles.append(entry)
        ttk.Label(datas,text='DD/MM/AAAA').pack(side='left',padx=8)
        navegador=ttk.LabelFrame(self,text='Navegador de consulta',padding=10);navegador.pack(fill='x',padx=12,pady=(0,8));navegador.columnconfigure(2,weight=1)
        self.botao(navegador,'Abrir navegador',self.abrir_browser).grid(row=0,column=0,padx=(0,6))
        self.botao(navegador,'Verificar navegador',self.verificar_browser).grid(row=0,column=1,padx=(0,8))
        self.combo=ttk.Combobox(navegador,textvariable=self.aba,state='readonly');self.combo.grid(row=0,column=2,sticky='ew');self.controles.append(self.combo)
        self.botao(navegador,'Conexão',self.conexao).grid(row=0,column=3,padx=(7,0))
        ttk.Label(navegador,text='Primeiro uso: abra o navegador, faça o login e deixe Ordens Judiciais aberta. Essa sessão poderá ser reutilizada.').grid(row=1,column=0,columnspan=4,sticky='w',pady=(7,0))
        rodape=ttk.Frame(self);rodape.pack(side='bottom',fill='x')
        self.notebook=ttk.Notebook(self);self.notebook.pack(fill='both',expand=True,padx=12)
        tab=ttk.Frame(self.notebook);self.notebook.add(tab,text='Processos')
        self.tabela=ttk.Treeview(tab,columns=('processo','observacao','resultado'),show='headings',selectmode='extended')
        for k,t,w in [('processo','Número do Processo',260),('observacao','Observação',260),('resultado','Resultado',420)]:
            self.tabela.heading(k,text=t);self.tabela.column(k,width=w,minwidth=150,stretch=k=='resultado')
        sy=ttk.Scrollbar(tab,orient='vertical',command=self.tabela.yview);sx=ttk.Scrollbar(tab,orient='horizontal',command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        self.tabela.grid(row=0,column=0,sticky='nsew');sy.grid(row=0,column=1,sticky='ns');sx.grid(row=1,column=0,sticky='ew');tab.rowconfigure(0,weight=1);tab.columnconfigure(0,weight=1)
        self.tabela.tag_configure('sem',foreground='#08734f');self.tabela.tag_configure('com',foreground='#125ea8');self.tabela.tag_configure('erro',foreground='#bc2535');self.tabela.tag_configure('pendente',foreground='#68788a')
        self.tabela.bind('<<TreeviewSelect>>',self.mostrar_detalhe)
        self.log_widget=tk.Text(self.notebook,wrap='word',font=('Consolas',10));self.notebook.add(self.log_widget,text='Histórico')
        self.detalhe=ttk.Label(rodape,text='',padding=(12,4),wraplength=1150);self.detalhe.pack(fill='x')
        barra=ttk.Frame(rodape,padding=(12,6));barra.pack(fill='x')
        self.botao(barra,'Iniciar lote',lambda:self.iniciar('todos'),'Primary.TButton').pack(side='left',padx=(0,6))
        self.botao(barra,'Executar selecionados',lambda:self.iniciar('selecionados')).pack(side='left',padx=(0,6))
        self.botao(barra,'Retomar pendentes',lambda:self.iniciar('pendentes')).pack(side='left',padx=(0,6))
        self.botao(barra,'Retomar erros',lambda:self.iniciar('erros')).pack(side='left',padx=(0,6))
        self.btn_parar=ttk.Button(barra,text='Parar',command=self.solicitar_parada,state='disabled');self.btn_parar.pack(side='left')
        self.botao(barra,'Exportar Excel',self.exportar).pack(side='right')
        self.botao(barra,'Abrir resultados',self.abrir_resultados).pack(side='right',padx=6)
        ttk.Label(rodape,textvariable=self.estado,padding=(12,4),wraplength=1170).pack(fill='x')
        status=ttk.Frame(rodape,padding=(12,0,12,5));status.pack(fill='x')
        ttk.Label(status,textvariable=self.resumo).pack(side='left');ttk.Label(status,textvariable=self.tempo).pack(side='right')
        self.progresso=ttk.Progressbar(rodape,maximum=100);self.progresso.pack(fill='x',padx=12,pady=(0,10))
        self.protocol('WM_DELETE_WINDOW',self.fechar);self.after(150,self.eventos)

    def botao(self,pai,texto,comando,estilo='TButton'):
        b=ttk.Button(pai,text=texto,command=comando,style=estilo);self.controles.append(b);return b

    def endpoint(self):
        try:p=int(self.porta.get())
        except ValueError:raise ValueError('Porta de conexão inválida.')
        if not 1<=p<=65535:raise ValueError('Porta de conexão inválida.')
        return f'http://127.0.0.1:{p}'

    def registrar(self,texto):
        self.log_widget.insert('end',time.strftime('%H:%M:%S')+' > '+str(texto)+'\n');self.log_widget.see('end')

    def salvar_config(self):
        try:
            DIR_CONFIG.mkdir(parents=True,exist_ok=True)
            (DIR_CONFIG/'preferencias.json').write_text(json.dumps({'pasta':self.pasta.get(),'porta':int(self.porta.get()),'data_inicial':self.data_inicial.get(),'data_final':self.data_final.get()},ensure_ascii=False,indent=2),encoding='utf-8')
        except (OSError,ValueError) as exc:self.registrar('Preferências não salvas: '+str(exc))

    def carregar(self):
        caminho=filedialog.askopenfilename(parent=self,filetypes=[('Planilha','*.xlsx *.csv')])
        if not caminho:return
        try:registros=ler_planilha(caminho)
        except Exception as exc:messagebox.showerror('Planilha',str(exc),parent=self);return
        self.excel.set(caminho);self.registros=registros;self.periodo_lote=None;self.pasta_atual=None;self.processos_rodada=set();self.tempo_acumulado=0;self.inicio=None;self.fim=None;self.tempo.set('Tempo: 00:00:00');self.progresso['value']=0;self.atualizar_tabela();self.estado.set('Planilha carregada. Verifique o navegador antes de iniciar.')

    def modelo(self):
        caminho=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='modelo_desdobramento.xlsx',filetypes=[('Excel','*.xlsx')])
        if caminho:
            caminho=str(Path(caminho).with_suffix('.xlsx'))
            try:modelo_excel(caminho);self.estado.set('Modelo salvo. Preencha o número do processo como Texto.')
            except Exception as exc:messagebox.showerror('Modelo',str(exc),parent=self)

    def escolher_pasta(self):
        p=filedialog.askdirectory(parent=self)
        if p:self.pasta.set(p);self.salvar_config()

    def conexao(self):
        top=tk.Toplevel(self);top.title('Conexão local do navegador');top.transient(self)
        ttk.Label(top,text='Porta local do navegador de consulta',padding=12).pack()
        campo=ttk.Entry(top);campo.insert(0,self.porta.get());campo.pack(padx=12)
        def aplicar():
            try:
                n=int(campo.get())
                if not 1<=n<=65535:raise ValueError()
            except ValueError:messagebox.showerror('Conexão','Informe uma porta de 1 a 65535.',parent=top);return
            self.porta.set(str(n));self.abas=[];self.combo['values']=();self.aba.set('');self.salvar_config();top.destroy()
        ttk.Button(top,text='Aplicar',command=aplicar).pack(pady=12)

    def habilitar(self):
        for c in self.controles:
            c.configure(state='disabled' if self.ocupado else 'readonly' if c is self.combo else 'normal')
        self.btn_parar.configure(state='normal' if self.rodando else 'disabled')

    def operacao(self,tipo,funcao):
        if self.ocupado:return
        self.ocupado=True;self.habilitar()
        def trabalho():
            try:self.fila.put((tipo,funcao()))
            except Exception as exc:self.fila.put(('erro_operacao',str(exc)))
            finally:self.fila.put(('livre',None))
        threading.Thread(target=trabalho,daemon=True).start()

    def abrir_browser(self):
        try:endereco=self.endpoint()
        except ValueError as exc:messagebox.showerror('Conexão',str(exc),parent=self);return
        perfil=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.config')))/'RoboSisbajudRelacionamento'/'perfil_navegador'
        self.operacao('mensagem',lambda:abrir_navegador(endereco,perfil))

    def verificar_browser(self):
        try:endereco=self.endpoint()
        except ValueError as exc:messagebox.showerror('Conexão',str(exc),parent=self);return
        self.operacao('abas',lambda:listar_abas(endereco))

    def iniciar(self,modo):
        if self.ocupado:return
        if not self.registros:messagebox.showinfo('Consulta','Carregue a planilha primeiro.',parent=self);return
        if modo=='selecionados':
            linhas=set(self.tabela.selection());processos={r['processo'] for r in self.registros if str(r['linha']) in linhas}
        elif modo=='pendentes':processos={r['processo'] for r in self.registros if r['estado'] not in SUCESSOS}
        elif modo=='erros':processos={r['processo'] for r in self.registros if r['estado']=='ERRO'}
        else:processos={r['processo'] for r in self.registros}
        if not processos:messagebox.showinfo('Consulta','Nenhum processo para executar nessa seleção.',parent=self);return
        try:
            periodo=(self.data_inicial.get().strip(),self.data_final.get().strip());periodo_valido(*periodo)
            if self.periodo_lote is not None and periodo!=self.periodo_lote and modo!='todos':raise ValueError('O período mudou. Use Iniciar lote para consultar todos os processos com as novas datas.')
            endereco=self.endpoint();pasta=Path(self.pasta.get());pasta.mkdir(parents=True,exist_ok=True)
            indice=self.combo.current();ident=self.abas[indice]['id'] if 0<=indice<len(self.abas) else ''
            if not ident:raise ValueError('Selecione a aba de Ordens Judiciais antes de iniciar.')
        except Exception as exc:messagebox.showerror('Preparação',str(exc),parent=self);return
        if self.periodo_lote is not None and periodo!=self.periodo_lote:
            for registro in self.registros:registro.update(observacao='',ordens=[],pdf='',pdfs=[],estado='PENDENTE',resultado='Pronto para consultar no novo período')
        self.periodo_lote=periodo
        if modo in ('pendentes','erros') and self.inicio is not None and self.fim is not None:self.tempo_acumulado+=max(0,self.fim-self.inicio)
        else:self.tempo_acumulado=0
        self.salvar_config();self.parar.clear();self.ocupado=True;self.rodando=True;self.inicio=time.monotonic();self.fim=None
        self.processos_rodada=processos;self.progresso["value"]=0;self.habilitar();self.estado.set('Conectando ao navegador e iniciando a consulta...');self.registrar('Iniciar '+str(len(processos))+' processo(s).')
        dados=[dict(r) for r in self.registros]
        def trabalho():
            retorno=None
            try:
                retorno=executar_sessao(endereco,ident,dados,pasta,processos=processos,periodo=periodo,cancelar=self.parar.is_set,evento=lambda t,d:self.fila.put((t,d)))
            except Exception as exc:self.fila.put(('erro_execucao',str(exc)))
            finally:self.fila.put(('fim',(retorno,time.monotonic())))
        threading.Thread(target=trabalho,daemon=True).start()

    def solicitar_parada(self):
        self.parar.set();self.estado.set('Parada solicitada. Aguardando a operação atual do site terminar; o navegador permanecerá aberto.')

    def atualizar_tabela(self):
        selecionados=self.tabela.selection();existentes=set(self.tabela.get_children())
        for r in self.registros:
            iid=str(r['linha']);status=r['estado'];tag='sem' if status=='CONCLUIDO' else 'erro' if status=='ERRO' else 'pendente'
            valores=(r['processo'],r.get('observacao',''),r['resultado'])
            if iid in existentes:self.tabela.item(iid,values=valores,tags=(tag,))
            else:self.tabela.insert('','end',iid=iid,values=valores,tags=(tag,))
        ids={str(r['linha']) for r in self.registros}
        for iid in existentes-ids:self.tabela.delete(iid)
        self.tabela.selection_set([iid for iid in selecionados if iid in ids])
        self.atualizar_resumo()

    def atualizar_resumo(self):
        unicos={r['processo']:r for r in self.registros}
        concluidos=sum(r['estado']=='CONCLUIDO' for r in unicos.values());erros=sum(r['estado']=='ERRO' for r in unicos.values());aguardando=sum(r['estado']=='AGUARDANDO' for r in unicos.values())
        self.resumo.set(f'{len(unicos)} processos | Concluídos: {concluidos} | Aguardando respostas: {aguardando} | Erros: {erros}')

    def mostrar_detalhe(self,event=None):
        ids=set(self.tabela.selection());r=next((r for r in self.registros if str(r['linha']) in ids),None)
        self.detalhe.configure(text=((r['resultado']+' | PDF: '+r.get('pdf','')) if r else ''))

    def exportar(self):
        if not self.registros:return
        caminho=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='resultado_desdobramento.xlsx',filetypes=[('Excel','*.xlsx')])
        if caminho:
            caminho=str(Path(caminho).with_suffix('.xlsx'))
            if self.excel.get() and Path(caminho).resolve()==Path(self.excel.get()).resolve():
                messagebox.showerror('Exportação','Escolha outro nome para preservar a planilha de entrada.',parent=self);return
            try:exportar_excel(caminho,self.registros);self.estado.set('Excel exportado.')
            except Exception as exc:messagebox.showerror('Exportação',str(exc),parent=self)

    def abrir_resultados(self):
        if not self.pasta_atual:return
        try:
            if os.name=='nt':os.startfile(self.pasta_atual)
            else:self.estado.set('Pasta de resultados: '+self.pasta_atual)
        except OSError as exc:messagebox.showerror('Resultados',str(exc),parent=self)

    def eventos(self):
        try:
            while True:
                tipo,dados=self.fila.get_nowait()
                if tipo=='log':self.registrar(dados)
                elif tipo=='fase':self.estado.set(dados)
                elif tipo=='pasta':self.pasta_atual=dados;self.registrar('Resultados: '+dados)
                elif tipo=='linhas':self.registros=dados;self.atualizar_tabela()
                elif tipo=='progresso':
                    self.progresso['value']=100*dados['pesquisados']/max(1,dados['total']);self.atualizar_resumo()
                elif tipo=='abas':
                    self.abas=dados;self.combo['values']=[f'{n+1}. {v["titulo"]} — {v["url"]}' for n,v in enumerate(dados)]
                    if len(dados)==1:self.combo.current(0)
                    else:self.aba.set('')
                    self.estado.set('Navegador conectado. Pronto para consultar.' if len(dados)==1 else 'Escolha a aba de Ordens Judiciais.' if dados else 'Faça o login e abra Ordens Judiciais nesse navegador; depois verifique novamente.')
                elif tipo in ('mensagem','erro_operacao','erro_execucao'):
                    self.estado.set(dados);self.registrar(dados)
                elif tipo=='livre':self.ocupado=False;self.habilitar()
                elif tipo=='fim':
                    retorno,self.fim=dados;self.rodando=False;self.ocupado=False;self.habilitar()
                    if retorno:
                        self.registrar('Fim: '+retorno['motivo']);self.registrar('Excel: '+str(retorno['resultado_excel']))
                        resumo=retorno.get('resumo',{})
                        texto='Lote finalizado' if retorno['motivo']=='CONCLUIDO' else retorno['motivo']
                        if resumo:texto+=f" | Concluídos: {resumo.get('concluidos',0)} | Erros: {resumo.get('erros',0)} | Aguardando: {resumo.get('aguardando',0)}"
                        self.estado.set(texto)
        except queue.Empty:pass
        if self.inicio is not None:
            total=int(self.tempo_acumulado+(self.fim or time.monotonic())-self.inicio);self.tempo.set(f'Tempo: {total//3600:02}:{total//60%60:02}:{total%60:02}')
        self.after(150,self.eventos)

    def fechar(self):
        if self.ocupado:
            self.parar.set();self.estado.set('Aguarde a operação terminar antes de fechar.');return
        self.destroy()

if __name__=='__main__':Aplicativo().mainloop()
