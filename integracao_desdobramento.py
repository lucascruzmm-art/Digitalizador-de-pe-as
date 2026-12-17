"""Interface integrada do desdobramento sem transferência, com estado próprio."""
import copy
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

SUCESSOS = {'CONCLUIDO', 'SEM ORDENS'}
CLASSIFICACOES = {'NEGATIVO','IRRISÓRIO','PARCIAL','INTEGRAL','INTEGRAL COM EXCESSO'}


def criar_aplicativo(base, api):
    tk, ttk = api['tk'], api['principal'].ttk
    dialogs, messages = api['principal'].filedialog, api['principal'].messagebox

    class AplicativoComDesdobramento(base):
        def __init__(self, *args, **kwargs):
            self._des_pronto = False
            self._des_modo = False
            self._des_mudando = False
            super().__init__(*args, **kwargs)
            self.des_dados = []
            self.des_fila = queue.SimpleQueue()
            self.des_abas = []
            self.des_plano = []
            self.des_falhas = set()
            self.des_pasta_atual = ''
            self.des_entrada = ''
            self.des_arquivo_conferido = ''
            self.des_destino = ''
            self.des_operando = False
            self.des_metricas = api['MetricasExecucao']()
            self.des_config_dir = Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.config'))) / 'RoboSisbajudDesdobramentoSemTransferencia'
            try:
                cfg = json.loads((self.des_config_dir/'preferencias.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                cfg = {}
            self.des_destino = cfg.get('pasta', '')
            self.des_porta = int(cfg.get('porta', self.rel_porta))
            self.des_data_inicial=tk.StringVar(master=self.root,value=cfg.get('data_inicial',''))
            self.des_data_final=tk.StringVar(master=self.root,value=cfg.get('data_final',''))
            self.des_sem_periodo=tk.BooleanVar(master=self.root,value=bool(cfg.get('sem_restricao_periodo',False)))
            self.des_periodo_lote=None
            self.des_conexao = tk.StringVar(master=self.root, value='Navegador desconectado')
            self.des_resumo = tk.StringVar(master=self.root)
            self.des_execucao = tk.StringVar(master=self.root, value='Execução atual: —')
            self.des_aba = tk.StringVar(master=self.root)
            tab = self.abas.nametowidget(self.abas.tabs()[0])
            self._des_originais = [w for w in tab.winfo_children() if w.winfo_manager()=='grid']
            frame = self.des_frame = ttk.Frame(tab, padding=8)
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(5, weight=1)
            style=ttk.Style(self.root)
            style.configure('Desdobramento.White.TLabel',background='#ffffff',foreground='#193650',font=('Segoe UI',9))
            style.configure('Desdobramento.TCombobox',fieldbackground='#ffffff',background='#ffffff',foreground='#193650',padding=(8,5),arrowsize=14)
            style.map('Desdobramento.TCombobox',fieldbackground=[('readonly','#ffffff')],selectbackground=[('readonly','#ffffff')],selectforeground=[('readonly','#193650')])
            toolbar = ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,8))
            toolbar.grid(row=0, column=0, sticky='ew')
            self.des_abrir = ttk.Button(toolbar, text='Abrir navegador', image=self.icone('globe',tamanho=17),compound='left',command=lambda:self.des_navegador(True))
            self.des_abrir.pack(side='left')
            self.des_verificar = ttk.Button(toolbar, text='Verificar conexão',image=self.icone('retry',tamanho=17),compound='left',command=self.des_navegador)
            self.des_verificar.pack(side='left', padx=6)
            self.des_indicador=ttk.Label(toolbar,textvariable=self.des_conexao,style='Desdobramento.White.TLabel')
            self.des_indicador.pack(side='right',padx=(8,0))
            seletor=ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,0,10,8))
            seletor.grid(row=1,column=0,sticky='ew');seletor.columnconfigure(0,weight=1)
            self.des_combo = ttk.Combobox(seletor, textvariable=self.des_aba, state='readonly',style='Desdobramento.TCombobox',font=('Segoe UI',9))
            self.des_combo.grid(row=0, column=0, sticky='ew')
            periodo=ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,8))
            periodo.grid(row=2,column=0,sticky='ew',pady=(8,0))
            self.des_titulo=ttk.Label(periodo,text='Desdobrar ordem · Resultado',style='Section.TLabel')
            self.des_titulo.grid(row=0,column=0,columnspan=5,sticky='w',pady=(0,6))
            ttk.Label(periodo,text='Data inicial',style='Desdobramento.White.TLabel').grid(row=1,column=0,sticky='w')
            self.des_entrada_inicial=ttk.Entry(periodo,textvariable=self.des_data_inicial,width=12)
            self.des_entrada_inicial.grid(row=1,column=1,sticky='w',padx=(6,18))
            ttk.Label(periodo,text='Data final',style='Desdobramento.White.TLabel').grid(row=1,column=2,sticky='w')
            self.des_entrada_final=ttk.Entry(periodo,textvariable=self.des_data_final,width=12)
            self.des_entrada_final.grid(row=1,column=3,sticky='w',padx=(6,12))
            ttk.Label(periodo,text='DD/MM/AAAA',style='Desdobramento.White.TLabel').grid(row=1,column=4,sticky='w')
            self.des_sem_periodo_caixa=ttk.Checkbutton(periodo,text='Sem restrição de período',variable=self.des_sem_periodo,command=self.des_atualizar_periodo)
            self.des_sem_periodo_caixa.grid(row=2,column=0,columnspan=5,sticky='w',pady=(6,0))
            self.des_atualizar_periodo()
            summary = self.des_summary = ttk.Frame(frame,style='Sidebar.TFrame',padding=(8,5))
            summary.grid(row=3,column=0,sticky='ew',pady=(8,0))
            self.des_cards=[]
            for i,(icone,cor,subtitulo) in enumerate((('layers','#1675cb','Total da lista'),('check','#269852','Consulta concluída'),('warn','#e84c66','Conferir resultado'),('file','#1675cb','Documentos individuais'))):
                summary.columnconfigure(i,weight=2 if i>1 else 1)
                card=tk.Frame(summary,bg='#ffffff',highlightbackground='#dbe5f3',highlightthickness=1)
                card.grid(row=0,column=i,sticky='nsew',padx=3,pady=2)
                card.columnconfigure(1,weight=1)
                tk.Label(card,image=self.icone(icone,cor,26),bg='#ffffff').grid(row=0,column=0,rowspan=2,padx=(8,6),pady=8)
                title=tk.Label(card,bg='#ffffff',fg='#193650',font=('Segoe UI',10,'bold'),anchor='w',justify='left')
                title.grid(row=0,column=1,sticky='sw',padx=(0,7),pady=(8,0))
                sub=tk.Label(card,text=subtitulo,bg='#ffffff',fg='#71839a',font=('Segoe UI',8),anchor='w',justify='left')
                sub.grid(row=1,column=1,sticky='nw',padx=(0,7),pady=(1,8))
                def ajustar(evento,t=title,u=sub):
                    largura=max(70,evento.width-54)
                    t.configure(wraplength=largura);u.configure(wraplength=largura)
                card.bind('<Configure>',ajustar)
                self.des_cards.append(title)
            actions=ttk.Frame(frame,style='Sidebar.TFrame',padding=(8,4,8,8))
            actions.grid(row=4,column=0,sticky='ew')
            self.des_excluir=ttk.Button(actions,text='Remover da lista',image=self.icone('trash',tamanho=17),compound='left',command=self.excluir_selecionados)
            self.des_excluir.pack(side='right')
            body = ttk.Frame(frame)
            body.grid(row=5, column=0, sticky='nsew',pady=(8,0))
            body.rowconfigure(0, weight=1)
            body.columnconfigure(0, weight=1)
            tree = self.des_tabela = ttk.Treeview(body, columns=('processo','observacao','resultado'), selectmode='extended', show='tree headings')
            tree.heading('#0', text='',image=self.icone('box','#7189a4',17),command=self.des_marcar_todos)
            tree.column('#0', width=32, stretch=False)
            for key,title,width,minimum in [('processo','Processo',220,185),('observacao','Observação',230,180),('resultado','Resultado',400,250)]:
                tree.heading(key,text=title)
                tree.column(key,width=width,minwidth=minimum,anchor='center' if key!='resultado' else 'w')
            tree.grid(row=0, column=0, sticky='nsew')
            scroll = ttk.Scrollbar(body, orient='vertical', command=tree.yview)
            scroll.grid(row=0, column=1, sticky='ns')
            tree.configure(yscrollcommand=scroll.set)
            horizontal = ttk.Scrollbar(body, orient='horizontal', command=tree.xview)
            horizontal.grid(row=1, column=0, sticky='ew')
            tree.configure(xscrollcommand=horizontal.set)
            tree.tag_configure('alternada',background='#f6f9ff',foreground='#193650')
            tree.tag_configure('normal',background='#ffffff',foreground='#193650')
            tree.tag_configure('erro', foreground='#c13246', background='#fff5f5')
            tree.bind('<Button-1>', self.des_clique)
            tree.bind('<Control-a>', lambda e:self.des_marcar_todos())
            tree.bind('<Control-A>', lambda e:self.des_marcar_todos())
            tree.bind('<Double-1>', self.des_detalhe)
            tree.bind('<<TreeviewSelect>>',lambda e:self.root.after_idle(self.des_atualizar_visual))
            tree.bind('<Configure>',lambda e:self.root.after_idle(self.des_atualizar_visual))
            self.des_badges={}
            self._des_caixas_desenhadas={}
            bottom = ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,8))
            bottom.grid(row=6, column=0, sticky='ew', pady=(8,0))
            ttk.Label(bottom,textvariable=self.des_execucao,image=self.icone('folder',tamanho=18),compound='left',style='Desdobramento.White.TLabel').pack(side='left')
            self.des_resultados_botao=ttk.Button(bottom,text='Abrir resultados',image=self.icone('folder',tamanho=17),compound='left',command=self.des_abrir_resultados)
            self.des_resultados_botao.pack(side='right')
            self.des_modelo_botao=ttk.Button(bottom,text='Modelo Excel',image=self.icone('report',tamanho=17),compound='left',command=self.des_modelo)
            self.des_modelo_botao.pack(side='right',padx=6)
            config = self.caixa_ignorar_erros.master
            self._des_sidebar = []
            self._des_botoes = [(w,str(w.cget('text'))) for w in api['visitar_widgets'](config) if isinstance(w,ttk.Button) and str(w.cget('text')) in ('Calibrar imagens','Conferir planilha e ações')]
            self._des_pasta_label = None
            for widget in config.winfo_children():
                try:
                    text = str(widget.cget('text'))
                except tk.TclError:
                    continue
                if text == 'PDFs para juntada': self._des_pasta_label = widget
                if text in ('Abrir tela do SAJ ao iniciar','Ignorar erros'):
                    self._des_sidebar.append((widget, widget.pack_info()))
            self.des_juizes_botao=ttk.Button(toolbar,text='Juízes',command=self.des_editar_juizes)
            self.des_juizes_botao.pack(side='left',padx=4)
            self.botoes_navegacao['configuracoes'].configure(command=self.des_editar_juizes)
            self._des_pronto = True
            self.des_renderizar()
            self.root.after(100, self.des_poll)

        def des_editar_juizes(self):
            if self.executando or self.des_operando or self.rel_operando:
                messages.showinfo('Configurações','Aguarde o término da execução para editar os juízes.',parent=self.root);return
            from desdobramento_sem_transferencia.cadastro_juizes import carregar,salvar,validar
            caminho=self.des_config_dir/'juizes.json'
            try:nomes=carregar(caminho)
            except (ValueError,OSError) as exc:
                messages.showwarning('Cadastro de juízes',str(exc),parent=self.root);nomes=[]
            janela=tk.Toplevel(self.root);janela.title('Configurações · Juízes do Sisbajud');janela.geometry('650x480');janela.transient(self.root)
            quadro=ttk.Frame(janela,padding=16);quadro.pack(fill='both',expand=True)
            ttk.Label(quadro,text='Juízes para identificação na ordem',style='Section.TLabel').pack(anchor='w')
            ttk.Label(quadro,text='Adicione o nome completo. A lista fica salva neste computador.',wraplength=600).pack(anchor='w',pady=(5,10))
            lista=tk.Listbox(quadro,selectmode='extended',height=11,font=('Segoe UI',10),exportselection=False)
            lista.pack(fill='both',expand=True)
            for nome in nomes:lista.insert('end',nome)
            nome=tk.StringVar(master=janela)
            entrada=ttk.Entry(quadro,textvariable=nome);entrada.pack(fill='x',pady=10)
            botoes=ttk.Frame(quadro);botoes.pack(fill='x')
            def adicionar(evento=None):
                try:
                    dados=validar(list(lista.get(0,'end'))+[nome.get()]);lista.delete(0,'end')
                    for valor in dados:lista.insert('end',valor)
                    nome.set('');entrada.focus_set()
                except ValueError as exc:messages.showerror('Juízes',str(exc),parent=janela)
            def excluir():
                for i in reversed(lista.curselection()):lista.delete(i)
            def gravar():
                try:salvar(list(lista.get(0,'end')),caminho)
                except (ValueError,OSError) as exc:messages.showerror('Juízes',str(exc),parent=janela);return
                self.evento('log','Cadastro local de juízes salvo: '+str(lista.size())+' nomes.');janela.destroy()
            entrada.bind('<Return>',adicionar)
            ttk.Button(botoes,text='Adicionar',command=adicionar).pack(side='left')
            ttk.Button(botoes,text='Excluir selecionados',command=excluir).pack(side='left',padx=6)
            ttk.Button(botoes,text='Salvar lista',command=gravar).pack(side='right')
            ttk.Button(botoes,text='Cancelar',command=janela.destroy).pack(side='right',padx=6)
            ttk.Button(quadro,text='Calibração de imagens do SAJ',command=lambda:(janela.destroy(),self.calibrar_saj())).pack(anchor='w',pady=(12,0))
            janela.grab_set();entrada.focus_set()

        def calibrar_saj(self):
            return super().calibrar()

        def des_backend(self):
            caminho=str(api['BASE'])
            if caminho not in sys.path:sys.path.insert(0,caminho)
            try:
                from desdobramento_sem_transferencia import navegador,planilhas,servico
                return navegador,planilhas,servico
            except ImportError as exc:
                raise RuntimeError('Execute instalar_bibliotecas.bat na pasta principal para instalar as bibliotecas do desdobramento.') from exc

        def atualizar_opcoes(self):
            if not self._des_pronto:return super().atualizar_opcoes()
            if self._des_mudando or self.executando or self.des_operando or self.rel_operando:return
            desejado=self.sisbajud_vars['desdobrar'].get()
            if desejado and not any(v.get() for v in self.desdobrar_opcoes_vars.values()):self.desdobrar_opcoes_vars['resultado'].set(True)
            desbloqueio=self.desdobrar_opcoes_vars['desbloqueio'].get()
            nomes={'resultado':'Resultado','transferencia':'Transferência','desbloqueio':'Desbloqueio'}
            self.des_titulo.configure(text='Desdobrar ordem · '+' / '.join(nomes[k] for k,v in self.desdobrar_opcoes_vars.items() if v.get()))
            novas={k:v.get() for k,v in self.acoes_vars.items()}
            if self._des_modo and (any(novas.values()) or self.sisbajud_vars['relacionamento'].get()):desejado=False
            if desejado!=self._des_modo:
                self._des_mudando=True
                try:
                    if desejado:
                        if not self.salvar_edicao_codigo():
                            self.sisbajud_vars['desdobrar'].set(False);return
                        # Encerra apenas o modo de interface de relacionamento, preservando seus dados.
                        if self._rel_modo:
                            self.sisbajud_vars['relacionamento'].set(False)
                            super().atualizar_opcoes()
                        novas={k:v.get() for k,v in self.acoes_vars.items()}
                        self._des_saj=dict(planilha=self.planilha.get(),pasta=self.pasta.get(),conferencia=self.conferencia,
                            metricas=self.metricas,atual=self.atual.get(),estado=self.estado.get(),progresso=self.progresso['value'],
                            acoes=novas,sub={k:{n:v.get() for n,v in d.items()} for k,d in self.subopcoes_vars.items()})
                        self._des_modo=True
                        for k,var in self.sisbajud_vars.items():var.set(k=='desdobrar')
                        for w,text in self._des_botoes:w.configure(text='Conexão' if text=='Calibrar imagens' else 'Conferir planilha')
                        for var in self.acoes_vars.values():var.set(False)
                        for d in self.subopcoes_vars.values():
                            for var in d.values():var.set(False)
                        for var in self.grupos_vars.values():var.set(False)
                        self.planilha.set(self.des_entrada);self.pasta.set(self.des_destino)
                        self.metricas=self.des_metricas;self.conferencia=None
                        for widget in self._des_originais:widget.grid_remove()
                        self.des_frame.grid(row=0,column=0,rowspan=2,sticky='nsew')
                        for widget,_ in self._des_sidebar:widget.pack_forget()
                        if self._des_pasta_label:self._des_pasta_label.configure(text='Pasta de resultados e PDFs')
                        self.estado.set('Resultado: confira a planilha, o período e a conexão com Ordens Judiciais.')
                        self.des_renderizar()
                    else:
                        self.des_entrada=self.planilha.get();self.des_destino=self.pasta.get()
                        self._des_modo=False;self.sisbajud_vars['desdobrar'].set(False)
                        for v in self.desdobrar_opcoes_vars.values():v.set(False)
                        for w,text in self._des_botoes:w.configure(text=text)
                        saved=self._des_saj
                        self.planilha.set(saved['planilha']);self.pasta.set(saved['pasta'])
                        for k,v in saved['acoes'].items():self.acoes_vars[k].set(v or novas.get(k,False))
                        for k,d in saved['sub'].items():
                            for n,v in d.items():self.subopcoes_vars[k][n].set(v or self.subopcoes_vars[k][n].get())
                        for k in self.grupos_vars:self.sincronizar_grupo(k)
                        self.conferencia=saved['conferencia'];self.metricas=saved['metricas']
                        self.atual.set(saved['atual']);self.estado.set(saved['estado']);self.progresso['value']=saved['progresso']
                        self.des_frame.grid_remove()
                        for widget in self._des_originais:widget.grid()
                        anchor=self._des_sidebar[-1][0].master.winfo_children()[-1]
                        for widget,opts in self._des_sidebar:
                            opts=dict(opts);opts.pop('in',None);widget.pack(before=anchor,**opts)
                        if self._des_pasta_label:self._des_pasta_label.configure(text='PDFs para juntada')
                        # Permite entrar diretamente em Relacionamento após sair do desdobramento.
                        if self.sisbajud_vars['relacionamento'].get():super().atualizar_opcoes()
                    self.definir_executando(False);self.abas.select(0)
                finally:self._des_mudando=False
                return
            if self._des_modo:
                self.des_entrada=self.planilha.get();self.des_destino=self.pasta.get()
                self.des_dados=[];self.des_plano=[];self.des_falhas.clear();self.des_periodo_lote=None
                self.des_renderizar();self.definir_executando(False);return
            return super().atualizar_opcoes()

        def validar_acoes_disponiveis(self):
            if self._des_pronto and self._des_modo:
                if any(self.sisbajud_vars[k].get() for k in ('minutar','relacionamento')):
                    raise ValueError('Selecione somente Desdobrar ordem para executar esta rotina.')
                return
            return super().validar_acoes_disponiveis()

        def des_atualizar_periodo(self):
            idle=not self.executando and not self.des_operando
            self.des_sem_periodo_caixa.configure(state='normal' if idle else 'disabled')
            estado='normal' if idle and not self.des_sem_periodo.get() else 'disabled'
            for widget in (self.des_entrada_inicial,self.des_entrada_final):widget.configure(state=estado)

        def definir_executando(self, ativo):
            super().definir_executando(ativo)
            if self._des_pronto and self._des_modo:
                idle=not ativo and not self.des_operando
                if self.des_operando:
                    for widget in self.controles:widget.configure(state='disabled')
                for widget in (self.entrada_pasta,self.botao_pasta,self.des_abrir,self.des_verificar):widget.configure(state='normal' if idle else 'disabled')
                self.des_atualizar_periodo()
                self.des_combo.configure(state='readonly' if idle else 'disabled')
                for widget in (self.des_excluir,self.des_modelo_botao):widget.configure(state='normal' if idle else 'disabled')
                for widget in (self.btn_lote,self.btn_individual):widget.configure(state='normal' if idle and self.des_dados else 'disabled')
                self.atualizar_botao_retomar()

        def atualizar_botao_retomar(self):
            if not self._des_pronto or not self._des_modo:return super().atualizar_botao_retomar()
            estados={r['processo']:r['estado'] for r in self.des_dados}
            idle=not self.executando and not self.des_operando
            self.btn_retomar.configure(state='normal' if idle and any(estados.get(p) not in SUCESSOS for p in self.des_plano) else 'disabled')
            self.btn_retomar_erros.configure(state='normal' if idle and self.des_falhas else 'disabled')

        def atualizar_visual_periodicamente(self):
            if not self._des_pronto or not self._des_modo:return super().atualizar_visual_periodicamente()
            for name in ('badges_status','caixas_visuais'):
                for widget in getattr(self,name,{}).values():
                    if hasattr(widget,'place_forget'): widget.place_forget()
            self.des_atualizar_visual()
            self.percentual_visual.set(f'{float(self.progresso["value"]):.0f}%')
            self.root.after(180,self.atualizar_visual_periodicamente)

        def conferir(self):
            if not self._des_pronto or not self._des_modo:return super().conferir()
            if self.executando or self.des_operando:return
            try:
                self.validar_acoes_disponiveis()
                _,planilhas,_=self.des_backend()
                self.des_dados=planilhas.ler_planilha(self.planilha.get())
                self.des_entrada=self.planilha.get();self.des_destino=self.pasta.get()
                self.des_arquivo_conferido=self.planilha.get()
                self.des_plano=[];self.des_falhas.clear();self.des_periodo_lote=None
                self.des_metricas=api['MetricasExecucao']();self.metricas=self.des_metricas
                self.des_renderizar();self.definir_executando(False)
                self.estado.set('Planilha conferida. Informe o período, verifique a conexão e inicie o desdobramento.')
            except Exception as exc:messages.showerror('Desdobramento',str(exc),parent=self.root)

        def selecionar(self, variavel, diretorio):
            if not self._des_pronto or not self._des_modo:return super().selecionar(variavel,diretorio)
            caminho=dialogs.askdirectory(parent=self.root) if diretorio else dialogs.askopenfilename(parent=self.root,filetypes=[('Excel ou CSV','*.xlsx *.csv')])
            if caminho:variavel.set(caminho)

        def des_navegador(self, abrir=False):
            if self.executando or self.des_operando:return
            self.des_operando=True;self.definir_executando(False)
            endpoint=f'http://127.0.0.1:{self.des_porta}'
            def trabalho():
                try:
                    nav,_,_=self.des_backend()
                    if abrir:
                        info=nav.abrir_navegador(endpoint,self.rel_config_dir/'perfil_navegador')
                        self.des_fila.put(('mensagem',info))
                    else:self.des_fila.put(('abas',nav.listar_abas(endpoint)))
                except Exception as exc:self.des_fila.put(('mensagem',str(exc)))
                finally:self.des_fila.put(('livre',None))
            threading.Thread(target=trabalho,daemon=True).start()

        def iniciar(self,lote,retomar=False):
            if not self._des_pronto or not self._des_modo:return super().iniciar(lote,retomar)
            if self.executando or self.des_operando:return
            try:
                self.validar_acoes_disponiveis()
                _,_,servico=self.des_backend()
                from desdobramento_sem_transferencia.regras import periodo_valido
                periodo=('','') if self.des_sem_periodo.get() else (self.des_data_inicial.get().strip(),self.des_data_final.get().strip())
                if not self.des_sem_periodo.get():periodo_valido(*periodo)
                if not self.des_dados:raise ValueError('Confira a planilha antes de iniciar.')
                if self.planilha.get()!=self.des_arquivo_conferido:raise ValueError('A planilha mudou. Clique em Conferir planilha novamente.')
                mudou=self.des_periodo_lote is not None and self.des_periodo_lote!=periodo
                if mudou and (retomar or not lote):raise ValueError('O período mudou. Use Iniciar lote para consultar todos os processos com as novas datas.')
                if not self.pasta.get().strip():raise ValueError('Escolha a pasta de resultados e PDFs.')
                pasta=Path(self.pasta.get()).resolve();pasta.mkdir(parents=True,exist_ok=True)
                indices=set(self.des_tabela.selection());estados={r['processo']:r['estado'] for r in self.des_dados}
                if retomar=='erros':processos=set(self.des_falhas)
                elif retomar:processos={p for p in self.des_plano if estados.get(p) not in SUCESSOS}
                else:processos={r['processo'] for r in self.des_dados if lote or str(r['linha']) in indices}
                if hasattr(self,'ajustar_processos_continuacao'):
                    processos=self.ajustar_processos_continuacao(processos,retomar)
                if not processos:raise ValueError('Nenhum processo nessa seleção.')
                indice=self.des_combo.current()
                if not 0<=indice<len(self.des_abas):raise ValueError('Clique em Verificar conexão e escolha a aba de Ordens Judiciais.')
                identificador=self.des_abas[indice]['id']
                if mudou:
                    for r in self.des_dados:r.update(estado='PENDENTE',resultado='Pronto para consultar no novo período',observacao='',ordens=[],pdf='',pdfs=[])
                    self.des_metricas=api['MetricasExecucao']();self.metricas=self.des_metricas
                if not retomar:
                    self.des_plano=list(dict.fromkeys(r['processo'] for r in self.des_dados if r['processo'] in processos))
                    self.des_falhas.clear()
                self.des_periodo_lote=periodo
                self.des_config_dir.mkdir(parents=True,exist_ok=True)
                (self.des_config_dir/'preferencias.json').write_text(json.dumps(dict(pasta=str(pasta),porta=self.des_porta,data_inicial=self.des_data_inicial.get().strip(),data_final=self.des_data_final.get().strip(),sem_restricao_periodo=self.des_sem_periodo.get()),ensure_ascii=False),encoding='utf-8')
                dados=copy.deepcopy(self.des_dados)
                desbloquear=self.desdobrar_opcoes_vars['desbloqueio'].get()
                transferir=self.desdobrar_opcoes_vars['transferencia'].get()
                from desdobramento_sem_transferencia.cadastro_juizes import carregar
                juizes=carregar(self.des_config_dir/'juizes.json')
                if (desbloquear or transferir) and not juizes:raise ValueError('Cadastre pelo menos um juiz em Configurações.')
                extras=dict(rotina_integrada=True,desbloquear_irrisorios=desbloquear,transferir_valores=transferir,juizes=juizes,encaminhar_aprovacao=True,exportar_resultado=self.desdobrar_opcoes_vars['resultado'].get())
            except Exception as exc:messages.showerror('Preparação',str(exc),parent=self.root);return
            self.parar.clear();self.retomando=bool(retomar);self.definir_executando(True);self.retomando=False
            self.estado.set('Executando as funções selecionadas do desdobramento...')
            def trabalho():
                retorno=None
                try:
                    retorno=servico.executar_sessao(f'http://127.0.0.1:{self.des_porta}',identificador,dados,pasta,
                        processos=processos,periodo=periodo,cancelar=self.parar.is_set,evento=lambda t,d:self.des_fila.put((t,d)),**extras)
                except Exception as exc:self.des_fila.put(('mensagem','Erro de execução: '+str(exc)))
                finally:self.des_fila.put(('fim',(retorno,time.monotonic())))
            threading.Thread(target=trabalho,daemon=True).start()

        def des_revisar_desbloqueio(self,plano):
            pedido=dict(plano=plano,concluido=threading.Event(),resposta='parar')
            self.des_fila.put(('revisao_desbloqueio',pedido))
            while not pedido['concluido'].wait(.1):
                if self.parar.is_set():return 'parar'
            return pedido['resposta']

        def des_mostrar_revisao(self,pedido):
            if self.parar.is_set():pedido['concluido'].set();return
            self.root.deiconify()
            plano=pedido['plano'];janela=tk.Toplevel(self.root)
            janela.title('Revisar desbloqueio desta ordem');janela.geometry('900x520');janela.transient(self.root)
            quadro=ttk.Frame(janela,padding=14);quadro.pack(fill='both',expand=True)
            ttk.Label(quadro,text='Revise os dados antes de protocolar o desbloqueio',style='Section.TLabel').pack(anchor='w')
            resumo='Processo: '+plano['processo']+'\nProtocolo: '+plano['protocolo']+'\nJuiz: '+plano['juiz']+'\nBloqueio original: R$ '+plano['bloqueado']
            ttk.Label(quadro,text=resumo,justify='left',wraplength=850).pack(anchor='w',pady=12)
            painel_contas=ttk.Frame(quadro);painel_contas.pack(fill='both',expand=True)
            painel_contas.rowconfigure(0,weight=1);painel_contas.columnconfigure(0,weight=1)
            tabela=ttk.Treeview(painel_contas,columns=('parte','banco','valor'),show='headings',height=9)
            for k,t,w in (('parte','Executado',340),('banco','Instituição',300),('valor','Ação',140)):
                tabela.heading(k,text=t);tabela.column(k,width=w,anchor='w')
            for conta in plano['contas']:tabela.insert('','end',values=(conta['executado'],conta['banco'],'Desbloquear valor'))
            tabela.grid(row=0,column=0,sticky='nsew');scroll=ttk.Scrollbar(painel_contas,orient='vertical',command=tabela.yview);scroll.grid(row=0,column=1,sticky='ns');tabela.configure(yscrollcommand=scroll.set)
            ttk.Label(quadro,text='A aprovação vale somente para esta ordem e estes valores. A senha permanece no Sisbajud.',wraplength=850).pack(anchor='w',pady=10)
            botoes=ttk.Frame(quadro);botoes.pack(fill='x')
            def decidir(resposta):
                pedido['resposta']=resposta;pedido['concluido'].set();janela.grab_release();janela.destroy()
            ttk.Button(botoes,text='Parar lote',command=lambda:decidir('parar')).pack(side='left')
            ttk.Button(botoes,text='Pular esta ordem',command=lambda:decidir('pular')).pack(side='left',padx=8)
            ttk.Button(botoes,text='Aprovar e protocolar esta ordem',command=lambda:decidir(plano['assinatura'])).pack(side='right')
            janela.protocol('WM_DELETE_WINDOW',lambda:decidir('parar'));janela.grab_set()

        def des_renderizar(self):
            existentes=set(self.des_tabela.get_children());selecionados=set(self.des_tabela.selection())
            for r in self.des_dados:
                iid=str(r['linha']);estado=r['estado']
                opts=dict(text='',image=self.icone('box_checked' if iid in selecionados else 'box','#0876dc' if iid in selecionados else '#a1afc2',17),
                    values=(r['processo'],r.get('observacao',''),r['resultado']),tags=('erro' if estado=='ERRO' else 'alternada' if int(r['linha'])%2 else 'normal',))
                if iid in existentes:self.des_tabela.item(iid,**opts)
                else:self.des_tabela.insert('','end',iid=iid,**opts)
            ids={str(r['linha']) for r in self.des_dados}
            for iid in existentes-ids:self.des_tabela.delete(iid)
            unicos={r['processo']:r for r in self.des_dados}
            concluidos=sum(r['estado'] in SUCESSOS for r in unicos.values())
            pendentes=sum(r['estado'] in ('ERRO','AGUARDANDO','INTERROMPIDO','PAUSADO') for r in unicos.values())
            pdfs=len({p for r in unicos.values() for p in r.get('pdfs',[])})
            for widget,texto in zip(self.des_cards,(f'{len(unicos)} processos',f'{concluidos} concluídos',f'{pendentes} com pendência',f'{pdfs} PDFs salvos')):widget.configure(text=texto)
            self.root.after_idle(self.des_atualizar_visual)
            if self._des_modo:
                total=len(self.des_plano)
                feitos=sum(unicos[p]['estado'] in SUCESSOS for p in self.des_plano if p in unicos)
                self.progresso['value']=100*feitos/total if total else 0
                self.atual.set(f'{feitos}/{total} processos concluídos' if total else 'Aguardando consulta')

        def des_atualizar_visual(self):
            if not self._des_pronto or not self.des_tabela.winfo_ismapped():return
            tree=self.des_tabela
            selecionados=set(tree.selection());ids=tree.get_children()
            tree.heading('#0',image=self.icone('box_checked' if ids and len(selecionados)==len(ids) else 'box','#7189a4',17))
            self._des_caixas_desenhadas={i:v for i,v in self._des_caixas_desenhadas.items() if i in ids}
            for iid in ids:
                marcado=iid in selecionados
                if self._des_caixas_desenhadas.get(iid) is not marcado:
                    tree.item(iid,image=self.icone('box_checked' if marcado else 'box','#0876dc' if marcado else '#a1afc2',17))
                    self._des_caixas_desenhadas[iid]=marcado
            visiveis={tree.identify_row(y) for y in range(25,max(25,tree.winfo_height()),12)}-{''}
            for iid in tuple(self.des_badges):
                if iid not in visiveis or not tree.exists(iid):self.des_badges.pop(iid).destroy()
            for iid in visiveis:
                status=tree.set(iid,'observacao')
                if not status or any(v not in CLASSIFICACOES for v in status.split('/')):
                    if iid in self.des_badges:self.des_badges.pop(iid).destroy()
                    continue
                caixa=tree.bbox(iid,'observacao')
                if not caixa:continue
                x,y,w,h=caixa
                # Hide when horizontally outside its column viewport.
                if x<32 or x+w>tree.winfo_width():
                    if iid in self.des_badges:self.des_badges[iid].place_forget()
                    continue
                if iid not in self.des_badges:
                    badge=tk.Canvas(tree,bd=0,highlightthickness=0,cursor='hand2')
                    badge.bind('<Button-1>',lambda e,i=iid:self.des_selecionar_badge(e,i))
                    badge.bind('<Double-1>',self.des_detalhe)
                    self.des_badges[iid]=badge
                badge=self.des_badges[iid]
                from desdobramento_sem_transferencia.apresentacao import cor_classificacao
                cor,fundo=cor_classificacao(status)
                bg='#dcecff' if iid in selecionados else '#f6f9ff' if 'alternada' in tree.item(iid,'tags') else '#ffffff'
                bw,bh=max(20,w-4),max(20,h-4)
                aparencia=(status,bg,bw,bh)
                if getattr(badge,'_aparencia',None)!=aparencia:
                    badge.configure(width=bw,height=bh,bg=bg);badge.delete('all')
                    badge.create_polygon(0,8,8,0,bw-8,0,bw,8,bw,bh-8,bw-8,bh,8,bh,0,bh-8,smooth=True,fill=fundo,outline='')
                    badge.create_text(bw//2,bh//2,text=status,font=('Segoe UI',8,'bold'),fill=cor)
                    badge._aparencia=aparencia
                badge.place(x=x+(w-bw)//2,y=y+(h-bh)//2);badge.tk.call('raise',badge._w)

        def des_selecionar_badge(self,event,iid):
            if self.executando:return 'break'
            tree=self.des_tabela;ids=list(tree.get_children())
            if event.state&4:
                if iid in tree.selection():tree.selection_remove(iid)
                else:tree.selection_add(iid)
            elif event.state&1 and tree.focus() in ids:
                a,b=sorted((ids.index(tree.focus()),ids.index(iid)));tree.selection_set(ids[a:b+1])
            else:tree.selection_set(iid)
            tree.focus(iid);self.des_atualizar_visual()
            return 'break'

        def des_clique(self,event):
            if self.executando:return 'break'
            if self.des_tabela.identify_column(event.x)=='#0':
                iid=self.des_tabela.identify_row(event.y)
                if iid:
                    if iid in self.des_tabela.selection():self.des_tabela.selection_remove(iid)
                    else:self.des_tabela.selection_add(iid)
                    self.des_renderizar();return 'break'
            self.root.after_idle(self.des_renderizar)

        def des_marcar_todos(self):
            if not self.executando:
                ids=self.des_tabela.get_children()
                if len(self.des_tabela.selection())==len(ids):self.des_tabela.selection_remove(ids)
                else:self.des_tabela.selection_set(ids)
                self.des_renderizar()
            return 'break'

        def des_detalhe(self,event=None):
            ids=set(self.des_tabela.selection())
            texto='\n\n'.join(r['processo']+': '+r['resultado']+'\n'+'\n'.join(o.get('protocolo','')+': '+o.get('detalhe','') for o in r.get('ordens',[]))+'\n'+'\n'.join(str(p) for p in r.get('pdfs',[])) for r in self.des_dados if str(r['linha']) in ids)
            if texto:messages.showinfo('Detalhamento das ordens',texto,parent=self.root)

        def excluir_selecionados(self):
            if not self._des_pronto or not self._des_modo:return super().excluir_selecionados()
            if self.executando:return
            ids=set(self.des_tabela.selection())
            self.des_dados=[r for r in self.des_dados if str(r['linha']) not in ids]
            existentes={r['processo'] for r in self.des_dados}
            self.des_plano=[p for p in self.des_plano if p in existentes];self.des_falhas.intersection_update(existentes)
            self.des_renderizar();self.definir_executando(False)

        def des_poll(self):
            try:
                while True:
                    tipo,dados=self.des_fila.get_nowait()
                    if tipo=='revisao_desbloqueio':self.des_mostrar_revisao(dados)
                    elif tipo=='log':self.evento('log',str(dados))
                    elif tipo in ('mensagem','fase'):self.estado.set(str(dados))
                    elif tipo=='pasta':
                        self.des_pasta_atual=str(dados);self.des_execucao.set('Execução atual: '+Path(dados).name)
                    elif tipo=='linhas':
                        self.des_dados=dados
                        self.des_falhas={r['processo'] for r in dados if r['estado']=='ERRO' and r['processo'] in self.des_plano}
                        for r in dados:
                            if r['processo'] not in self.des_plano:continue
                            texto='Concluído' if r['estado'] in SUCESSOS else 'Erro' if r['estado']=='ERRO' else r['estado']
                            self.metricas.registrar('linha',(r['processo'],texto),time.monotonic())
                        self.des_renderizar()
                    elif tipo=='abas':
                        self.des_abas=dados;self.des_combo['values']=[f'{v["titulo"]} — {v["url"]}' for v in dados]
                        if len(dados)==1:self.des_combo.current(0)
                        else:self.des_aba.set('')
                        self.des_conexao.set('●  Conectado' if dados else 'Faça login e abra Ordens Judiciais')
                        self.des_indicador.configure(foreground='#269852' if dados else '#71839a')
                    elif tipo=='livre':self.des_operando=False;self.definir_executando(False)
                    elif tipo=='fim':
                        if hasattr(self,'encerramento_execucao'):self.encerramento_execucao(dados[0])
                        retorno,instante=dados;self.metricas.encerrar(instante);self.definir_executando(False)
                        self.estado.set('Desdobramento finalizado: '+str(retorno['motivo']) if retorno else 'Execução interrompida. Consulte o Histórico.')
                        self.root.deiconify()
            except queue.Empty:pass
            self.root.after(100,self.des_poll)

        def exportar_relatorio(self):
            if not self._des_pronto or not self._des_modo:return super().exportar_relatorio()
            if self.executando or not self.des_dados:return
            caminho=dialogs.asksaveasfilename(parent=self.root,defaultextension='.xlsx',initialfile='resultado_desdobramento.xlsx',filetypes=[('Excel','*.xlsx')])
            if caminho:
                caminho=str(Path(caminho).with_suffix('.xlsx'))
                try:
                    if any(v and Path(caminho).resolve()==Path(v).resolve() for v in (self.planilha.get(),self.des_arquivo_conferido)):raise ValueError('Escolha outro arquivo para preservar a entrada.')
                    self.des_backend()[1].exportar_excel(caminho,self.des_dados)
                    self.estado.set('Relatório exportado.')
                except Exception as exc:messages.showerror('Exportação',str(exc),parent=self.root)

        def des_modelo(self):
            if self.executando:return
            caminho=dialogs.asksaveasfilename(parent=self.root,defaultextension='.xlsx',initialfile='modelo_desdobramento.xlsx',filetypes=[('Excel','*.xlsx')])
            if caminho:
                caminho=str(Path(caminho).with_suffix('.xlsx'))
                try:
                    if any(v and Path(caminho).resolve()==Path(v).resolve() for v in (self.planilha.get(),self.des_arquivo_conferido)):raise ValueError('Escolha outro arquivo para preservar a entrada.')
                    self.des_backend()[1].modelo_excel(caminho)
                except Exception as exc:messages.showerror('Modelo Excel',str(exc),parent=self.root)

        def des_abrir_resultados(self):
            if self.des_pasta_atual:
                if os.name=='nt':os.startfile(self.des_pasta_atual)
                else:self.estado.set('Resultados: '+self.des_pasta_atual)

        def calibrar(self):
            if self._des_pronto and self._des_modo:
                messages.showinfo('Desdobramento','Esta rotina usa o navegador. Abra Ordens Judiciais no Sisbajud e clique em Verificar conexão.',parent=self.root)
                return
            return super().calibrar()

    return AplicativoComDesdobramento
