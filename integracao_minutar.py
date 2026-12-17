"""Minutar no integrado; formulário e worker próprios, controles comuns de execução."""
import copy,json,queue,threading,time
from pathlib import Path
from minutar_sisbajud.servico import SUCESSOS
from minutar_sisbajud.situacao import resultado_exibicao
def criar_aplicativo(base,api):
    tk,ttk=api['tk'],api['principal'].ttk;dialogs=api['principal'].filedialog;messages=api['principal'].messagebox
    class AplicativoComMinutar(base):
        def __init__(self,*args,**kwargs):
            self._min_pronto=False;self._min_modo=False;self._min_trocando=False
            super().__init__(*args,**kwargs)
            self.min_dados=[];self.min_plano=[];self.min_falhas=set();self.min_abas=[];self.min_operando=False;self.min_fila=queue.SimpleQueue()
            self.min_entrada='';self.min_destino='';self.min_pasta_atual='';self.min_senha=tk.StringVar(master=self.root);self.min_aba=tk.StringVar(master=self.root)
            self.min_conexao=tk.StringVar(master=self.root,value='Navegador desconectado');self.min_resumo=tk.StringVar(master=self.root,value='0 processos');self.min_porta=self.rel_porta
            self.min_config_dir=self.rel_config_dir.parent/'RoboSisbajudMinutar'
            try:
                cfg=json.loads((self.min_config_dir/'preferencias.json').read_text(encoding='utf-8'));self.min_destino=cfg.get('pasta','')
            except (OSError,ValueError):pass
            self.min_metricas=api['MetricasExecucao']();tab=self.abas.nametowidget(self.abas.tabs()[0]);f=self.min_frame=ttk.Frame(tab,padding=8,style='Sidebar.TFrame')
            f.columnconfigure(0,weight=1);f.rowconfigure(3,weight=1)
            barra=ttk.Frame(f,style='Sidebar.TFrame',padding=(6,6));barra.grid(row=0,column=0,sticky='ew')
            self.min_abrir=ttk.Button(barra,text='Abrir navegador',image=self.icone('globe',tamanho=17),compound='left',command=lambda:self.min_navegador(True));self.min_abrir.pack(side='left')
            self.min_verificar=ttk.Button(barra,text='Verificar conexão',image=self.icone('retry',tamanho=17),compound='left',command=self.min_navegador);self.min_verificar.pack(side='left',padx=5)
            ttk.Button(barra,text='Modelo de planilha',image=self.icone('report',tamanho=17),compound='left',command=self.min_modelo).pack(side='left');ttk.Label(barra,textvariable=self.min_conexao).pack(side='right')
            self.min_combo=ttk.Combobox(f,textvariable=self.min_aba,state='readonly',style='Relacionamento.TCombobox',font=('Segoe UI',9));self.min_combo.grid(row=1,column=0,sticky='ew',pady=5)
            cred=ttk.Frame(f,style='Sidebar.TFrame',padding=(6,5));cred.grid(row=2,column=0,sticky='ew',pady=(0,6))
            ttk.Label(cred,text='Senha para protocolar:',style='Relacionamento.White.TLabel').pack(side='left');self.min_campo_senha=ttk.Entry(cred,textvariable=self.min_senha,show='•',width=18);self.min_campo_senha.pack(side='left',padx=5)
            ttk.Label(cred,text='Opcional se preenchida no site. Somente em memória.',style='Relacionamento.White.TLabel',wraplength=180).pack(side='left')
            body=ttk.Frame(f);body.grid(row=3,column=0,sticky='nsew');body.rowconfigure(0,weight=1);body.columnconfigure(0,weight=1)
            cols=('magistrado','processo','exequente','executado','documento','valor','resultado')
            self.min_tabela=ttk.Treeview(body,columns=cols,show='headings',selectmode='extended')
            for key,title,width in zip(cols,('Magistrado','Processo','Exequente','Executado','Documento','Valor da CDA','Resultado'),(170,205,170,170,150,110,300)):
                self.min_tabela.heading(key,text=title);self.min_tabela.column(key,width=width,minwidth=80,stretch=False)
            self.min_tabela.grid(row=0,column=0,sticky='nsew');sy=ttk.Scrollbar(body,orient='vertical',command=self.min_tabela.yview);sy.grid(row=0,column=1,sticky='ns');sx=self.min_scroll_horizontal=ttk.Scrollbar(body,orient='horizontal',command=self.min_tabela.xview);body.rowconfigure(1,minsize=18);sx.grid(row=1,column=0,sticky='ew');self.min_tabela.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
            self.min_tabela.tag_configure('normal',background='#ffffff',foreground='#193650')
            self.min_tabela.tag_configure('alternada',background='#f6f9ff',foreground='#193650')
            self.min_tabela.tag_configure('erro',foreground='#bc2535');self.min_tabela.tag_configure('sucesso',foreground='#08734f')
            from relacionamento_bancario.edicao import EditorTabela
            self.min_editor=EditorTabela(self.min_tabela,self.min_editar,lambda:not self.executando and not self.min_operando)
            self.min_tabela.bind('<Control-a>',lambda e:(self.min_tabela.selection_set(self.min_tabela.get_children()),'break')[-1])
            fim=ttk.Frame(f);fim.grid(row=4,column=0,sticky='ew',pady=5);ttk.Button(fim,text='Remover selecionados',image=self.icone('trash',tamanho=17),compound='left',command=self.excluir_selecionados).pack(side='left');ttk.Label(fim,textvariable=self.min_resumo).pack(side='left',padx=8);ttk.Button(fim,text='Abrir resultados',image=self.icone('folder',tamanho=17),compound='left',command=self.min_abrir_resultados).pack(side='right')
            self._min_pronto=True;self.root.after(100,self.min_poll)
        def min_backend(self):
            from minutar_sisbajud import servico
            return servico
        def atualizar_opcoes(self):
            if not self._min_pronto:return super().atualizar_opcoes()
            if self._min_trocando or self.executando or self.min_operando or self.rel_operando or self.des_operando:return
            desejado=self.sisbajud_vars['minutar'].get();novas={k:v.get() for k,v in self.acoes_vars.items()}
            if self._min_modo and (any(novas.values()) or self.sisbajud_vars['relacionamento'].get() or self.sisbajud_vars['desdobrar'].get()):desejado=False
            if desejado!=self._min_modo:
                self._min_trocando=True
                try:
                    if desejado:
                        self.sisbajud_vars['relacionamento'].set(False);self.sisbajud_vars['desdobrar'].set(False)
                        if self._rel_modo or self._des_modo:super().atualizar_opcoes()
                        self._min_salvo=dict(planilha=self.planilha.get(),pasta=self.pasta.get(),conferencia=self.conferencia,metricas=self.metricas,estado=self.estado.get(),atual=self.atual.get(),progresso=self.progresso['value'],acoes={k:v.get() for k,v in self.acoes_vars.items()},sub={k:{n:v.get() for n,v in d.items()} for k,d in self.subopcoes_vars.items()})
                        self._min_originais=[w for w in self.min_frame.master.winfo_children() if w is not self.min_frame and w.winfo_manager()=='grid']
                        for w in self._min_originais:w.grid_remove()
                        for d in self.subopcoes_vars.values():
                            for v in d.values():v.set(False)
                        for v in self.acoes_vars.values():v.set(False)
                        for k in self.grupos_vars:self.sincronizar_grupo(k)
                        self._min_label_anterior=self._rel_pasta_label.cget('text') if self._rel_pasta_label is not None else None
                        if self._rel_pasta_label is not None:self._rel_pasta_label.configure(text='Pasta de minutas e recibos')
                        self._min_modo=True;self.planilha.set(self.min_entrada);self.pasta.set(self.min_destino);self.metricas=self.min_metricas
                        self.min_frame.grid(row=0,column=0,rowspan=2,sticky='nsew');self.estado.set('Minutar: carregue a planilha de seis colunas e selecione a aba de Minutas Pendentes.');self.progresso['value']=0;self.atual.set('Aguardando execução')
                    else:
                        self.min_editor.cancelar();self.min_entrada=self.planilha.get();self.min_destino=self.pasta.get();self.min_senha.set('');self._min_modo=False;self.sisbajud_vars['minutar'].set(False)
                        s=self._min_salvo;self.planilha.set(s['planilha']);self.pasta.set(s['pasta']);self.conferencia=s['conferencia'];self.metricas=s['metricas'];self.estado.set(s['estado']);self.atual.set(s['atual']);self.progresso['value']=s['progresso']
                        for k,d in self.subopcoes_vars.items():
                            for n,v in d.items():v.set(s['sub'][k][n] or v.get())
                        for k,v in self.acoes_vars.items():v.set(s['acoes'][k] or novas[k])
                        for k in self.grupos_vars:self.sincronizar_grupo(k)
                        self.min_frame.grid_remove()
                        if self._rel_pasta_label is not None and self._min_label_anterior is not None:self._rel_pasta_label.configure(text=self._min_label_anterior)
                        for w in self._min_originais:w.grid()
                    self.definir_executando(False);self.abas.select(0)
                finally:self._min_trocando=False
                if not desejado:return super().atualizar_opcoes()
                return
            if self._min_modo:
                self.min_dados=[];self.min_plano=[];self.min_renderizar();self.definir_executando(False);return
            return super().atualizar_opcoes()
        def validar_acoes_disponiveis(self):
            if self._min_pronto and self._min_modo:
                if any(self.sisbajud_vars[k].get() for k in ('relacionamento','desdobrar')) or any(v.get() for v in self.acoes_vars.values()):raise ValueError('Execute Minutar separadamente das demais funções.')
                return
            return super().validar_acoes_disponiveis()
        def selecionar(self,var,diretorio):
            if not self._min_pronto or not self._min_modo:return super().selecionar(var,diretorio)
            p=dialogs.askdirectory(parent=self.root) if diretorio else dialogs.askopenfilename(parent=self.root,filetypes=[('Planilha Minutar','*.xlsx')])
            if p:var.set(p)
        def conferir(self):
            if not self._min_pronto or not self._min_modo:return super().conferir()
            if self.executando:return
            try:
                self.min_dados=self.min_backend().ler_planilha(self.planilha.get());self.min_entrada=self.planilha.get();self.min_plano=[];self.min_falhas=set();self.min_renderizar();self.definir_executando(False);self.estado.set('Planilha Minutar conferida. '+str(len(self.min_dados))+' linhas.')
            except Exception as exc:messages.showerror('Minutar',str(exc),parent=self.root)
        def min_modelo(self):
            p=dialogs.asksaveasfilename(parent=self.root,initialfile='MODELO_MINUTAR.xlsx',defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
            if not p:return
            if Path(p).with_suffix('.xlsx').resolve()==Path(self.planilha.get()).resolve():messages.showerror('Modelo','Escolha outro nome para preservar a entrada.',parent=self.root);return
            from openpyxl import Workbook
            from minutar_sisbajud.planilha import HEADERS
            w=Workbook();s=w.active;s.append(HEADERS)
            for col in ('A','B','C','D','E','F'):s.column_dimensions[col].width=30
            for row in range(2,502):
                for col in (2,5):s.cell(row,col).number_format='@'
            w.save(Path(p).with_suffix('.xlsx'));w.close()
        def min_editar(self,iid,coluna,valor):
            from minutar_sisbajud.planilha import validate
            keys=('magistrado','processo','exequente','executado','documento','valor')
            if coluna=='resultado':
                r=next(r for r in self.min_dados if str(r['linha'])==str(iid));r['resultado']=valor;self.min_renderizar();return
            if coluna not in keys:raise ValueError('Coluna desconhecida.')
            if coluna=='documento':
                from minutar_sisbajud.planilha import normalize_document
                try:valor=normalize_document(valor)
                except ValueError:pass
            r=next(r for r in self.min_dados if str(r['linha'])==str(iid));r['values'][keys.index(coluna)]=valor;r.update(processo=self.min_backend().processo_chave(r['values'][1]),erro='; '.join(validate(r['values'])),resultado='PENDENTE',pdf='');self.min_renderizar()
        def min_renderizar(self,mudancas=None):
            if mudancas is None:self._min_pos={r['linha']:i for i,r in enumerate(self.min_dados)}
            ids=set(self.min_tabela.get_children()) if mudancas is None else None;novos=set()
            for r in (self.min_dados if mudancas is None else mudancas):
                iid=str(r['linha']);novos.add(iid);opts=dict(values=(*r['values'],resultado_exibicao(r)),tags=('sucesso' if r['resultado'] in SUCESSOS else 'erro' if r.get('erro') or r['resultado'].startswith('Pendente |') else 'alternada' if int(r['linha'])%2 else 'normal',))
                if (iid in ids if ids is not None else self.min_tabela.exists(iid)):self.min_tabela.item(iid,**opts)
                else:self.min_tabela.insert('','end',iid=iid,**opts)
            if ids is not None:
                for iid in ids-novos:self.min_tabela.delete(iid)
            for controle in getattr(self,'_selecoes_integradas',[]):
                if controle.tree is self.min_tabela:controle.desenhar()
            feitos=sum(r['resultado'] in SUCESSOS for r in self.min_dados);self.min_resumo.set(f'{len(self.min_dados)} processos | {feitos} concluídos')
            if self.min_plano:self.progresso['value']=100*len({r['processo'] for r in self.min_dados if r['processo'] in self.min_plano and (r['resultado'] in SUCESSOS or r['resultado'].startswith('Pendente |'))})/len(self.min_plano)
        def definir_executando(self,ativo):
            super().definir_executando(ativo)
            if self._min_pronto and self._min_modo:
                idle=not ativo and not self.min_operando
                for w in (self.min_abrir,self.min_verificar,self.entrada_pasta,self.botao_pasta):w.configure(state='normal' if idle else 'disabled')
                self.min_combo.configure(state='readonly' if idle else 'disabled');self.min_campo_senha.configure(state='normal' if idle else 'disabled')
                for w in (self.btn_lote,self.btn_individual):w.configure(state='normal' if idle and self.min_dados else 'disabled')
                for w,texto in self._rel_botoes:
                    if texto=='Calibrar imagens':w.configure(state='disabled')
                self.atualizar_botao_retomar()
        def atualizar_botao_retomar(self):
            if not self._min_pronto or not self._min_modo:return super().atualizar_botao_retomar()
            idle=not self.executando and not self.min_operando
            self.btn_retomar.configure(state='normal' if idle and self.min_plano else 'disabled');self.btn_retomar_erros.configure(state='normal' if idle and self.min_falhas else 'disabled')
        def min_navegador(self,abrir=False):
            if self.executando or self.min_operando:return
            self.min_operando=True;self.definir_executando(False)
            def worker():
                try:
                    from minutar_sisbajud import navegador as nav
                    endereco=f'http://127.0.0.1:{self.min_porta}'
                    if abrir:self.min_fila.put(('mensagem',nav.abrir_navegador(endereco,self.rel_config_dir/'perfil_navegador')))
                    else:self.min_fila.put(('abas',nav.listar_abas(endereco)))
                except Exception as exc:self.min_fila.put(('mensagem',str(exc)))
                finally:self.min_fila.put(('livre',None))
            threading.Thread(target=worker,daemon=True).start()
        def iniciar(self,lote,retomar=False):
            if not self._min_pronto or not self._min_modo:return super().iniciar(lote,retomar)
            if self.executando or self.min_operando:return
            try:
                self.min_editor.salvar();self.validar_acoes_disponiveis()
                if not self.min_dados:raise ValueError('Confira a planilha de Minutar.')
                if not self.pasta.get().strip():raise ValueError('Escolha a pasta de resultados.')
                pasta=Path(self.pasta.get()).resolve();pasta.mkdir(parents=True,exist_ok=True)
                if (pasta/'RESULTADO_MINUTAR.xlsx').resolve()==Path(self.planilha.get()).resolve():raise ValueError('Escolha outra pasta para preservar a planilha de entrada.')
                selecionados=set(self.min_tabela.selection())
                if retomar=='erros':processos=set(self.min_falhas)
                elif retomar:processos={r['processo'] for r in self.min_dados if r['processo'] in self.min_plano and r['resultado'] not in SUCESSOS}
                else:processos={r['processo'] for r in self.min_dados if lote or str(r['linha']) in selecionados}
                if hasattr(self,'ajustar_processos_continuacao'):processos=self.ajustar_processos_continuacao(processos,retomar)
                if not processos:raise ValueError('Nenhum processo pendente nessa seleção.')
                idx=self.min_combo.current()
                if not 0<=idx<len(self.min_abas):raise ValueError('Verifique a conexão e selecione a aba de Minutas Pendentes.')
                ident=self.min_abas[idx]['id'];dados=copy.deepcopy(self.min_dados);senha=self.min_senha.get()
                if not retomar:self.min_plano=list(dict.fromkeys(r['processo'] for r in dados if r['processo'] in processos));self.min_falhas=set()
                self.min_config_dir.mkdir(parents=True,exist_ok=True);(self.min_config_dir/'preferencias.json').write_text(json.dumps(dict(pasta=str(pasta))),encoding='utf-8')
            except Exception as exc:messages.showerror('Minutar',str(exc),parent=self.root);return
            self.parar.clear();self.retomando=bool(retomar);self.definir_executando(True);self.retomando=False
            def worker():
                retorno=None
                try:retorno=self.min_backend().executar_sessao(f'http://127.0.0.1:{self.min_porta}',ident,dados,pasta,processos=processos,cancelar=self.parar.is_set,evento=lambda t,d:self.min_fila.put((t,d)),senha=senha,retomar=bool(retomar))
                except Exception as exc:self.min_fila.put(('mensagem',str(exc).replace(senha,'[senha protegida]') if senha else str(exc)))
                finally:self.min_fila.put(('fim',(retorno,time.monotonic())))
            threading.Thread(target=worker,daemon=True).start()
        def solicitar_parada(self):
            retorno=super().solicitar_parada()
            if self._min_pronto and self._min_modo and not self.executando:self.min_senha.set('')
            return retorno
        def min_poll(self):
            try:
                while True:
                    tipo,dados=self.min_fila.get_nowait()
                    if tipo=='log':self.evento('log',dados)
                    elif tipo in ('fase','mensagem'):self.estado.set(str(dados))
                    elif tipo=='pasta':self.min_pasta_atual=str(dados)
                    elif tipo in ('linha','linhas'):
                        if tipo=='linhas':self.min_dados=dados
                        else:
                            pos=getattr(self,'_min_pos',{}).get(dados['linha'])
                            if pos is not None:self.min_dados[pos]=dados
                            if dados['resultado']=='EM EXECUÇÃO':
                                self.atual.set('Minutar • '+dados['processo']);self.min_tabela.selection_set(str(dados['linha']));self.min_tabela.see(str(dados['linha']))
                            if dados['resultado'] in SUCESSOS:self.min_falhas.discard(dados['processo']);self.metricas.registrar('linha',(dados['processo'],'Concluído'),time.monotonic())
                            elif dados['resultado'].startswith('Pendente |'):self.min_falhas.add(dados['processo']);self.metricas.registrar('linha',(dados['processo'],'Erro'),time.monotonic())
                        self.min_renderizar(None if tipo=='linhas' else [dados])
                    elif tipo=='abas':self.min_abas=dados;self.min_combo['values']=[f'{x["titulo"]} — {x["url"]}' for x in dados];self.min_combo.current(0) if len(dados)==1 else self.min_aba.set('');self.min_conexao.set('Conectado' if dados else 'Abra Minutas Pendentes no navegador')
                    elif tipo=='livre':self.min_operando=False;self.definir_executando(False)
                    elif tipo=='fim':
                        retorno,t=dados;self.encerramento_execucao(retorno);self.metricas.encerrar(t);self.definir_executando(False)
                        if not retorno or retorno.get('motivo')!='PAUSADO':self.min_senha.set('')
                        self.estado.set(('Minutar: '+str(retorno['motivo'])+(' | Relatório Excel pendente; histórico preservado' if retorno.get('relatorio_pendente') else '')) if retorno else 'Minutar interrompido; confira o histórico.');self.root.deiconify()
            except queue.Empty:pass
            self.root.after(100,self.min_poll)
        def excluir_selecionados(self):
            if not self._min_pronto or not self._min_modo:return super().excluir_selecionados()
            if self.executando:return
            ids=set(self.min_tabela.selection());self.min_dados=[r for r in self.min_dados if str(r['linha']) not in ids];self.min_renderizar()
        def exportar_relatorio(self):
            if not self._min_pronto or not self._min_modo:return super().exportar_relatorio()
            if self.executando:return
            p=dialogs.asksaveasfilename(parent=self.root,initialfile='RESULTADO_MINUTAR.xlsx',defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
            if p:
                if Path(p).with_suffix('.xlsx').resolve()==Path(self.planilha.get()).resolve():messages.showerror('Exportar','Escolha outro nome para preservar a entrada.',parent=self.root);return
                try:self.min_backend().exportar(p,self.min_dados)
                except Exception as exc:messages.showerror('Exportar',str(exc),parent=self.root)
        def min_abrir_resultados(self):
            import os
            if self.min_pasta_atual:
                if os.name=='nt':os.startfile(self.min_pasta_atual)
                else:self.estado.set('Resultados: '+self.min_pasta_atual)
    return AplicativoComMinutar
