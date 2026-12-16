"""Consulta de relacionamento bancário — versão avulsa 0.1.13."""
import json
import os
import queue
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from planilhas import ler_planilha,modelo_excel,exportar_excel,SUCESSOS,detalhe_registro
from navegador import abrir_navegador,listar_abas
from servico import executar_sessao
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from controle_execucao import SinalExecucao

BASE=Path(__file__).resolve().parent
DIR_CONFIG=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.config')))/'RoboSisbajudRelacionamento'
VERSAO='0.1.13'

class Aplicativo(tk.Tk):
    def __init__(self):
        super().__init__();self.title('Robô Sisbajud • Verificar relacionamento • '+VERSAO)
        self.geometry('1220x760');self.minsize(980,640)
        self.fila=queue.SimpleQueue();self.parar=SinalExecucao();self.parar.pausa_imediata=True;self.ocupado=False;self.rodando=False
        self.registros=[];self.abas=[];self.historicos=[];self.pasta_atual=None
        self.inicio=None;self.fim=None;self.processos_rodada=set();self.controles=[]
        self.cfg={}
        try:
            if (DIR_CONFIG/'preferencias.json').exists():self.cfg=json.loads((DIR_CONFIG/'preferencias.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):pass
        self.excel=tk.StringVar();self.pasta=tk.StringVar(value=self.cfg.get('pasta',str(BASE/'saidas')))
        self.porta=tk.StringVar(value=str(self.cfg.get('porta',9223)));self.aba=tk.StringVar()
        self.estado=tk.StringVar(value='Carregue a planilha e abra o navegador de consulta.')
        self.resumo=tk.StringVar(value='Nenhum processo carregado');self.tempo=tk.StringVar(value='Tempo: 00:00:00')
        s=ttk.Style(self);s.theme_use('clam');s.configure('Treeview',rowheight=30,font=('Segoe UI',10));s.configure('Treeview.Heading',font=('Segoe UI',10,'bold'))
        s.configure('TButton',padding=(9,6));s.configure('Primary.TButton',foreground='white',background='#0868c5');s.map('Primary.TButton',background=[('active','#167fdc')])
        cab=tk.Frame(self,bg='#08366b');cab.pack(fill='x')
        tk.Label(cab,text='Sisbajud | Verificar relacionamento bancário',font=('Segoe UI',18,'bold'),bg='#08366b',fg='white').pack(anchor='w',padx=16,pady=(12,4))
        tk.Label(cab,text='Versão '+VERSAO+' • Avulso para testes • COM RELACIONAMENTO / SEM RELACIONAMENTO',font=('Segoe UI',9),bg='#08366b',fg='#dceaff').pack(anchor='w',padx=17,pady=(0,12))
        campos=ttk.Frame(self,padding=12);campos.pack(fill='x');campos.columnconfigure(1,weight=1)
        ttk.Label(campos,text='Planilha de entrada').grid(row=0,column=0,sticky='w',padx=(0,8))
        ttk.Entry(campos,textvariable=self.excel,state='readonly').grid(row=0,column=1,sticky='ew')
        self.botao(campos,'Carregar Excel / CSV',self.carregar).grid(row=0,column=2,padx=(6,0))
        ttk.Label(campos,text='Pasta dos resultados').grid(row=1,column=0,sticky='w',pady=7)
        ttk.Entry(campos,textvariable=self.pasta,state='readonly').grid(row=1,column=1,sticky='ew')
        self.botao(campos,'Escolher pasta',self.escolher_pasta).grid(row=1,column=2,padx=(6,0))
        self.botao(campos,'Históricos (opcional)',self.escolher_historicos).grid(row=1,column=3,padx=(6,0))
        navegador=ttk.LabelFrame(self,text='Navegador de consulta',padding=10);navegador.pack(fill='x',padx=12,pady=(0,8));navegador.columnconfigure(2,weight=1)
        self.botao(navegador,'Abrir navegador',self.abrir_browser).grid(row=0,column=0,padx=(0,6))
        self.botao(navegador,'Verificar navegador',self.verificar_browser).grid(row=0,column=1,padx=(0,8))
        self.combo=ttk.Combobox(navegador,textvariable=self.aba,state='readonly');self.combo.grid(row=0,column=2,sticky='ew');self.controles.append(self.combo)
        self.botao(navegador,'Conexão',self.conexao).grid(row=0,column=3,padx=(7,0))
        ttk.Label(navegador,text='Primeiro uso: abra o navegador, faça o login e deixe Minutas Pendentes aberta. Essa sessão poderá ser reutilizada.').grid(row=1,column=0,columnspan=4,sticky='w',pady=(7,0))
        ttk.Label(self,textvariable=self.resumo,padding=(12,4)).pack(fill='x')
        self.notebook=ttk.Notebook(self);self.notebook.pack(fill='both',expand=True,padx=12)
        tab=ttk.Frame(self.notebook);self.notebook.add(tab,text='Processos')
        self.tabela=ttk.Treeview(tab,columns=('processo','documento','resultado'),show='headings',selectmode='extended')
        for k,t,w in [('processo','Número do Processo',260),('documento','Documento do executado',220),('resultado','Resultado',420)]:
            self.tabela.heading(k,text=t);self.tabela.column(k,width=w,minwidth=150,stretch=k=='resultado')
        sy=ttk.Scrollbar(tab,orient='vertical',command=self.tabela.yview);sx=ttk.Scrollbar(tab,orient='horizontal',command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        self.tabela.grid(row=0,column=0,sticky='nsew');sy.grid(row=0,column=1,sticky='ns');sx.grid(row=1,column=0,sticky='ew');tab.rowconfigure(0,weight=1);tab.columnconfigure(0,weight=1)
        self.tabela.tag_configure('sem',foreground='#08734f');self.tabela.tag_configure('com',foreground='#125ea8');self.tabela.tag_configure('erro',foreground='#bc2535');self.tabela.tag_configure('pendente',foreground='#68788a')
        self.tabela.bind('<<TreeviewSelect>>',self.mostrar_detalhe)
        from edicao import EditorTabela
        self.editor=EditorTabela(self.tabela,self.salvar_edicao,lambda:not self.ocupado)
        self.log_widget=tk.Text(self.notebook,wrap='word',font=('Consolas',10));self.notebook.add(self.log_widget,text='Histórico')
        self.detalhe=ttk.Label(self,text='',padding=(12,4),wraplength=1150);self.detalhe.pack(fill='x')
        barra=ttk.Frame(self,padding=(12,6));barra.pack(fill='x')
        self.botao(barra,'Iniciar lote',lambda:self.iniciar('todos'),'Primary.TButton').pack(side='left',padx=(0,6))
        self.botao(barra,'Executar selecionados',lambda:self.iniciar('selecionados')).pack(side='left',padx=(0,6))
        self.botao(barra,'Retomar pendentes',lambda:self.iniciar('pendentes')).pack(side='left',padx=(0,6))
        self.btn_pausar=ttk.Button(barra,text='Pausar',command=self.alternar_pausa,state='disabled');self.btn_pausar.pack(side='left',padx=(0,6))
        self.btn_parar=ttk.Button(barra,text='Parar',command=self.solicitar_parada,state='disabled');self.btn_parar.pack(side='left')
        self.botao(barra,'Exportar Excel',self.exportar).pack(side='right')
        self.botao(barra,'Abrir resultados',self.abrir_resultados).pack(side='right',padx=6)
        ttk.Label(self,textvariable=self.estado,padding=(12,4),wraplength=1170).pack(fill='x')
        status=ttk.Frame(self,padding=(12,0,12,5));status.pack(fill='x')
        ttk.Label(status,textvariable=self.resumo).pack(side='left');ttk.Label(status,textvariable=self.tempo).pack(side='right')
        self.progresso=ttk.Progressbar(self,maximum=100);self.progresso.pack(fill='x',padx=12,pady=(0,10))
        self.after(50,self.monitorar_mouse)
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
            (DIR_CONFIG/'preferencias.json').write_text(json.dumps({'pasta':self.pasta.get(),'porta':int(self.porta.get())},ensure_ascii=False,indent=2),encoding='utf-8')
        except (OSError,ValueError) as exc:self.registrar('Preferências não salvas: '+str(exc))

    def carregar(self):
        caminho=filedialog.askopenfilename(parent=self,filetypes=[('Planilha','*.xlsx *.csv')])
        if not caminho:return
        try:registros=ler_planilha(caminho)
        except Exception as exc:messagebox.showerror('Planilha',str(exc),parent=self);return
        self.editor.cancelar();self.excel.set(caminho);self.registros=registros;self.historicos=[];self.pasta_atual=None;self.processos_rodada=set();self.inicio=None;self.fim=None;self.tempo.set('Tempo: 00:00:00');self.progresso['value']=0;self.atualizar_tabela();self.estado.set('Planilha carregada. Verifique o navegador antes de iniciar.')
        try:
            from servico import recuperar_execucao
            recuperada=recuperar_execucao(self.pasta.get(),self.registros)
            if recuperada:
                self.historicos=[recuperada['registro']];self.pasta_atual=recuperada['pasta']
                self.processos_rodada=set(recuperada['processos']);self.atualizar_tabela()
                self.estado.set('Progresso recuperado. Use Executar pendentes para continuar.')
        except (OSError,ValueError) as exc:self.registrar('Não foi possível recuperar o histórico: '+str(exc))

    def modelo(self):
        caminho=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='modelo_relacionamento.xlsx',filetypes=[('Excel','*.xlsx')])
        if caminho:
            caminho=str(Path(caminho).with_suffix('.xlsx'))
            try:modelo_excel(caminho);self.estado.set('Modelo salvo. Preencha Processo e Documento como Texto.')
            except Exception as exc:messagebox.showerror('Modelo',str(exc),parent=self)

    def escolher_pasta(self):
        p=filedialog.askdirectory(parent=self)
        if p:self.pasta.set(p);self.salvar_config()

    def escolher_historicos(self):
        caminhos=filedialog.askopenfilenames(parent=self,title='Históricos do mesmo lote para aproveitar resultados',filetypes=[('Histórico Excel/CSV ou registro individual','*.xlsx *.csv *.jsonl')])
        self.historicos=list(caminhos);self.estado.set(f'{len(caminhos)} histórico(s) selecionado(s). Use somente relatórios conferidos do mesmo lote.')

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
        pausado=self.parar.estado=='PAUSADO'
        if pausado:
            for c in self.controles:c.configure(state='disabled')
        self.btn_pausar.configure(text='Continuar' if pausado else 'Pausar',state='normal' if self.rodando or pausado else 'disabled')
        self.btn_parar.configure(state='normal' if self.rodando or pausado else 'disabled')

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
        self.operacao('mensagem',lambda:abrir_navegador(endereco,DIR_CONFIG/'perfil_navegador'))

    def verificar_browser(self):
        try:endereco=self.endpoint()
        except ValueError as exc:messagebox.showerror('Conexão',str(exc),parent=self);return
        self.operacao('abas',lambda:listar_abas(endereco))

    def iniciar(self,modo):
        self.editor.salvar()
        if self.ocupado:return
        retomada=modo=='continuar'
        if self.parar.estado=='PAUSADO' and not retomada:return
        if not self.registros:messagebox.showinfo('Consulta','Carregue a planilha primeiro.',parent=self);return
        if modo=='selecionados':
            linhas=set(self.tabela.selection());processos={r['processo'] for r in self.registros if str(r['linha']) in linhas}
        elif modo=='continuar':processos={p for _,p in self.parar.pendentes()}
        elif modo=='pendentes':processos={r['processo'] for r in self.registros if r['resultado'] not in SUCESSOS}
        else:processos={r['processo'] for r in self.registros}
        if not processos:messagebox.showinfo('Consulta','Nenhum processo para executar nessa seleção.',parent=self);return
        try:
            endereco=self.endpoint();pasta=Path(self.pasta.get());pasta.mkdir(parents=True,exist_ok=True)
            indice=self.combo.current();ident=self.abas[indice]['id'] if 0<=indice<len(self.abas) else ''
            if len(self.abas)>1 and not ident:raise ValueError('Selecione a aba de Minutas Pendentes antes de iniciar.')
        except Exception as exc:messagebox.showerror('Preparação',str(exc),parent=self);return
        retomar_pasta=self.pasta_atual if (retomada or modo=='pendentes') and self.pasta_atual else None
        self.salvar_config();self.parar.iniciar([(p,p) for p in dict.fromkeys(r['processo'] for r in self.registros if r['processo'] in processos)]);self.ocupado=True;self.rodando=True;self.inicio=self.inicio if retomada else time.monotonic();self.fim=None
        self.processos_rodada=processos;self.progresso["value"]=0;self.habilitar();self.estado.set('Conectando ao navegador e iniciando a consulta...');self.registrar('Iniciar '+str(len(processos))+' processo(s).')
        dados=[dict(r) for r in self.registros];historicos=tuple(self.historicos) if retomada or modo=='pendentes' else ()
        def trabalho():
            retorno=None
            try:
                retorno=executar_sessao(endereco,ident,dados,pasta,processos=processos,historicos=historicos,cancelar=self.parar.is_set,evento=lambda t,d:self.fila.put((t,d)),retomar_pasta=retomar_pasta)
            except Exception as exc:self.fila.put(('erro_execucao',str(exc)))
            finally:self.fila.put(('fim',(retorno,time.monotonic())))
        threading.Thread(target=trabalho,daemon=True).start()

    def alternar_pausa(self):
        if self.rodando:
            self.parar.pedir_pausa();self.estado.set('Pausa imediata solicitada; retome o processo atual por Continuar.')
        elif self.parar.estado=='PAUSADO':self.iniciar('continuar')

    def monitorar_mouse(self):
        from controle_execucao import canto_emergencia,posicao_mouse
        if self.rodando and canto_emergencia(posicao_mouse()):self.parar.interromper('EMERGENCIA')
        self.after(50,self.monitorar_mouse)

    def solicitar_parada(self):
        self.parar.interromper('MANUAL');
        if self.parar.estado=='PAUSADO':self.parar.estado='INTERROMPIDO';self.habilitar()
        self.estado.set('Parada solicitada. Aguardando a operação atual do site terminar; o navegador permanecerá aberto.')

    def salvar_edicao(self,iid,coluna,valor):
        from planilhas import editar_registro
        linha=next(r for r in self.registros if str(r['linha'])==str(iid));antes=dict(linha)
        editar_registro(self.registros,iid,coluna,valor)
        if linha==antes:return
        self.historicos=[];self.processos_rodada=set();self.atualizar_tabela()
        self.estado.set('Alteração salva na sessão; Excel de origem preservado.')

    def atualizar_tabela(self,mudancas=None):
        from indice_interface import IndiceLinhas
        if mudancas is None or not hasattr(self,'indice') or self.indice.dados is not self.registros:
            self.indice=IndiceLinhas(self.registros);transicoes=[]
        else:transicoes=self.indice.aplicar(mudancas)
        selecionados=self.tabela.selection() if mudancas is None else ();existentes=set(self.tabela.get_children()) if mudancas is None else None
        for r in (self.registros if mudancas is None else mudancas):
            iid=str(r['linha']);status=r['resultado'];tag='sem' if status=='SEM RELACIONAMENTO' else 'com' if status=='COM RELACIONAMENTO' else 'pendente' if status in ('PENDENTE','PAUSADO') else 'erro'
            valores=(r['processo'],r.get('documento_original',r['documento']),status)
            if (iid in existentes if existentes is not None else self.tabela.exists(iid)):self.tabela.item(iid,values=valores,tags=(tag,))
            else:self.tabela.insert('','end',iid=iid,values=valores,tags=(tag,))
        if mudancas is None:
            ids=set(self.indice.posicoes)
            for iid in existentes-ids:self.tabela.delete(iid)
            self.tabela.selection_set([iid for iid in selecionados if iid in ids])
        self.atualizar_resumo(recalcular=mudancas is None,transicoes=transicoes)

    def atualizar_resumo(self,recalcular=False,transicoes=()):
        from indice_interface import IndiceLinhas
        if not hasattr(self,'indice') or self.indice.dados is not self.registros:self.indice=IndiceLinhas(self.registros);recalcular=True
        com=self.indice.contagens['COM RELACIONAMENTO'];sem=self.indice.contagens['SEM RELACIONAMENTO']
        total=len(self.indice.processos);erros=total-com-sem-self.indice.contagens['PENDENTE']-self.indice.contagens['PAUSADO']
        self.resumo.set(f'{total} processos | Consultados: {com+sem} | Com: {com} | Sem: {sem} | Conferir: {erros} | Proporção: {100*sem/total if total else 0:.2f}%'.replace('.',','))
        if recalcular or getattr(self,'_plano_obj',None) is not self.processos_rodada:
            self._plano_obj=self.processos_rodada;self._prontos=len(self.indice.sucessos & self.processos_rodada)
        else:
            for p,antes,depois in transicoes:
                if p in self.processos_rodada:self._prontos+=int(depois in SUCESSOS)-int(antes in SUCESSOS)
        if self.processos_rodada:
            self.progresso['value']=100*self._prontos/len(self.processos_rodada)

    def mostrar_detalhe(self,event=None):
        ids=set(self.tabela.selection());r=next((r for r in self.registros if str(r['linha']) in ids),None)
        self.detalhe.configure(text=(detalhe_registro(r) if r else ''))

    def exportar(self):
        if not self.registros:return
        caminho=filedialog.asksaveasfilename(parent=self,defaultextension='.xlsx',initialfile='resultado_relacionamento.xlsx',filetypes=[('Excel','*.xlsx')])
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
                elif tipo=='fase':self.estado.set(str(dados))
                elif tipo=='pasta':self.pasta_atual=dados;self.registrar('Resultados: '+dados)
                elif tipo=='registro':self.historicos=[str(dados)]
                elif tipo=='linhas':self.registros=dados;self.atualizar_tabela()
                elif tipo=='linhas_alteradas':self.atualizar_tabela(dados)
                elif tipo=='progresso':self.atualizar_resumo()
                elif tipo=='abas':
                    self.abas=dados;self.combo['values']=[f'{n+1}. {v["titulo"]} — {v["url"]}' for n,v in enumerate(dados)]
                    if len(dados)==1:self.combo.current(0)
                    else:self.aba.set('')
                    self.estado.set('Navegador conectado. Pronto para consultar.' if len(dados)==1 else 'Escolha a aba de Minutas Pendentes.' if dados else 'Faça o login e abra Minutas Pendentes nesse navegador; depois verifique novamente.')
                elif tipo in ('mensagem','erro_operacao','erro_execucao'):
                    self.estado.set(dados);self.registrar(dados)
                elif tipo=='livre':self.ocupado=False;self.habilitar()
                elif tipo=='fim':
                    retorno,self.fim=dados;self.parar.finalizar(bool(retorno and retorno['motivo'].startswith('CONCLUIDO')));self.rodando=False;self.ocupado=False;self.habilitar()
                    if retorno:
                        self.registrar('Fim: '+retorno['motivo']);self.registrar('Excel: '+str(retorno['resultado_excel']))
                        self.estado.set('Execução finalizada. Confira a terceira coluna e os casos pendentes/erros.' if retorno['motivo']=='CONCLUIDO' else retorno['motivo'])
        except queue.Empty:pass
        if self.inicio is not None:
            total=int((self.fim or time.monotonic())-self.inicio);self.tempo.set(f'Tempo: {total//3600:02}:{total//60%60:02}:{total%60:02}')
        self.after(150,self.eventos)

    def fechar(self):
        if self.ocupado:
            self.parar.set();self.estado.set('Aguarde a operação terminar antes de fechar.');return
        self.destroy()

if __name__=='__main__':Aplicativo().mainloop()
