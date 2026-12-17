"""Interface do relacionamento; mantém os motores e a tabela SAJ independentes."""
import copy
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path
from relacionamento_bancario.planilhas import concluido

SUCESSOS = {'COM RELACIONAMENTO', 'SEM RELACIONAMENTO', 'NOME VALIDADO', 'NOME DIVERGENTE'}


def criar_aplicativo(base, api):
    tk, ttk = api['tk'], api['principal'].ttk
    dialogs, messages = api['principal'].filedialog, api['principal'].messagebox

    class AplicativoComRelacionamento(base):
        def __init__(self, *args, **kwargs):
            self._rel_pronto = False
            self._rel_modo = False
            self._rel_mudando = False
            super().__init__(*args, **kwargs)
            self.consulta_relacionamento=tk.BooleanVar(master=self.root,value=True)
            self.consulta_nome=tk.BooleanVar(master=self.root,value=False)
            for titulo,var in (('Relacionamento',self.consulta_relacionamento),('Conferir nome',self.consulta_nome)):
                def alternar(v=var):v.set(not v.get());self.consulta_alterada()
                w=tk.Button(self.linhas_funcoes['relacionamento'],text=titulo,command=alternar,compound='left',bg='#ffffff',fg='#193650',activebackground='#e5f0ff',relief='flat',bd=0,cursor='hand2',font=('Segoe UI',9),anchor='w')
                def atualizar_caixa(*args,v=var,botao=w):botao.configure(image=self.icone('box_checked' if v.get() else 'box','#0876dc' if v.get() else '#a1afc2',16))
                var.trace_add('write',atualizar_caixa);atualizar_caixa()
                w.grid(row=1 if titulo=='Relacionamento' else 2,column=1,columnspan=2,sticky='w')
                self.controles.append(w)
            self.rel_dados = []
            self.rel_fila = queue.SimpleQueue()
            self.rel_abas = []
            self.rel_historicos = []
            self.rel_plano = []
            self.rel_falhas = set()
            self.rel_pasta_atual = ''
            self.rel_entrada = ''
            self.rel_destino = ''
            self.rel_operando = False
            self.rel_metricas = api['MetricasExecucao']()
            self.rel_config_dir = Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.config'))) / 'RoboSisbajudRelacionamento'
            try:
                cfg = json.loads((self.rel_config_dir/'preferencias.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                cfg = {}
            self.rel_destino = cfg.get('pasta', '')
            self.rel_porta = int(cfg.get('porta', 9223))
            self.rel_conexao = tk.StringVar(master=self.root, value='Navegador desconectado')
            self.rel_resumo = tk.StringVar(master=self.root)
            self.rel_execucao = tk.StringVar(master=self.root, value='Execução atual: —')
            self.rel_aba = tk.StringVar(master=self.root)
            tab = self.abas.nametowidget(self.abas.tabs()[0])
            self._rel_originais = list(tab.winfo_children())
            frame = self.rel_frame = ttk.Frame(tab, padding=8)
            frame.columnconfigure(0, weight=1)
            frame.rowconfigure(4, weight=1)
            style=ttk.Style(self.root)
            style.configure('Relacionamento.White.TLabel',background='#ffffff',foreground='#193650',font=('Segoe UI',9))
            style.configure('Relacionamento.TCombobox',fieldbackground='#ffffff',background='#ffffff',foreground='#193650',padding=(8,5),arrowsize=14)
            style.map('Relacionamento.TCombobox',fieldbackground=[('readonly','#ffffff')],selectbackground=[('readonly','#ffffff')],selectforeground=[('readonly','#193650')])
            toolbar = ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,8))
            toolbar.grid(row=0, column=0, sticky='ew')
            self.rel_abrir = ttk.Button(toolbar, text='Abrir navegador', image=self.icone('globe',tamanho=17),compound='left',command=lambda:self.rel_navegador(True))
            self.rel_abrir.pack(side='left')
            self.rel_verificar = ttk.Button(toolbar, text='Verificar conexão',image=self.icone('retry',tamanho=17),compound='left',command=self.rel_navegador)
            self.rel_verificar.pack(side='left', padx=6)
            self.rel_indicador=ttk.Label(toolbar,textvariable=self.rel_conexao,style='Relacionamento.White.TLabel')
            self.rel_indicador.pack(side='right',padx=(8,0))
            seletor=ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,0,10,8))
            seletor.grid(row=1,column=0,sticky='ew');seletor.columnconfigure(0,weight=1)
            self.rel_combo = ttk.Combobox(seletor, textvariable=self.rel_aba, state='readonly',style='Relacionamento.TCombobox',font=('Segoe UI',9))
            self.rel_combo.grid(row=0, column=0, sticky='ew')
            summary = self.rel_summary = ttk.Frame(frame,style='Sidebar.TFrame',padding=(8,5))
            summary.grid(row=2,column=0,sticky='ew',pady=(8,0))
            self.rel_cards=[];self.rel_legendas=[]
            for i,(icone,cor,subtitulo) in enumerate((('layers','#1675cb','Total da lista'),('check','#269852','Prontos para execução'),('relationship','#1675cb','Consulta concluída'),('file','#269852','Certidões salvas'))):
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
                self.rel_cards.append(title);self.rel_legendas.append(sub)
            self.rel_nomes_resumo=ttk.Label(summary,style='Relacionamento.White.TLabel',foreground='#1675cb',font=('Segoe UI',9,'bold'))
            self.rel_nomes_resumo.grid(row=1,column=0,columnspan=4,sticky='w',padx=8,pady=(5,2))
            actions=ttk.Frame(frame,style='Sidebar.TFrame',padding=(8,4,8,8))
            actions.grid(row=3,column=0,sticky='ew')
            self.rel_proporcao=ttk.Label(actions,text='Proporção: 0,00%',style='Relacionamento.White.TLabel',font=('Segoe UI',10,'bold'),foreground='#1675cb')
            self.rel_proporcao.pack(side='left',padx=(4,10))
            ttk.Label(actions,text='Sem relacionamento / total da lista',style='Relacionamento.White.TLabel').pack(side='left')
            self.rel_excluir=ttk.Button(actions,text='Remover da lista',image=self.icone('trash',tamanho=17),compound='left',command=self.excluir_selecionados)
            self.rel_excluir.pack(side='right')
            body = ttk.Frame(frame)
            body.grid(row=4, column=0, sticky='nsew',pady=(8,0))
            body.rowconfigure(0, weight=1)
            body.columnconfigure(0, weight=1)
            tree = self.rel_tabela = ttk.Treeview(body, columns=('processo','documento','nome_esperado','relacionamento','nome','resultado','nome_encontrado'), selectmode='extended', show='tree headings')
            tree.heading('#0', text='',image=self.icone('box','#7189a4',17),command=self.rel_marcar_todos)
            tree.column('#0', width=32, stretch=False)
            for key,title,width,minimum in [('processo','Processo',205,185),('documento','Documento do executado',190,185),('nome_esperado','Nome da planilha',220,140),('relacionamento','Relacionamento',190,160),('nome','Nome',190,160),('resultado','Detalhes',260,180),('nome_encontrado','Nome no Sisbajud',220,140)]:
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
            tree.tag_configure('divergente',foreground='#9a6000',background='#fff8e7')
            tree.tag_configure('erro', foreground='#c13246', background='#fff5f5')
            tree.bind('<Button-1>', self.rel_clique)
            tree.bind('<Control-a>', lambda e:self.rel_marcar_todos())
            tree.bind('<Control-A>', lambda e:self.rel_marcar_todos())
            if str(api['BASE']) not in sys.path:sys.path.insert(0,str(api['BASE']))
            from relacionamento_bancario.edicao import EditorTabela
            self.rel_editor=EditorTabela(tree,self.rel_salvar_edicao,lambda:not self.executando and not self.rel_operando,self.rel_detalhe)
            tree.bind('<<TreeviewSelect>>',lambda e:self.root.after_idle(self.rel_atualizar_visual))
            tree.bind('<Configure>',lambda e:self.root.after_idle(self.rel_atualizar_visual))
            self.rel_badges={}
            self._rel_caixas_desenhadas={}
            bottom = ttk.Frame(frame,style='Sidebar.TFrame',padding=(10,8))
            bottom.grid(row=5, column=0, sticky='ew', pady=(8,0))
            ttk.Label(bottom,textvariable=self.rel_execucao,image=self.icone('folder',tamanho=18),compound='left',style='Relacionamento.White.TLabel').pack(side='left')
            self.rel_resultados_botao=ttk.Button(bottom,text='Abrir resultados',image=self.icone('folder',tamanho=17),compound='left',command=self.rel_abrir_resultados)
            self.rel_resultados_botao.pack(side='right')
            config = self.caixa_ignorar_erros.master
            self._rel_sidebar = []
            self._rel_botoes = [(w,str(w.cget('text'))) for w in api['visitar_widgets'](config) if isinstance(w,ttk.Button) and str(w.cget('text')) in ('Calibrar imagens','Conferir planilha e ações')]
            self._rel_pasta_label = None
            for widget in config.winfo_children():
                try:
                    text = str(widget.cget('text'))
                except tk.TclError:
                    continue
                if text == 'PDFs para juntada': self._rel_pasta_label = widget
                if text in ('Abrir tela do SAJ ao iniciar','Ignorar erros'):
                    self._rel_sidebar.append((widget, widget.pack_info()))
            self._rel_pronto = True
            self.rel_renderizar()
            self.root.after(100, self.rel_poll)

        def consulta_alterada(self):
            if not self.executando:
                self.sisbajud_vars['relacionamento'].set(self.consulta_nome.get() or self.consulta_relacionamento.get())
                self.atualizar_opcoes()
                self.rel_dados=[];self.rel_plano=[];self.rel_historicos=[]
                self.estado.set('Opções alteradas. Confira a planilha novamente.')
                self.rel_renderizar()

        def rel_backend(self):
            caminho = str(api['BASE'])
            if caminho not in sys.path: sys.path.insert(0, caminho)
            try:
                from relacionamento_bancario import navegador, planilhas, servico
                return navegador, planilhas, servico
            except ImportError as exc:
                raise RuntimeError('Execute instalar_bibliotecas.bat na pasta principal para instalar as bibliotecas da consulta de relacionamento.') from exc

        def atualizar_opcoes(self):
            if not self._rel_pronto: return super().atualizar_opcoes()
            if self._rel_mudando or self.executando or self.rel_operando: return
            desejado = self.sisbajud_vars['relacionamento'].get()
            # Ao marcar uma ação SAJ, volta ao conjunto anteriormente selecionado.
            novas = {k:v.get() for k,v in self.acoes_vars.items()}
            if self._rel_modo and any(novas.values()): desejado = False
            if desejado != self._rel_modo:
                self.rel_editor.cancelar()
                self._rel_mudando = True
                try:
                    if desejado:
                        if not self.salvar_edicao_codigo():
                            self.sisbajud_vars['relacionamento'].set(False)
                            return
                        self._rel_saj = dict(planilha=self.planilha.get(), pasta=self.pasta.get(), conferencia=self.conferencia,
                            metricas=self.metricas, atual=self.atual.get(), estado=self.estado.get(), progresso=self.progresso['value'],
                            acoes=novas, sub={k:{n:v.get() for n,v in d.items()} for k,d in self.subopcoes_vars.items()})
                        self._rel_modo = True
                        for w,text in self._rel_botoes:w.configure(text='Conexão' if text=='Calibrar imagens' else 'Conferir planilha')
                        for var in self.acoes_vars.values(): var.set(False)
                        for d in self.subopcoes_vars.values():
                            for var in d.values(): var.set(False)
                        for var in self.grupos_vars.values(): var.set(False)
                        self.planilha.set(self.rel_entrada); self.pasta.set(self.rel_destino)
                        self.metricas = self.rel_metricas
                        self.conferencia = None
                        for widget in self._rel_originais: widget.grid_remove()
                        self.rel_frame.grid(row=0,column=0,rowspan=2,sticky='nsew')
                        for widget,_ in self._rel_sidebar: widget.pack_forget()
                        if self._rel_pasta_label: self._rel_pasta_label.configure(text='Pasta de resultados e certidões')
                        self.estado.set('Relacionamento: abra o navegador, faça login e confira a planilha.')
                        self.atual.set('Aguardando consulta'); self.progresso['value']=0
                    else:
                        self.rel_entrada=self.planilha.get(); self.rel_destino=self.pasta.get()
                        self._rel_modo=False
                        for w,text in self._rel_botoes:w.configure(text=text)
                        self.sisbajud_vars['relacionamento'].set(False)
                        saved=self._rel_saj
                        self.planilha.set(saved['planilha']); self.pasta.set(saved['pasta'])
                        for k,v in saved['acoes'].items(): self.acoes_vars[k].set(v or novas.get(k,False))
                        for k,d in saved['sub'].items():
                            for n,v in d.items(): self.subopcoes_vars[k][n].set(v or self.subopcoes_vars[k][n].get())
                        for k in self.grupos_vars: self.sincronizar_grupo(k)
                        self.conferencia=saved['conferencia']; self.metricas=saved['metricas']
                        self.atual.set(saved['atual']); self.estado.set(saved['estado']); self.progresso['value']=saved['progresso']
                        self.rel_frame.grid_remove()
                        for widget in self._rel_originais: widget.grid()
                        anchor=self._rel_sidebar[-1][0].master.winfo_children()[-1]
                        for widget,opts in self._rel_sidebar:
                            opts.pop('in',None); widget.pack(before=anchor,**opts)
                        if self._rel_pasta_label:self._rel_pasta_label.configure(text='PDFs para juntada')
                    self.definir_executando(False)
                    self.abas.select(0)
                finally: self._rel_mudando=False
                return
            if self._rel_modo:
                for r in self.rel_dados:r.update(consulta_nome=self.consulta_nome.get(),consulta_relacionamento=self.consulta_relacionamento.get())
                if self.consulta_nome.get() and any(not r.get('nome_esperado','').strip() for r in self.rel_dados):raise ValueError('Inclua a coluna Nome do executado, preenchida em todas as linhas.')
                self.rel_entrada=self.planilha.get(); self.rel_destino=self.pasta.get()
                self.rel_dados=[]; self.rel_plano=[]; self.rel_historicos=[]; self.rel_falhas.clear()
                self.rel_renderizar(); self.definir_executando(False)
                return
            return super().atualizar_opcoes()

        def validar_acoes_disponiveis(self):
            if self._rel_pronto and self._rel_modo:
                if not (self.consulta_nome.get() or self.consulta_relacionamento.get()):raise ValueError('Selecione Relacionamento e/ou Conferir nome.')
                if any(self.sisbajud_vars[k].get() for k in ('minutar','desdobrar')):
                    raise ValueError('Selecione somente Verificar relacionamento. As demais rotinas Sisbajud permanecem em preparação.')
                return
            return super().validar_acoes_disponiveis()

        def definir_executando(self, ativo):
            super().definir_executando(ativo)
            if self._rel_pronto and self._rel_modo:
                idle=not ativo and not self.rel_operando
                if self.rel_operando:
                    for widget in self.controles:widget.configure(state='disabled')
                for widget in (self.entrada_pasta,self.botao_pasta,self.rel_abrir,self.rel_verificar):widget.configure(state='normal' if idle else 'disabled')
                self.rel_combo.configure(state='readonly' if idle else 'disabled')
                for widget in (self.rel_excluir,):widget.configure(state='normal' if idle else 'disabled')
                for widget in (self.btn_lote,self.btn_individual):widget.configure(state='normal' if idle and self.rel_dados else 'disabled')
                self.atualizar_botao_retomar()

        def atualizar_botao_retomar(self):
            if not self._rel_pronto or not self._rel_modo:return super().atualizar_botao_retomar()
            statuses={r['processo']:r['resultado'] if concluido(r) else 'PENDENTE' for r in self.rel_dados}
            idle=not self.executando and not self.rel_operando
            self.btn_retomar.configure(state='normal' if idle and any(statuses.get(p) not in SUCESSOS for p in self.rel_plano) else 'disabled')
            self.btn_retomar_erros.configure(state='normal' if idle and self.rel_falhas else 'disabled')

        def atualizar_visual_periodicamente(self):
            if not self._rel_pronto or not self._rel_modo:return super().atualizar_visual_periodicamente()
            for name in ('badges_status','caixas_visuais'):
                for widget in getattr(self,name,{}).values():
                    if hasattr(widget,'place_forget'): widget.place_forget()
            self.rel_atualizar_visual()
            self.percentual_visual.set(f'{float(self.progresso["value"]):.0f}%')
            self.root.after(180,self.atualizar_visual_periodicamente)

        def conferir(self):
            if not self._rel_pronto or not self._rel_modo:return super().conferir()
            if self.executando or self.rel_operando:return
            try:
                self.validar_acoes_disponiveis()
                _,planilhas,_=self.rel_backend()
                self.rel_editor.cancelar()
                self.rel_dados=planilhas.ler_planilha(self.planilha.get())
                for r in self.rel_dados:r.update(consulta_nome=self.consulta_nome.get(),consulta_relacionamento=self.consulta_relacionamento.get())
                if self.consulta_nome.get() and any(not r.get('nome_esperado','').strip() for r in self.rel_dados):raise ValueError('Inclua a coluna Nome do executado, preenchida em todas as linhas.')
                self.rel_entrada=self.planilha.get(); self.rel_destino=self.pasta.get()
                self.rel_plano=[];self.rel_falhas.clear();self.rel_historicos=[]
                self.rel_metricas=api['MetricasExecucao']();self.metricas=self.rel_metricas
                try:
                    from relacionamento_bancario.servico import recuperar_execucao
                    recuperada=recuperar_execucao(self.pasta.get(),self.rel_dados)
                    if recuperada:
                        self.rel_plano=recuperada['processos'];self.rel_historicos=[recuperada['registro']]
                        self.rel_pasta_atual=recuperada['pasta']
                        self.rel_execucao.set('Execução recuperada: '+Path(self.rel_pasta_atual).name)
                        self.rel_falhas={r['processo'] for r in self.rel_dados if r['resultado'].startswith('ERRO') or r['resultado'] in ('CPF/CNPJ INVÁLIDO','CPF/CNPJ INEXISTENTE','LIMITE DE TENTATIVAS','LIMITE DE REQUISICOES')}
                except (OSError,ValueError) as exc:
                    recuperada=None;self.evento('log','Não foi possível recuperar o histórico: '+str(exc))
                self.rel_renderizar(); self.definir_executando(False)
                self.estado.set('Progresso recuperado. Use Retomar lote/Retomar erros ou Iniciar lote para uma nova consulta.' if recuperada else 'Planilha conferida. Verifique a conexão e inicie a consulta.')
            except Exception as exc:messages.showerror('Relacionamento',str(exc),parent=self.root)

        def selecionar(self, variavel, diretorio):
            if not self._rel_pronto or not self._rel_modo:return super().selecionar(variavel,diretorio)
            caminho=dialogs.askdirectory(parent=self.root) if diretorio else dialogs.askopenfilename(parent=self.root,filetypes=[('Excel ou CSV','*.xlsx *.csv')])
            if caminho:variavel.set(caminho)

        def rel_navegador(self, abrir=False):
            if self.executando or self.rel_operando:return
            self.rel_operando=True;self.definir_executando(False)
            endpoint=f'http://127.0.0.1:{self.rel_porta}'
            def trabalho():
                try:
                    nav,_,_=self.rel_backend()
                    if abrir:
                        info=nav.abrir_navegador(endpoint,self.rel_config_dir/'perfil_navegador')
                        self.rel_fila.put(('mensagem',info))
                    else:self.rel_fila.put(('abas',nav.listar_abas(endpoint)))
                except Exception as exc:self.rel_fila.put(('mensagem',str(exc)))
                finally:self.rel_fila.put(('livre',None))
            threading.Thread(target=trabalho,daemon=True).start()

        def iniciar(self,lote,retomar=False):
            if not self._rel_pronto or not self._rel_modo:return super().iniciar(lote,retomar)
            if self.executando or self.rel_operando:return
            self.rel_editor.salvar()
            try:
                self.validar_acoes_disponiveis()
                _,_,servico=self.rel_backend()
                if not self.rel_dados:raise ValueError('Confira a planilha antes de iniciar.')
                if not self.pasta.get().strip():raise ValueError('Escolha a pasta de resultados e certidões.')
                pasta=Path(self.pasta.get()).resolve();pasta.mkdir(parents=True,exist_ok=True)
                indices=set(self.rel_tabela.selection())
                statuses={r['processo']:r['resultado'] if concluido(r) else 'PENDENTE' for r in self.rel_dados}
                if retomar=='erros':processos=set(self.rel_falhas)
                elif retomar:processos={p for p in self.rel_plano if statuses.get(p) not in SUCESSOS}
                else:processos={r['processo'] for r in self.rel_dados if lote or str(r['linha']) in indices}
                if hasattr(self,'ajustar_processos_continuacao'):
                    processos=self.ajustar_processos_continuacao(processos,retomar)
                if not processos:raise ValueError('Nenhum processo nessa seleção.')
                indice=self.rel_combo.current()
                if not 0<=indice<len(self.rel_abas):raise ValueError('Clique em Verificar conexão e escolha a aba de Minutas Pendentes.')
                identificador=self.rel_abas[indice]['id']
                if not retomar:
                    self.rel_plano=list(dict.fromkeys(r['processo'] for r in self.rel_dados if r['processo'] in processos))
                    self.rel_falhas.clear()
                # Reimporta os sucessos sem consultar; mantém PDFs e resultado consolidado.
                selecionados=processos|{p for p in self.rel_plano if statuses.get(p) in SUCESSOS} if retomar else processos
                self.rel_config_dir.mkdir(parents=True,exist_ok=True)
                (self.rel_config_dir/'preferencias.json').write_text(json.dumps({'pasta':str(pasta),'porta':self.rel_porta},ensure_ascii=False),encoding='utf-8')
                dados=copy.deepcopy(self.rel_dados);historicos=tuple(self.rel_historicos) if retomar else ()
                retomar_pasta=self.rel_pasta_atual if retomar is True and self.rel_pasta_atual else None
            except Exception as exc:messages.showerror('Preparação',str(exc),parent=self.root);return
            self.parar.clear();self.retomando=bool(retomar);self.definir_executando(True);self.retomando=False
            modo_nome=self.consulta_nome.get();modo_relacionamento=self.consulta_relacionamento.get()
            self.estado.set('Consultando documentos no Sisbajud...')
            def trabalho():
                retorno=None
                try:
                    retorno=servico.executar_sessao(f'http://127.0.0.1:{self.rel_porta}',identificador,dados,pasta,processos=selecionados,historicos=historicos,cancelar=self.parar.is_set,evento=lambda t,d:self.rel_fila.put((t,d)),
                                                  ignorar_historico_processos=tuple(getattr(self,'_repetir_explicitos',())),retomar_pasta=retomar_pasta,consulta_nome=modo_nome,consulta_relacionamento=modo_relacionamento)
                except Exception as exc:self.rel_fila.put(('mensagem','Erro de execução: '+str(exc)))
                finally:self.rel_fila.put(('fim',(retorno,time.monotonic())))
            threading.Thread(target=trabalho,daemon=True).start()

        def rel_renderizar(self):
            from relacionamento_bancario.indice_interface import IndiceLinhas
            self.rel_indice=IndiceLinhas(self.rel_dados)
            existentes=set(self.rel_tabela.get_children())
            selecionados=set(self.rel_tabela.selection())
            for r in self.rel_dados:self.rel_desenhar_linha(r,existentes,selecionados)
            ids=set(self.rel_indice.posicoes)
            for iid in existentes-ids:self.rel_tabela.delete(iid)
            self._rel_caixas_desenhadas={iid:iid in selecionados for iid in ids}
            self._rel_selecao_anterior=selecionados
            self.rel_resumir(recalcular=True)
            self.rel_agendar_visual()

        def rel_desenhar_linha(self,r,existentes=None,selecionados=None):
            from relacionamento_bancario.planilhas import detalhe_registro
            if selecionados is None:selecionados=set(self.rel_tabela.selection())
            iid=str(r['linha']);status=r['resultado'];sucesso=status in SUCESSOS
            quantidade=r.get('quantidade','')
            texto=('Concluído: certidão salva' if status=='SEM RELACIONAMENTO' else f'Concluído: {quantidade} '+('relacionamento' if str(quantidade)=='1' else 'relacionamentos') if sucesso else detalhe_registro(r) or 'Pronto para consultar')
            if status in ('NOME VALIDADO','NOME DIVERGENTE'):texto='Conferência concluída'
            if r.get('consulta_nome'):texto=(r.get('resultado_nome','Conferência pendente')+' | Planilha: '+r.get('nome_esperado','')+' | Sisbajud: '+r.get('nome_encontrado',''))+' | '+texto
            relacionamento=status if r.get('consulta_relacionamento',True) else '—'
            nome=r.get('resultado_nome','PENDENTE') if r.get('consulta_nome') else '—'
            values=(r['processo'],r.get('documento_original',r['documento']),r.get('nome_esperado',''),relacionamento,nome,texto,r.get('nome_encontrado',''))
            opts=dict(text='',image=self.icone('box_checked' if iid in selecionados else 'box','#0876dc' if iid in selecionados else '#a1afc2',17),values=values,tags=('divergente' if r.get('resultado_nome')=='NOME DIVERGENTE' else 'erro' if r.get('resultado_nome')=='CONFERÊNCIA NÃO REALIZADA' or not sucesso and status not in ('PENDENTE','PAUSADO') else 'alternada' if int(r['linha'])%2 else 'normal',))
            if (iid in existentes if existentes is not None else self.rel_tabela.exists(iid)):self.rel_tabela.item(iid,**opts)
            else:self.rel_tabela.insert('','end',iid=iid,**opts)

        def rel_resumir(self,recalcular=False,transicoes=()):
            indice=self.rel_indice;com=indice.contagens['COM RELACIONAMENTO'];sem=indice.contagens['SEM RELACIONAMENTO']
            validos=len(indice.validos);total=len(indice.processos)
            from collections import Counter
            nomes=Counter(r.get('resultado_nome','PENDENTE') for r in indice.processos.values())
            self.rel_nomes_resumo.configure(text=(f"Nomes: {nomes['NOME VALIDADO']} validados | {nomes['NOME DIVERGENTE']} divergentes | {nomes['CONFERÊNCIA NÃO REALIZADA']} não conferidos" if self.consulta_nome.get() else ''))
            self.rel_resumo.set(f'{total} processos   |   {validos} válidos   |   {com} com   |   {sem} sem relacionamento')
            for widget,texto in zip(self.rel_cards,(f'{total} processos',f'{validos} válidos',f'{com} com relacionamento',f'{sem} sem relacionamento')):widget.configure(text=texto)
            if self.consulta_nome.get() and not self.consulta_relacionamento.get():
                self.rel_legendas[3].configure(text='Conferência concluída')
                validados=indice.contagens['NOME VALIDADO'];divergentes=indice.contagens['NOME DIVERGENTE']
                self.rel_cards[2].configure(text=f'{validados} nomes validados');self.rel_cards[3].configure(text=f'{divergentes} nomes divergentes')
                self.rel_resumo.set(f'{total} processos | {validados} nomes validados | {divergentes} nomes divergentes')
            if self.consulta_relacionamento.get():self.rel_legendas[3].configure(text='Certidões salvas')
            self.rel_proporcao.configure(text=f'Proporção: {100*sem/total if total else 0:.2f}%'.replace('.',','))
            self._rel_plano_obj=self.rel_plano;self._rel_plano_set=set(self.rel_plano)
            self._rel_prontos=len(indice.sucessos & self._rel_plano_set)
            if self.rel_plano:
                self.progresso['value']=100*self._rel_prontos/len(self._rel_plano_set)
                self.atual.set(f'{self._rel_prontos}/{len(self._rel_plano_set)} processos concluídos')

        def rel_atualizar_linhas(self,mudancas):
            if not hasattr(self,'rel_indice') or self.rel_indice.dados is not self.rel_dados:
                self.rel_renderizar()
            transicoes=self.rel_indice.aplicar(mudancas)
            selecionados=getattr(self,'_rel_selecao_anterior',set())
            for r in mudancas:self.rel_desenhar_linha(r,selecionados=selecionados)
            self.rel_resumir(transicoes=transicoes)
            self.rel_agendar_visual()

        def rel_agendar_visual(self):
            if getattr(self,'_rel_visual_pendente',False):return
            self._rel_visual_pendente=True
            def atualizar():
                self._rel_visual_pendente=False;self.rel_atualizar_visual()
            self.root.after_idle(atualizar)

        def rel_atualizar_visual(self):
            if not self._rel_pronto or not self.rel_tabela.winfo_ismapped():return
            tree=self.rel_tabela
            selecionados=set(tree.selection());ids=getattr(getattr(self,'rel_indice',None),'posicoes',{})
            tree.heading('#0',image=self.icone('box_checked' if ids and len(selecionados)==len(ids) else 'box','#7189a4',17))
            for iid in selecionados ^ getattr(self,'_rel_selecao_anterior',set()):
                if iid not in ids:continue
                marcado=iid in selecionados
                if self._rel_caixas_desenhadas.get(iid) is not marcado:
                    tree.item(iid,image=self.icone('box_checked' if marcado else 'box','#0876dc' if marcado else '#a1afc2',17))
                    self._rel_caixas_desenhadas[iid]=marcado
            self._rel_selecao_anterior=selecionados
            visiveis={tree.identify_row(y) for y in range(25,max(25,tree.winfo_height()),12)}-{''}
            for iid in tuple(self.rel_badges):
                if iid not in visiveis or not tree.exists(iid):self.rel_badges.pop(iid).destroy()
            for iid in visiveis:
                status=tree.set(iid,'relacionamento')
                if status not in SUCESSOS:
                    if iid in self.rel_badges:self.rel_badges.pop(iid).destroy()
                    continue
                caixa=tree.bbox(iid,'relacionamento')
                if not caixa:continue
                x,y,w,h=caixa
                # Hide when horizontally outside its column viewport.
                if x<32 or x+w>tree.winfo_width():
                    if iid in self.rel_badges:self.rel_badges[iid].place_forget()
                    continue
                if iid not in self.rel_badges:
                    badge=tk.Canvas(tree,bd=0,highlightthickness=0,cursor='hand2')
                    badge.bind('<Button-1>',lambda e,i=iid:self.rel_selecionar_badge(e,i))
                    badge.bind('<Double-1>',lambda e,i=iid:__import__('tabelas_integradas').editar_badge(self,self.rel_tabela,i,'relacionamento'))
                    self.rel_badges[iid]=badge
                badge=self.rel_badges[iid]
                cor,fundo=('#215aa7','#e2edff') if status=='COM RELACIONAMENTO' else ('#237d42','#e0f3e5')
                bg='#dcecff' if iid in selecionados else '#f6f9ff' if 'alternada' in tree.item(iid,'tags') else '#ffffff'
                bw,bh=min(180,w-8),24
                aparencia=(status,bg,bw,bh)
                if getattr(badge,'_aparencia',None)!=aparencia:
                    badge.configure(width=bw,height=bh,bg=bg);badge.delete('all')
                    badge.create_polygon(0,8,8,0,bw-8,0,bw,8,bw,bh-8,bw-8,bh,8,bh,0,bh-8,smooth=True,fill=fundo,outline='')
                    badge.create_text(bw//2,bh//2,text=status,font=('Segoe UI',8,'bold'),fill=cor)
                    badge._aparencia=aparencia
                badge.place(x=x+(w-bw)//2,y=y+(h-bh)//2);badge.tk.call('raise',badge._w)

        def rel_selecionar_badge(self,event,iid):
            if self.executando:return 'break'
            tree=self.rel_tabela;ids=list(tree.get_children())
            from tabelas_integradas import selecionar
            selecionar(tree,iid,event.state)
            self.rel_atualizar_visual()
            return 'break'

        def rel_clique(self,event):
            if self.executando:return 'break'
            if self.rel_tabela.identify_column(event.x)=='#0':
                iid=self.rel_tabela.identify_row(event.y)
                if iid:
                    if iid in self.rel_tabela.selection():self.rel_tabela.selection_remove(iid)
                    else:self.rel_tabela.selection_add(iid)
                    self.rel_atualizar_visual();return 'break'
            self.root.after_idle(self.rel_atualizar_visual)

        def rel_marcar_todos(self):
            if not self.executando:
                ids=self.rel_tabela.get_children()
                if len(self.rel_tabela.selection())==len(ids):self.rel_tabela.selection_remove(ids)
                else:self.rel_tabela.selection_set(ids)
                self.rel_atualizar_visual()
            return 'break'

        def rel_salvar_edicao(self,iid,coluna,valor):
            from relacionamento_bancario.planilhas import editar_registro
            linha=next(r for r in self.rel_dados if str(r['linha'])==str(iid));antes=copy.deepcopy(linha)
            if coluna in ('processo','documento'):editar_registro(self.rel_dados,iid,coluna,valor)
            elif coluna=='nome_esperado':
                linha.update(nome_esperado=valor,nome_encontrado='',resultado_nome='',resultado='PENDENTE',quantidade='',detalhe='')
            else:
                campos={'relacionamento':'resultado','nome':'resultado_nome','resultado':'detalhe','nome_encontrado':'nome_encontrado'}
                if coluna not in campos:raise ValueError('Coluna desconhecida.')
                linha[campos[coluna]]=valor
            if linha==antes:return
            self.rel_plano=[];self.rel_falhas.clear();self.rel_historicos=[]
            self.rel_renderizar();self.definir_executando(False)
            self.estado.set('Alteração salva nesta sessão. Inicie nova consulta; o Excel de origem foi preservado.')

        def rel_detalhe(self,event=None):
            from relacionamento_bancario.planilhas import detalhe_registro
            ids=set(self.rel_tabela.selection())
            texto='\n\n'.join(r['processo']+': '+detalhe_registro(r) for r in self.rel_dados if str(r['linha']) in ids)
            if texto:messages.showinfo('Detalhamento',texto,parent=self.root)

        def excluir_selecionados(self):
            if not self._rel_pronto or not self._rel_modo:return super().excluir_selecionados()
            if self.executando:return
            self.rel_editor.cancelar()
            ids=set(self.rel_tabela.selection())
            self.rel_dados=[r for r in self.rel_dados if str(r['linha']) not in ids]
            existentes={r['processo'] for r in self.rel_dados}
            self.rel_plano=[p for p in self.rel_plano if p in existentes];self.rel_falhas.intersection_update(existentes)
            self.rel_renderizar();self.definir_executando(False)

        def rel_poll(self):
            try:
                while True:
                    tipo,dados=self.rel_fila.get_nowait()
                    if tipo=='log':self.evento('log',str(dados))
                    elif tipo=='fase':self.estado.set(str(dados))
                    elif tipo=='mensagem':self.estado.set(str(dados));self.evento('log',str(dados))
                    elif tipo=='pasta':
                        self.rel_pasta_atual=str(dados);self.rel_execucao.set('Execução atual: '+Path(dados).name)
                        historico=str(Path(dados)/'RESULTADO_TOTAL.xlsx')
                        if historico not in self.rel_historicos:self.rel_historicos.append(historico)
                    elif tipo=='registro':
                        self.rel_historicos=[str(dados)]
                    elif tipo in ('linhas','linhas_alteradas'):
                        if tipo=='linhas':
                            self.rel_dados=dados;self.rel_renderizar()
                        else:self.rel_atualizar_linhas(dados)
                        for r in dados:
                            p,status=r['processo'],r['resultado']
                            if p not in self._rel_plano_set:continue
                            if concluido(r):
                                self.rel_falhas.discard(p);prefix='Concluído'
                            elif r.get('resultado_nome')=='CONFERÊNCIA NÃO REALIZADA' or status.startswith('ERRO') or status in ('LIMITE DE REQUISICOES','CPF/CNPJ INVÁLIDO','CPF/CNPJ INEXISTENTE','LIMITE DE TENTATIVAS'):
                                self.rel_falhas.add(p);prefix='Erro'
                            else:continue
                            self.metricas.registrar('linha',(p,prefix),time.monotonic())
                    elif tipo=='abas':
                        self.rel_abas=dados;self.rel_combo['values']=[f'{v["titulo"]} — {v["url"]}' for v in dados]
                        if len(dados)==1:self.rel_combo.current(0)
                        else:self.rel_aba.set('')
                        self.rel_conexao.set('●  Conectado' if dados else 'Faça login e abra Minutas Pendentes')
                        self.rel_indicador.configure(foreground='#269852' if dados else '#71839a')
                    elif tipo=='livre':self.rel_operando=False;self.definir_executando(False)
                    elif tipo=='fim':
                        if hasattr(self,'encerramento_execucao'):self.encerramento_execucao(dados[0])
                        retorno,instante=dados;self.metricas.encerrar(instante);self.definir_executando(False)
                        self.estado.set('Consulta finalizada: '+str(retorno['motivo']) if retorno else 'Consulta interrompida. Consulte o Histórico e retome o lote.')
                        self.root.deiconify()
            except queue.Empty:pass
            self.root.after(100,self.rel_poll)

        def exportar_relatorio(self):
            if not self._rel_pronto or not self._rel_modo:return super().exportar_relatorio()
            if self.executando or not self.rel_dados:return
            caminho=dialogs.asksaveasfilename(parent=self.root,defaultextension='.xlsx',initialfile='resultado_relacionamento.xlsx',filetypes=[('Excel','*.xlsx')])
            if caminho:
                caminho=str(Path(caminho).with_suffix('.xlsx'))
                try:
                    if Path(caminho).resolve()==Path(self.planilha.get()).resolve():raise ValueError('Escolha outro arquivo para preservar a entrada.')
                    self.rel_backend()[1].exportar_excel(caminho,self.rel_dados)
                    self.estado.set('Relatório exportado.')
                except Exception as exc:messages.showerror('Exportação',str(exc),parent=self.root)

        def rel_modelo(self):
            if self.executando:return
            caminho=dialogs.asksaveasfilename(parent=self.root,defaultextension='.xlsx',initialfile='modelo_relacionamento.xlsx',filetypes=[('Excel','*.xlsx')])
            if caminho:
                caminho=str(Path(caminho).with_suffix('.xlsx'))
                try:
                    if self.planilha.get() and Path(caminho).resolve()==Path(self.planilha.get()).resolve():raise ValueError('Escolha outro arquivo para preservar a entrada.')
                    self.rel_backend()[1].modelo_excel(caminho)
                except Exception as exc:messages.showerror('Modelo Excel',str(exc),parent=self.root)

        def rel_abrir_resultados(self):
            if self.rel_pasta_atual:
                if os.name=='nt':os.startfile(self.rel_pasta_atual)
                else:self.estado.set('Resultados: '+self.rel_pasta_atual)

        def calibrar(self):
            if self._rel_pronto and self._rel_modo:
                messages.showinfo('Relacionamento','Esta rotina não precisa calibrar imagens. Use Abrir navegador, faça login e clique em Verificar conexão.',parent=self.root)
                return
            return super().calibrar()

    return AplicativoComRelacionamento
