"""Resultados individuais SAJ, sem confundir apresentação com checkpoints de execução."""
TITULOS={'juntada':'Juntada','transicao':'Encerrar pendências','peticoes':'Sigilo: petições','sigilo':'Sigilo: decisão','liberacao':'Liberar peças','observacao':'Alterar observação'}
ORDEM=tuple(TITULOS)
CORES={'Concluído':('#176332','#e0f3e5'),'Não concluído':('#b3261e','#fff0ef'),'Em andamento':('#165e9e','#e4efff'),'Pendente':('#66758a','#eef2f7')}

def completar_relatorio(cabecalhos,linhas,ids,registros,acoes):
    acoes=tuple(a for a in ORDEM if a in acoes)
    cabecalhos.extend(TITULOS[a] for a in acoes)
    cabecalhos.append('Detalhes por função')
    for linha,iid in zip(linhas,ids):
        resultados=registros[iid].get('_resultados_funcoes',{})
        linha.extend(resultados.get(a,{}).get('estado','Pendente') for a in acoes)
        linha.append(' | '.join(TITULOS[a]+': '+resultados[a]['detalhe'] for a in acoes if resultados.get(a,{}).get('detalhe')))


def criar_aplicativo(Base,contexto):
    import tkinter as tk
    class ResultadosSAJ(Base):
        def __init__(self,root):
            self._saj_colunas_prontas=False;self._saj_badges={}
            super().__init__(root)
            # Preserve physical positions used by the base import/row insertion.
            nomes=('#0',)+tuple(self.tabela['columns'])
            larguras={n:{k:v for k,v in self.tabela.column(n).items() if k!='id'} for n in nomes}
            titulos={n:{k:v for k,v in self.tabela.heading(n).items() if k!='state'} for n in nomes}
            self.tabela.configure(columns=('processo','status','codigo','resultado')+tuple('func_'+a for a in ORDEM))
            for n in nomes:
                self.tabela.column(n,**larguras[n]);self.tabela.heading(n,**titulos[n])
            for a in ORDEM:
                self.tabela.heading('func_'+a,text=TITULOS[a]);self.tabela.column('func_'+a,width=145,minwidth=135,stretch=False,anchor='center')
            self.tabela.heading('resultado',text='Detalhes')
            self._saj_colunas_prontas=True
            self.atualizar_colunas_saj()
            from rolagem_tabelas import instalar
            instalar(self)
        def poll(self):
            retorno=super().poll()
            if getattr(self,'_saj_colunas_prontas',False):
                self.consumir_metricas()
                self.desenhar_resultados_saj()
            return retorno
        def atualizar_opcoes(self):
            super().atualizar_opcoes()
            if getattr(self,'_saj_colunas_prontas',False):self.atualizar_colunas_saj()
        def atualizar_colunas_saj(self):
            acoes=tuple(a for a in ORDEM if self.acoes_vars[a].get())
            self._saj_acoes_visiveis=acoes
            self.tabela.configure(displaycolumns=('processo','status','codigo')+tuple('func_'+a for a in acoes)+('resultado',))
            self.desenhar_resultados_saj()
        def receber_resultado_funcao(self,iid,acao,payload):
            if iid not in self.registros:return
            self.registros[iid].setdefault('_resultados_funcoes',{})[acao]=dict(payload)
            if self.tabela.exists(iid):self.tabela.set(iid,'func_'+acao,payload['estado'])
        def atualizar_badges_visuais(self):
            super().atualizar_badges_visuais()
            if getattr(self,'_saj_colunas_prontas',False):self.desenhar_resultados_saj()
        def desenhar_resultados_saj(self):
            if not self.tabela.winfo_exists():return
            tree=self.tabela
            visiveis={tree.identify_row(y) for y in range(22,max(22,tree.winfo_height()),14)}-{''}
            ativos=set(getattr(self,'_saj_acoes_visiveis',()))
            for chave in tuple(self._saj_badges):
                if chave[0] not in visiveis or chave[1] not in ativos or not tree.exists(chave[0]):self._saj_badges.pop(chave).destroy()
            for iid in visiveis:
                if iid not in self.registros:continue
                # A partial row must not imply that all its functions failed.
                tags=tuple(t for t in tree.item(iid,'tags') if t not in ('erro','feito'))
                tree.item(iid,tags=tags)
                dados=self.registros[iid].get('_resultados_funcoes',{})
                for acao in ativos:
                    coluna='func_'+acao;estado=dados.get(acao,{}).get('estado','Pendente')
                    if tree.set(iid,coluna)!=estado:tree.set(iid,coluna,estado)
                    caixa=tree.bbox(iid,coluna);chave=(iid,acao)
                    if not caixa:
                        if chave in self._saj_badges:self._saj_badges[chave].place_forget()
                        continue
                    x,y,w,h=caixa
                    if x<0 or x+w>tree.winfo_width()-2 or y<20:
                        if chave in self._saj_badges:self._saj_badges[chave].place_forget()
                        continue
                    if chave not in self._saj_badges:
                        badge=tk.Canvas(tree,bd=0,highlightthickness=0,cursor='arrow')
                        badge.bind('<Button-1>',lambda e,i=iid:self.selecionar_resultado_saj(e,i))
                        self._saj_badges[chave]=badge
                    badge=self._saj_badges[chave];cor,fundo=CORES.get(estado,CORES['Pendente'])
                    bg='#dcecff' if iid in tree.selection() else '#f6f9ff' if 'alternada' in tags else '#ffffff'
                    bw,bh=w-8,min(23,h-2);aparencia=(estado,cor,fundo,bg,bw,bh)
                    if getattr(badge,'_aparencia',None)!=aparencia:
                        badge.configure(width=bw,height=bh,bg=bg);badge.delete('all')
                        badge.create_rectangle(0,0,bw,bh,fill=fundo,outline='')
                        badge.create_text(bw//2,bh//2,text=estado,fill=cor,font=('Segoe UI',8,'bold'));badge._aparencia=aparencia
                    badge.place(x=x+4,y=y+(h-bh)//2);badge.tk.call('raise',badge._w)
        def selecionar_resultado_saj(self,event,iid):
            if not self.executando:
                from tabelas_integradas import selecionar
                selecionar(self.tabela,iid,event.state)
                self.desenhar_resultados_saj()
            return 'break'
        def guardar_coluna(self,event):
            col=self.tabela.identify_column(event.x)
            if col and col!='#0':self.ultima_coluna=self.tabela.column(col,'id')
        def editar_celula(self,event):
            if self.tabela.identify_region(event.x,event.y)!='cell':return 'break'
            col=self.tabela.identify_column(event.x)
            if not col or col=='#0':return 'break'
            return self.editar_coluna(self.tabela.column(col,'id'),event)
        def editar_coluna(self,coluna,event=None):
            # Computed outcomes are not input data; editing cannot fabricate completion.
            if str(coluna).startswith('func_'):return 'break'
            return super().editar_coluna(coluna,event)
        def salvar_edicao_codigo(self,event=None):
            iid=getattr(self,'editor_codigo_iid',None);col=getattr(self,'coluna_editor',None)
            anterior=self.registros.get(iid,{}).get('processo') if hasattr(self,'registros') else None
            ok=super().salvar_edicao_codigo(event)
            if ok and col=='processo' and iid in self.registros and anterior!=self.registros[iid].get('processo'):
                self.registros[iid].pop('_resultados_funcoes',None)
                plano=getattr(self,'lote_retomavel',None)
                if plano is not None:
                    plano.resultados_funcoes.pop(iid,None);plano.incertas.pop(iid,None)
            return ok
        def definir_executando(self,ativo):
            if ativo and not self.executando and not getattr(self,'retomando',False) and getattr(self,'lote_retomavel',None):
                for iid in self.lote_retomavel.ids:
                    if iid in self.registros:self.registros[iid].pop('_resultados_funcoes',None)
            return super().definir_executando(ativo)
    return ResultadosSAJ
