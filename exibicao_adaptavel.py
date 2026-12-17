"""Ajustes de geometria e apresentação; não altera motores ou preferências operacionais."""
import os


def tamanho_inicial(area):
    x,y,largura,altura=area
    w=max(320,min(1600,largura-32));h=max(240,min(1040,altura-64))
    return w,h,x+max(0,(largura-w)//2),y+16


def area_util(root):
    if os.name=='nt':
        try:
            import ctypes
            from ctypes import wintypes
            class MONITORINFO(ctypes.Structure):
                _fields_=[('cbSize',wintypes.DWORD),('rcMonitor',wintypes.RECT),('rcWork',wintypes.RECT),('dwFlags',wintypes.DWORD)]
            user=ctypes.windll.user32
            user.MonitorFromWindow.argtypes=[wintypes.HWND,wintypes.DWORD];user.MonitorFromWindow.restype=wintypes.HANDLE
            user.GetMonitorInfoW.argtypes=[wintypes.HANDLE,ctypes.POINTER(MONITORINFO)]
            info=MONITORINFO();info.cbSize=ctypes.sizeof(info)
            user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];user.GetAncestor.restype=wintypes.HWND
            hwnd=user.GetAncestor(root.winfo_id(),2) or root.winfo_id()
            if user.GetMonitorInfoW(user.MonitorFromWindow(hwnd,2),ctypes.byref(info)):
                r=info.rcWork;return r.left,r.top,r.right-r.left,r.bottom-r.top
        except (AttributeError,OSError,ValueError):pass
    return root.winfo_vrootx(),root.winfo_vrooty(),root.winfo_screenwidth(),root.winfo_screenheight()


def compacto(largura,altura,escala):
    fator=max(.75,float(escala)/(96/72))
    return altura/fator<720 or largura/fator<1150


def criar_aplicativo(base,api):
    tk,ttk=api['tk'],api['principal'].ttk

    class Exibicao:
        def __init__(self,app):
            self.app=app;self.root=app.root;self.pendente=None;self.modo=None
            self.corpo=app.abas.master;self.rodape=app.btn_lote.master.master
            self.header=next(w for w in self.root.winfo_children() if isinstance(w,tk.Frame) and w.winfo_manager()=='pack')
            self.header_lugares=[(w,w.place_info(),str(w.cget('font')) if isinstance(w,tk.Label) else None) for w in self.header.winfo_children() if w.winfo_manager()=='place']
            self.notebook_style=app.abas.cget('style')
            self.canvas=app.caixa_ignorar_erros.master.master
            self.botoes=[app.btn_lote,app.btn_individual,app.btn_retomar,app.btn_retomar_erros,app.btn_parar,app.btn_exportar]
            self.botao_original={w:(w.cget('text'),w.cget('style')) for w in self.botoes}
            self.botoes_pack={w:w.pack_info() for w in self.botoes}
            self.styles=ttk.Style(self.root)
            self.styles.configure('Adaptavel.TButton',padding=(5,3),font=('Segoe UI',9))
            self.styles.configure('Adaptavel.Treeview.Heading',padding=(6,5))
            self.styles.configure('Adaptavel.TNotebook.Tab',padding=(10,4),font=('Segoe UI',9,'bold'))
            # Todos os controles originais continuam sendo a fonte das ações e estados.
            self.partes={int(w.grid_info()['row']):w for w in app.des_frame.winfo_children() if w.winfo_manager()=='grid'}
            self.toolbar=self.partes[0];self.seletor=self.partes[1];self.periodo=self.partes[2]
            self.summary=self.partes[3];self.acoes=self.partes[4];self.body=self.partes[5];self.bottom=self.partes[6]
            self.partes_grid={w:dict(w.grid_info()) for w in self.partes.values()}
            self.partes_padding={w:w.cget('padding') for w in self.partes.values() if isinstance(w,ttk.Frame)}
            self.des_botoes=[app.des_abrir,app.des_verificar,app.des_juizes_botao]
            self.des_originais={w:(w.cget('text'),w.cget('style')) for w in self.des_botoes}
            self.indicador_pack=app.des_indicador.pack_info();self.titulo_font=app.des_titulo.cget('font')
            self.formatos=[w for w in self.periodo.winfo_children() if isinstance(w,ttk.Label) and str(w.cget('text'))=='DD/MM/AAAA']
            self.resumo=tk.StringVar(master=self.root)
            self.linha=ttk.Label(app.des_frame,textvariable=self.resumo,style='Desdobramento.White.TLabel',font=('Segoe UI',8),padding=(5,1))
            self.fim=ttk.Frame(app.des_frame,style='Sidebar.TFrame',padding=(4,3))
            ttk.Label(self.fim,textvariable=app.des_execucao,style='Desdobramento.White.TLabel').pack(side='left')
            self.atalhos=[]
            for fonte,texto in [(app.des_excluir,'Remover'),(app.des_resultados_botao,'Resultados'),(app.des_modelo_botao,'Modelo')]:
                copia=ttk.Button(self.fim,text=texto,command=fonte.invoke,style='Adaptavel.TButton')
                copia.pack(side='right',padx=2);self.atalhos.append((copia,fonte))
            # O painel de relacionamento usa a mesma apresentação compacta.
            self.rel_partes={int(w.grid_info()['row']):w for w in app.rel_frame.winfo_children() if w.winfo_manager()=='grid'}
            self.rel_toolbar,self.rel_seletor,self.rel_summary,self.rel_acoes,self.rel_body,self.rel_bottom=[self.rel_partes[i] for i in range(6)]
            self.rel_grid={w:dict(w.grid_info()) for w in self.rel_partes.values()}
            self.rel_padding={w:w.cget('padding') for w in self.rel_partes.values()}
            self.rel_botoes=[app.rel_abrir,app.rel_verificar]
            self.rel_originais={w:(w.cget('text'),w.cget('style')) for w in self.rel_botoes}
            self.rel_indicador_pack=app.rel_indicador.pack_info()
            self.rel_resumo=tk.StringVar(master=self.root)
            self.rel_linha=ttk.Label(app.rel_frame,textvariable=self.rel_resumo,style='Relacionamento.White.TLabel',font=('Segoe UI',8),padding=(5,1))
            self.rel_fim=ttk.Frame(app.rel_frame,style='Sidebar.TFrame',padding=(4,3))
            ttk.Label(self.rel_fim,textvariable=app.rel_execucao,style='Relacionamento.White.TLabel').pack(side='left')
            self.rel_atalhos=[]
            for fonte,texto in [(app.rel_excluir,'Remover'),(app.rel_resultados_botao,'Resultados')]:
                copia=ttk.Button(self.rel_fim,text=texto,command=fonte.invoke,style='Adaptavel.TButton')
                copia.pack(side='right',padx=2);self.rel_atalhos.append((copia,fonte))
            self.saj_barra=app.btn_excluir.master
            self.saj_painel=self.saj_barra.master
            self.saj_padding=self.saj_painel.cget('padding')
            self.saj_barra_padding=self.saj_barra.cget('padding')
            self.saj_grid=dict(self.saj_barra.grid_info())
            self.saj_cards={w:dict(w.pack_info()) for w in self.saj_barra.winfo_children() if isinstance(w,tk.Frame) and w.winfo_manager()=='pack'}
            self.saj_excluir=(app.btn_excluir.cget('text'),app.btn_excluir.cget('style'))
            self.saj_resumo=tk.StringVar(master=self.root)
            self.saj_linha=ttk.Label(self.saj_barra,textvariable=self.saj_resumo,style='Desdobramento.White.TLabel',font=('Segoe UI',8))
            app.resumo.trace_add('write',lambda *args:self.atualizar_resumo())
            app.rel_conexao.trace_add('write',lambda *args:self.atualizar_resumo())
            app.rel_resumo.trace_add('write',lambda *args:self.atualizar_resumo())
            app.des_conexao.trace_add('write',lambda *args:self.atualizar_resumo())
            x,y,w,h=area_util(self.root)
            self.root.minsize(min(880,max(320,w-32)),min(440,max(240,h-64)))
            self.root.state('normal')
            largura,altura,px,py=tamanho_inicial((x,y,w,h))
            self.root.geometry(f'{largura}x{altura}{px:+d}{py:+d}')
            self.root.bind('<Configure>',self.agendar,add='+')
            self.root.after_idle(self.aplicar)

        def agendar(self,event=None):
            if event is not None and event.widget is not self.root:return
            if self.pendente is not None:self.root.after_cancel(self.pendente)
            self.pendente=self.root.after(80,self.aplicar)

        def atualizar_resumo(self):
            self.resumo.set(' | '.join(str(w.cget('text')).replace(' com pendência',' pendências').replace(' salvos','') for w in self.app.des_cards)+'  ·  '+self.app.des_conexao.get().replace('Navegador desconectado','Desconectado'))
            for copia,fonte in self.atalhos:copia.configure(state='disabled' if fonte.instate(['disabled']) else 'normal')
            self.rel_resumo.set(self.app.rel_resumo.get()+'  ·  '+self.app.rel_conexao.get().replace('Navegador desconectado','Desconectado'))
            for copia,fonte in self.rel_atalhos:copia.configure(state='disabled' if fonte.instate(['disabled']) else 'normal')
            total=len(self.app.registros);validos=sum(not r.get('erro') for r in self.app.registros.values())
            self.saj_resumo.set(f'{total} processos | {validos} válidos | {total-validos} com pendência')

        def aplicar(self):
            self.pendente=None
            if not self.root.winfo_exists():return
            a=self.app;w,h=self.root.winfo_width(),self.root.winfo_height();escala=float(self.root.tk.call('tk','scaling'))
            pequeno=compacto(w,h,escala)
            if pequeno!=self.modo:
                self.modo=pequeno
                rail=106;alto=58 if pequeno else 76
                self.header.configure(height=alto);a.rail_visual.place_configure(y=alto,width=rail,height=-alto)
                for widget,info,font in self.header_lugares:
                    if font is not None:
                        widget.place_configure(y=round(float(info.get('y',0))*alto/76))
                        if pequeno and str(widget.cget('text'))=='Robô Sisbajud TJSP':widget.configure(font=('Segoe UI',13,'bold'))
                        else:widget.configure(font=font)
                self.corpo.pack_configure(padx=(rail,4));self.rodape.pack_configure(padx=(rail,4))
                self.corpo.columnconfigure(0,minsize=290 if pequeno else 328)
                self.canvas.configure(width=276 if pequeno else 314)
                a.abas.configure(style='Adaptavel.TNotebook' if pequeno else self.notebook_style)
                for tree in (a.tabela,a.des_tabela,a.rel_tabela)+((a.min_tabela,) if hasattr(a,'min_tabela') else ()):tree.configure(style='Adaptavel.Treeview' if pequeno else 'Treeview')
                from tkinter.font import Font
                self.styles.configure('Adaptavel.Treeview',rowheight=max(26,Font(root=self.root,font=self.styles.lookup('Treeview','font')).metrics('linespace')+4))
                for widget,(texto,style) in self.botao_original.items():
                    novo='Adaptavel.'+(str(style) or 'TButton')
                    self.styles.configure(novo,padding=(5,4),font=('Segoe UI',9))
                    widget.configure(style=novo if pequeno else style,text=({'Executar selecionado':'Selecionado','Executar seleção':'Seleção','Retomar lote':'Retomar','Exportar relatório':'Exportar'}.get(str(texto),texto) if pequeno else texto))
                    if widget.winfo_manager()=='pack':widget.pack_configure(padx=(0,3 if pequeno else 7))
                if pequeno:self.ativar_compacto()
                else:self.restaurar()
            if pequeno:
                colunas=3 if sum(w.winfo_reqwidth()+6 for w in self.botoes)>self.root.winfo_width()-138 else 6
                for widget in self.botoes:
                    if widget.winfo_manager()=='pack':widget.pack_forget()
                for i,widget in enumerate(self.botoes):
                    widget.grid(row=i//colunas,column=i%colunas,sticky='ew',padx=3,pady=1)
                for i in range(6):self.botoes[0].master.columnconfigure(i,weight=1 if i<colunas else 0)
            self.linha.configure(wraplength=max(200,a.des_frame.winfo_width()-18))
            self.rel_linha.configure(wraplength=max(200,a.rel_frame.winfo_width()-18))
            self.saj_linha.configure(wraplength=max(140,self.saj_barra.winfo_width()-a.btn_excluir.winfo_reqwidth()-24))
            a.des_titulo.configure(wraplength=max(200,a.des_frame.winfo_width()-24))
            self.atualizar_resumo()
            a.root.after_idle(a.des_atualizar_visual)
            a.root.after_idle(a.rel_atualizar_visual)

        def ativar_compacto(self):
            a=self.app
            for frame in self.partes.values():frame.grid_configure(columnspan=2,pady=0)
            a.des_frame.configure(padding=3);a.des_frame.columnconfigure(0,weight=0);a.des_frame.columnconfigure(1,weight=1)
            self.toolbar.grid_configure(row=0,column=0,columnspan=1,sticky='w');self.toolbar.configure(padding=(4,3))
            self.seletor.grid_configure(row=0,column=1,columnspan=1,sticky='ew');self.seletor.configure(padding=(4,3));a.des_combo.configure(width=10)
            a.des_indicador.pack_forget()
            for widget,texto in zip(self.des_botoes,('Navegador','Conexão','Juízes')):widget.configure(text=texto,style='Adaptavel.TButton')
            self.periodo.configure(padding=(5,3));a.des_titulo.grid_remove()
            for widget in (a.des_entrada_inicial,a.des_entrada_final):widget.configure(width=10);widget.grid_configure(padx=4)
            for widget in self.formatos:widget.grid_remove()
            self.summary.grid_remove();self.acoes.grid_remove();self.bottom.grid_remove()
            self.linha.grid(row=3,column=0,columnspan=2,sticky='ew',pady=1)
            self.fim.grid(row=6,column=0,columnspan=2,sticky='ew',pady=1)
            a.des_frame.rowconfigure(5,minsize=112)
            for frame in self.rel_partes.values():frame.grid_configure(columnspan=2,pady=0)
            a.rel_frame.configure(padding=3);a.rel_frame.columnconfigure(0,weight=0);a.rel_frame.columnconfigure(1,weight=1)
            self.rel_toolbar.grid_configure(row=0,column=0,columnspan=1,sticky='w');self.rel_toolbar.configure(padding=(4,3))
            self.rel_seletor.grid_configure(row=0,column=1,columnspan=1,sticky='ew');self.rel_seletor.configure(padding=(4,3));a.rel_combo.configure(width=10)
            a.rel_indicador.pack_forget()
            for widget,texto in zip(self.rel_botoes,('Navegador','Conexão')):widget.configure(text=texto,style='Adaptavel.TButton')
            self.rel_summary.grid_remove();self.rel_acoes.grid_remove();self.rel_bottom.grid_remove()
            self.rel_linha.grid(row=2,column=0,columnspan=2,sticky='ew',pady=1)
            self.rel_fim.grid(row=5,column=0,columnspan=2,sticky='ew',pady=1)
            a.rel_frame.rowconfigure(4,minsize=112)
            self.saj_painel.configure(padding=3);self.saj_painel.rowconfigure(1,minsize=112)
            self.saj_barra.configure(padding=(5,3));self.saj_barra.grid_configure(pady=(1,2))
            for widget in self.saj_cards:widget.pack_forget()
            self.saj_linha.pack(side='left',fill='x',expand=True,before=a.btn_excluir)
            a.btn_excluir.configure(text='Remover',style='Adaptavel.TButton')

        def restaurar(self):
            a=self.app
            self.linha.grid_remove();self.fim.grid_remove();a.des_combo.configure(width=20)
            for widget in self.botoes:widget.grid_forget()
            for widget,info in self.botoes_pack.items():widget.pack(**{k:v for k,v in info.items() if k!='in'})
            for frame,info in self.partes_grid.items():frame.grid(**{k:v for k,v in info.items() if k!='in'});frame.configure(padding=self.partes_padding[frame])
            a.des_frame.configure(padding=8);a.des_frame.columnconfigure(0,weight=1);a.des_frame.columnconfigure(1,weight=0)
            a.des_indicador.pack(**{k:v for k,v in self.indicador_pack.items() if k!='in'})
            for widget,(texto,style) in self.des_originais.items():widget.configure(text=texto,style=style)
            a.des_titulo.configure(font=self.titulo_font);a.des_titulo.grid()
            a.des_entrada_inicial.configure(width=12);a.des_entrada_inicial.grid_configure(padx=(6,18))
            a.des_entrada_final.configure(width=12);a.des_entrada_final.grid_configure(padx=(6,12))
            for widget in self.formatos:widget.grid()
            a.des_frame.rowconfigure(5,minsize=112)
            self.rel_linha.grid_remove();self.rel_fim.grid_remove();a.rel_combo.configure(width=20)
            for frame,info in self.rel_grid.items():frame.grid(**{k:v for k,v in info.items() if k!='in'});frame.configure(padding=self.rel_padding[frame])
            a.rel_frame.configure(padding=8);a.rel_frame.columnconfigure(0,weight=1);a.rel_frame.columnconfigure(1,weight=0)
            a.rel_indicador.pack(**{k:v for k,v in self.rel_indicador_pack.items() if k!='in'})
            for widget,(texto,style) in self.rel_originais.items():widget.configure(text=texto,style=style)
            a.rel_frame.rowconfigure(4,minsize=112)
            self.saj_linha.pack_forget();self.saj_painel.configure(padding=self.saj_padding)
            self.saj_barra.configure(padding=self.saj_barra_padding);self.saj_barra.grid(**{k:v for k,v in self.saj_grid.items() if k!='in'})
            for widget,info in self.saj_cards.items():widget.pack(**{k:v for k,v in info.items() if k!='in'})
            a.btn_excluir.configure(text=self.saj_excluir[0],style=self.saj_excluir[1])

    class Adaptavel(base):
        def __init__(self,root):
            self._exibicao=None
            super().__init__(root)
            self._exibicao=Exibicao(self)

        def des_renderizar(self):
            super().des_renderizar()
            if self._exibicao:self._exibicao.atualizar_resumo()

        def definir_executando(self,ativo):
            super().definir_executando(ativo)
            if self._exibicao:self._exibicao.atualizar_resumo()

        def atualizar_opcoes(self):
            super().atualizar_opcoes()
            if self._exibicao:self._exibicao.agendar()

    return Adaptavel
