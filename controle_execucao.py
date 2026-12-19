from versao_aplicativo import VERSAO
"""Pausa entre processos, emergência global e avisos do robô integrado."""
import ctypes
import queue
import re
import threading


def posicao_mouse():
    try:
        from ctypes import wintypes
        ponto = wintypes.POINT()
        if ctypes.windll.user32.GetCursorPos(ctypes.byref(ponto)):
            return ponto.x, ponto.y
    except (AttributeError, OSError):
        pass
    return None


def canto_emergencia(ponto):
    return ponto is not None and 0 <= ponto[0] <= 2 and 0 <= ponto[1] <= 2


def codigo_processo(texto):
    return re.sub(r'\D', '', str(texto)) or str(texto)


class SinalExecucao(threading.Event):
    def __init__(self):
        super().__init__()
        self.trava = threading.RLock()
        self.pausa = threading.Event()
        self.ativo = False; self.estado = 'INATIVO'; self.motivo = ''
        self.alvos = (); self.atual = None; self.restantes_pausa = (); self.pausa_imediata = False

    def iniciar(self, alvos):
        with self.trava:
            self.alvos = tuple((str(i), str(p)) for i,p in alvos)
            self.por_processo = {codigo_processo(p):n for n,(_,p) in enumerate(self.alvos)}
            self.atual = None; self.restantes_pausa = (); self.motivo = ''
            self.pausa.clear(); self.clear(); self.ativo = True; self.estado = 'EXECUTANDO'

    def pedir_pausa(self, imediata=False):
        with self.trava:
            if self.ativo and not self.is_set():
                self.pausa.set(); self.estado = 'PAUSANDO'
                if self.pausa_imediata or imediata:
                    inicio=0 if self.atual is None else self.atual
                    self.restantes_pausa=self.alvos[inicio:]
                    self.motivo='PAUSA'; self.set()
                return True
        return False

    def interromper(self, motivo='MANUAL'):
        if motivo=='EMERGENCIA':return self.pedir_pausa(imediata=True)
        with self.trava:
            if not self.ativo or self.motivo == 'EMERGENCIA':
                return False
            self.motivo = motivo; self.estado='PARANDO'; self.set(); return True

    def antes_processo(self, processo):
        with self.trava:
            if not self.ativo or self.is_set():return
            indice = self.por_processo.get(codigo_processo(processo))
            if self.pausa.is_set():
                self.restantes_pausa = self.alvos[indice:] if indice is not None else self.alvos
                self.motivo = 'PAUSA'; self.set(); return
            if indice is not None:self.atual = indice

    def finalizar(self, concluido):
        with self.trava:
            if not self.ativo:return None
            self.ativo = False
            self.estado = ('CONCLUIDO' if concluido and self.motivo=='PAUSA' else
                           'PAUSADO' if self.motivo == 'PAUSA' else
                           'INTERROMPIDO' if self.motivo or not concluido else 'CONCLUIDO')
            return self.estado

    def pendentes(self, escolha='repetir'):
        with self.trava:
            if self.estado == 'PAUSADO':return self.restantes_pausa
            inicio = 0 if self.atual is None else self.atual + int(escolha == 'proximo')
            return self.alvos[inicio:]

    def processo_atual(self):
        with self.trava:
            return self.alvos[self.atual] if self.atual is not None else None


def manter_sobreposta(janela):
    janela.attributes('-topmost', True)
    janela.lift(); janela.focus_force(); janela.update_idletasks()
    try:
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        hwnd = user32.GetAncestor(janela.winfo_id(), 2) or janela.winfo_id()
        retangulo = wintypes.RECT()
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetWindowRect(hwnd, ctypes.byref(retangulo))
        x=max(0,(user32.GetSystemMetrics(0)-(retangulo.right-retangulo.left))//2)
        y=max(0,(user32.GetSystemMetrics(1)-(retangulo.bottom-retangulo.top))//2)
        user32.SetWindowPos.argtypes = [wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
        user32.SetWindowPos(hwnd, wintypes.HWND(-1), x, y, 0, 0, 0x0001|0x0040)
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow(hwnd)
    except (AttributeError, OSError):
        pass


def criar_aplicativo(base, api):
    tk, ttk = api['tk'], api['principal'].ttk

    class AplicativoComControle(base):
        def __init__(self,*args,**kwargs):
            self._controle_pronto = False
            super().__init__(*args,**kwargs)
            self.parar = SinalExecucao()
            self._controle_preparacao = None; self._controle_pedido = None
            self._repetir_explicitos = set(); self._controle_normal = False
            self._controle_dialogo = None; self._controle_assinatura = None
            self._controle_fila = queue.SimpleQueue(); self._controle_sair = threading.Event()
            self._controle_texto = tk.StringVar(master=self.root,value='Continuar')
            self.btn_retomar.configure(textvariable=self._controle_texto,command=self.alternar_pausa)
            self.btn_individual.configure(text='Executar seleção')
            self.btn_retomar_erros.configure(text='Repetir erros')
            exibicao = getattr(self,'_exibicao',None)
            if exibicao is not None:
                for botao,texto in [(self.btn_retomar,'Continuar'),(self.btn_individual,'Executar seleção'),(self.btn_retomar_erros,'Repetir erros')]:
                    if botao in exibicao.botao_original:
                        exibicao.botao_original[botao]=(texto,exibicao.botao_original[botao][1])
            self._controle_pronto = True
            self.root.bind('<Destroy>',self._controle_destruir,add='+')
            self.root.after(50,self._controle_poll)
            threading.Thread(target=self._monitorar_mouse,daemon=True,name='emergencia-mouse').start()
            self.atualizar_botao_retomar()
            from icone_aplicativo import aplicar
            aplicar(self.root)
            from tabelas_integradas import instalar
            instalar(self)
            from historico_controle import instalar as instalar_historico
            instalar_historico(self,ttk)
            from atualizacoes import iniciar
            self.root.after_idle(lambda:iniciar(self,VERSAO))
            self.root.bind('<Control-Shift-U>',lambda event:iniciar(self,VERSAO,manual=True),add='+')

        def _controle_destruir(self,event):
            if event.widget is self.root:self._controle_sair.set()

        def verificar_atualizacoes(self):
            from atualizacoes import iniciar
            iniciar(self,VERSAO,manual=True)

        def modo_execucao(self):
            return 'minutar' if getattr(self,'_min_modo',False) else 'desdobramento' if getattr(self,'_des_modo',False) else 'relacionamento' if getattr(self,'_rel_modo',False) else 'saj'

        def assinatura_controle(self):
            modo=self.modo_execucao()
            if modo=='saj':
                opcoes=tuple((k,v.get()) for k,v in self.acoes_vars.items())
                entrada=tuple((str(i),r.get('processo'),r.get('status'),r.get('observacao'),r.get('codigo'),str(r.get('pdf','')),r.get('erro')) for i,r in self.registros.items())
            elif modo=='minutar':
                opcoes=()
                entrada=tuple((str(r['linha']),tuple(str(v) for v in r['values'])) for r in self.min_dados)
            elif modo=='desdobramento':
                opcoes=tuple((k,v.get()) for k,v in self.desdobrar_opcoes_vars.items())+(self.des_data_inicial.get(),self.des_data_final.get(),self.des_sem_periodo.get())
                entrada=tuple((str(r['linha']),r['processo']) for r in self.des_dados)
            else:
                opcoes=()
                entrada=tuple((str(r['linha']),r['processo'],r.get('documento_original',r['documento'])) for r in self.rel_dados)
            return modo,self.planilha.get(),self.pasta.get(),opcoes,entrada

        def _monitorar_mouse(self):
            while not self._controle_sair.wait(.05):
                if self.parar.ativo and canto_emergencia(posicao_mouse()):
                    if self.parar.interromper('EMERGENCIA'):self._controle_fila.put('emergencia')

        def _controle_poll(self):
            try:
                while True:
                    self._controle_fila.get_nowait()
                    if self.executando:self.estado.set('Pausa imediata solicitada pelo mouse...' if self.parar.motivo=='PAUSA' else 'Parada de emergência solicitada pelo mouse. Aguardando encerramento...')
            except queue.Empty:pass
            from acompanhamento_execucao import acompanhar
            acompanhar(self)
            if not self._controle_sair.is_set():self.root.after(50,self._controle_poll)

        def preparar_controle(self, alvos):
            self._controle_preparacao=tuple((str(i),str(p)) for i,p in alvos)

        def conferir(self):
            if not getattr(self,'_controle_pronto',False) or self.executando:return super().conferir()
            if self.parar.estado in ('PAUSADO','PAUSANDO'):
                self.estado.set('Lote pausado. Use Continuar ou Parar antes de conferir outra lista.');return
            modo=self.modo_execucao()
            def dados():
                return self.min_dados if modo=='minutar' else self.rel_dados if modo=='relacionamento' else self.des_dados if modo=='desdobramento' else self.registros
            antes=dados();retorno=super().conferir()
            if dados() is not antes or modo=='saj' and self.lote_retomavel is None:
                self.parar=SinalExecucao();self._controle_preparacao=None;self._controle_pedido=None
                self._controle_assinatura=None;self._repetir_explicitos=set();self._controle_normal=False
                self.atualizar_botao_retomar()
            return retorno

        def ajustar_ids_continuacao(self, ids, retomar):
            if self._controle_pedido is not None and retomar is True:
                return [i for i,p in self._controle_pedido if i in self.registros]
            return ids

        def ajustar_processos_continuacao(self, processos, retomar):
            if self._controle_pedido is not None and retomar is True:
                processos={i for i,p in self._controle_pedido}
            dados=self.min_dados if self.modo_execucao()=='minutar' else self.des_dados if self.modo_execucao()=='desdobramento' else self.rel_dados
            ordem=list(dict.fromkeys(r['processo'] for r in dados if r['processo'] in processos))
            self.preparar_controle((p,p) for p in ordem)
            return set(ordem)

        def iniciar(self,lote,retomar=False):
            if not self._controle_pronto:return super().iniciar(lote,retomar)
            if self.parar.estado in ('PAUSANDO','PAUSADO') and self._controle_pedido is None:
                self.estado.set('Lote pausado. Use Continuar ou Parar antes de iniciar outro lote.');return
            if self._controle_pedido is not None and self._controle_assinatura!=self.assinatura_controle():
                self.estado.set('A lista ou a configuração mudou. Use Parar e inicie um novo lote.');return
            if self._controle_pedido is None:self._repetir_explicitos=set()
            self._controle_preparacao=None
            return super().iniciar(lote,retomar)

        def evento(self,tipo,dados):
            if tipo=='pausa_saj':self._controle_saj_motivo=str(dados)
            if getattr(self,'_controle_pronto',False) and self.parar.ativo:
                if tipo=='fase' and str(dados).startswith('Execução encerrada:'):self._controle_normal=True
                texto=str(dados).lower()
                if tipo in ('log','fase') and ('parada de emergência' in texto or 'failsafe' in texto):
                    if self.parar.interromper('EMERGENCIA'):self._controle_fila.put('emergencia')
            return super().evento(tipo,dados)

        def encerramento_execucao(self,retorno):
            motivo=str((retorno or {}).get('motivo',''))
            self._controle_normal=motivo.startswith(('CONCLUIDO','FINALIZADO COM'))

        def definir_executando(self,ativo):
            pronto=getattr(self,'_controle_pronto',False)
            if pronto and ativo and not self.executando:
                self._controle_saj_motivo=''
                self._controle_normal=False;self._controle_assinatura=self.assinatura_controle()
                self.parar.pausa_imediata=self.modo_execucao() in ('relacionamento','minutar')
                self.parar.iniciar(self._controle_preparacao or ())
                self._controle_pedido=None
            super().definir_executando(ativo)
            if pronto and not ativo and self.parar.ativo:
                estado=self.parar.finalizar(self._controle_normal)
                self.root.after_idle(lambda e=estado:self._apos_encerramento(e))
            if pronto:self.atualizar_botao_retomar()

        def atualizar_botao_retomar(self):
            super().atualizar_botao_retomar()
            if not getattr(self,'_controle_pronto',False):return
            estado=self.parar.estado
            texto='Pausando...' if estado=='PAUSANDO' else 'Parando...' if estado=='PARANDO' else 'Pausar' if self.executando else 'Continuar'
            if estado=='CONCLUIDO' or estado=='INATIVO' and self.btn_retomar.instate(['disabled']):texto='Pausar'
            self._controle_texto.set(texto)
            if self.executando:
                self.btn_retomar.configure(state='normal' if estado=='EXECUTANDO' else 'disabled')
            elif estado in ('PAUSADO','INTERROMPIDO') and self.parar.alvos:
                self.btn_retomar.configure(state='normal')
            elif estado=='CONCLUIDO':self.btn_retomar.configure(state='disabled')
            if estado in ('PAUSADO','PAUSANDO'):
                self.btn_lote.configure(state='disabled');self.btn_individual.configure(state='disabled')
                self.btn_retomar_erros.configure(state='disabled')
            if not self.executando and estado=='PAUSADO':self.btn_parar.configure(state='normal')

        def alternar_pausa(self):
            if self.executando:
                if self.parar.pedir_pausa():self.estado.set('Pausa imediata solicitada; o processo atual poderá ser retomado.' if self.parar.pausa_imediata else 'Pausando após terminar e registrar o processo atual...')
                self.atualizar_botao_retomar();return
            if self.parar.estado=='PAUSADO':self.continuar_controle('pausa')
            elif self.parar.estado=='INTERROMPIDO' and self.parar.alvos:self.mostrar_escolha_continuacao()
            else:self.iniciar(True,retomar=True)

        def solicitar_parada(self):
            if not getattr(self,'_controle_pronto',False):return super().solicitar_parada()
            if self.parar.estado=='PAUSADO':
                self.parar.estado='INTERROMPIDO';self.parar.motivo='MANUAL'
                self.parar.alvos=self.parar.restantes_pausa;self.parar.atual=None
                self.definir_executando(False);self.estado.set('Pausa encerrada. Use Continuar ou Iniciar lote.');return
            self.parar.interromper('MANUAL')
            return super().solicitar_parada()

        def continuar_controle(self,escolha):
            if self.executando:return
            alvos=self.parar.pendentes(escolha)
            atual=self.parar.processo_atual()
            ids_pendentes={i for i,p in alvos}
            if escolha=='repetir' and atual is not None:self._repetir_explicitos={atual[0]}
            elif escolha in ('pausa','repetir'):self._repetir_explicitos &= ids_pendentes
            else:self._repetir_explicitos=set()
            if escolha=='proximo' and atual is not None:
                self.evento('log','Operador escolheu seguir ao próximo processo após interrupção: '+atual[1])
            self.fechar_aviso_controle()
            if not alvos:
                self.parar.estado='CONCLUIDO';self.atualizar_botao_retomar()
                self.mostrar_aviso('Lista encerrada','Não há próximo processo neste lote. Confira os resultados e eventuais pendências.',[('OK',self.fechar_aviso_controle)])
                return
            self._controle_pedido=alvos
            try:self.iniciar(True,retomar=True)
            finally:
                if not self.executando:self._controle_pedido=None;self._repetir_explicitos=set()

        def _apos_encerramento(self,estado):
            if self.executando:return
            if estado=='PAUSADO':
                proximos=self.parar.pendentes()
                self.estado.set('Pausado — próximo processo: '+(proximos[0][1] if proximos else 'fim da lista'))
            elif estado=='INTERROMPIDO':
                self.estado.set('Parada de emergência pelo mouse. Escolha como continuar.' if self.parar.motivo=='EMERGENCIA' else 'Execução interrompida. Use Continuar ou Iniciar lote.')
                if self.parar.motivo=='SAJ':
                    motivo=getattr(self,'_controle_saj_motivo','O SAJ não permitiu confirmar a tela para continuar.')
                    self.estado.set('Pausado por indisponibilidade do SAJ. Use Continuar após restabelecer a tela.')
                    self.mostrar_aviso('SAJ indisponível',motivo+'\n\nOs processos restantes e as ações confirmadas foram preservados.\n\nRestabeleça o SAJ e use Continuar.',[('Continuar...',self.mostrar_escolha_continuacao),('Fechar',self.fechar_aviso_controle)])
                elif self.parar.motivo=='EMERGENCIA':
                    atual=self.parar.processo_atual()
                    self.mostrar_aviso('Parada de emergência','Execução interrompida pelo canto superior esquerdo do mouse.\n\nÚltimo processo: '+(atual[1] if atual else 'nenhum processo iniciado')+'\n\nEscolha iniciar a lista do começo ou continuar.',
                                       [('Iniciar lote do começo',self.reiniciar_controle),('Continuar...',self.mostrar_escolha_continuacao),('Fechar',self.fechar_aviso_controle)])
            elif estado=='CONCLUIDO':
                self.mostrar_aviso('Lote concluído','O robô terminou a lista desta execução.\n\nConfira os resultados e as ocorrências registradas na interface.',[('OK',self.fechar_aviso_controle)])
            self.atualizar_botao_retomar()

        def reiniciar_controle(self):
            self.fechar_aviso_controle();self._controle_pedido=None;self._repetir_explicitos=set()
            self.parar.estado='INATIVO'
            self.iniciar(True)

        def mostrar_escolha_continuacao(self):
            self.fechar_aviso_controle();atual=self.parar.processo_atual()
            if atual is None:
                botoes=[('Continuar no primeiro processo',lambda:self.continuar_controle('repetir'))]
            else:
                botoes=[('Repetir último processo',lambda:self.continuar_controle('repetir')),
                        ('Seguir para o próximo',lambda:self.continuar_controle('proximo'))]
            botoes.append(('Cancelar',self.fechar_aviso_controle))
            self.mostrar_aviso('Continuar execução','Último processo: '+(atual[1] if atual else 'nenhum processo iniciado')+'\n\nComo deseja continuar?',botoes)

        def fechar_aviso_controle(self):
            janela=self._controle_dialogo;self._controle_dialogo=None
            if janela is not None and janela.winfo_exists():
                try:janela.grab_release()
                except tk.TclError:pass
                janela.destroy()

        def mostrar_aviso(self,titulo,texto,botoes):
            self.fechar_aviso_controle()
            janela=self._controle_dialogo=tk.Toplevel(self.root)
            janela.title(titulo);janela.resizable(False,False)
            azul='#123e67'; fundo='#ffffff'; cinza='#536578'
            janela.configure(bg=fundo)
            cab=tk.Frame(janela,bg=azul);cab.pack(fill='x')
            tk.Label(cab,text='SAJ  |  ROBÔ INTEGRADO',bg=azul,fg='#d7e7f5',
                     font=('Segoe UI',8,'bold')).pack(anchor='w',padx=20,pady=(12,4))
            tk.Label(cab,text=titulo,bg=azul,fg='white',font=('Segoe UI',14,'bold')).pack(anchor='w',padx=20,pady=(0,13))
            quadro=tk.Frame(janela,bg=fundo);quadro.pack(fill='both',expand=True,padx=20,pady=(16,12))
            tk.Label(quadro,text=texto,bg=fundo,fg=cinza,font=('Segoe UI',10),
                     justify='left',wraplength=420).pack(anchor='w')
            tk.Frame(janela,bg='#e4eaf0',height=1).pack(fill='x')
            barra=tk.Frame(janela,bg='#f5f8fb');barra.pack(fill='x')
            for indice,(rotulo,comando) in enumerate(botoes):
                primario=indice==0
                botao=tk.Button(barra,text=rotulo,command=comando,
                    font=('Segoe UI',9,'bold' if primario else 'normal'),
                    bg=azul if primario else '#f5f8fb',fg='white' if primario else azul,
                    activebackground='#205887' if primario else '#e6eef6',
                    activeforeground='white' if primario else azul,
                    relief='flat',bd=0,highlightthickness=0,cursor='hand2',padx=13,pady=8)
                botao.pack(side='left',padx=(16 if indice==0 else 0,8),pady=12)
            janela.protocol('WM_DELETE_WINDOW',self.fechar_aviso_controle)
            janela.update_idletasks()
            largura=max(400,janela.winfo_reqwidth());altura=janela.winfo_reqheight()
            largura=min(janela.winfo_screenwidth()-32,largura)
            altura=min(janela.winfo_screenheight()-32,altura)
            x=max(0,(janela.winfo_screenwidth()-largura)//2);y=max(0,(janela.winfo_screenheight()-altura)//2)
            janela.geometry(f'{largura}x{altura}+{x}+{y}');janela.update_idletasks()
            janela.grab_set();manter_sobreposta(janela)

    return AplicativoComControle
