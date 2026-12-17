"""Janela compacta: fechar mantém o download em segundo plano."""
from tkinter import Toplevel,Frame,Label,DoubleVar,ttk
class JanelaDownload:
    def __init__(self,app,info,cancelar,instalar):
        self.app=app;self.instalar=instalar;self.pronto=None
        w=self.window=Toplevel(app.root);w.withdraw();w.title('Atualização do Robô Sisbajud');w.transient(app.root);w.resizable(False,False);w.configure(bg='#ffffff');w.protocol('WM_DELETE_WINDOW',self.ocultar)
        cab=Frame(w,bg='#07376e',padx=20,pady=12);cab.pack(fill='x')
        Label(cab,text='Atualização do Robô Sisbajud',bg='#07376e',fg='white',font=('Segoe UI',11,'bold')).pack(anchor='w')
        Label(cab,text='Versão '+info['versao'].lstrip('v'),bg='#07376e',fg='#d6e8fc',font=('Segoe UI',9)).pack(anchor='w',pady=(3,0))
        corpo=Frame(w,bg='white',padx=20,pady=14);corpo.pack(fill='both',expand=True)
        self.texto=Label(corpo,text='Iniciando download…',bg='white',fg='#193650',font=('Segoe UI',10,'bold'),anchor='w');self.texto.pack(fill='x')
        self.valor=DoubleVar(master=w,value=0);self.barra=ttk.Progressbar(corpo,variable=self.valor,maximum=100,length=370);self.barra.pack(fill='x',pady=(10,6))
        self.detalhe=Label(corpo,text='O arquivo será verificado antes da instalação.',bg='white',fg='#637b95',font=('Segoe UI',9),anchor='w',wraplength=370,justify='left');self.detalhe.pack(fill='x')
        self.botoes=Frame(corpo,bg='white');self.botoes.pack(fill='x',pady=(14,0))
        ttk.Button(self.botoes,text='Em segundo plano',command=self.ocultar).pack(side='left')
        def pedir_cancelamento():
            cancelar();self.texto.configure(text='Cancelando download…');self.btn_cancelar.configure(state='disabled')
        self.btn_cancelar=ttk.Button(self.botoes,text='Cancelar',command=pedir_cancelamento);self.btn_cancelar.pack(side='right')
        w.update_idletasks();largura,altura=420,w.winfo_reqheight()
        x=max(0,min(app.root.winfo_rootx()+(app.root.winfo_width()-largura)//2,w.winfo_screenwidth()-largura));y=max(0,min(app.root.winfo_rooty()+(app.root.winfo_height()-altura)//2,w.winfo_screenheight()-altura))
        w.geometry(f'{largura}x{altura}+{x}+{y}');self.mostrar()
    def mostrar(self):self.window.deiconify();self.window.lift()
    def ocultar(self):self.window.withdraw()
    def atualizar(self,n,total):
        percentual=int(n*100/total) if total else 0;self.valor.set(percentual);self.texto.configure(text=f'Baixando atualização… {percentual}%')
        self.detalhe.configure(text=f'{n/1024**2:.1f} MB de {total/1024**2:.1f} MB'.replace('.',','))
    def concluido(self,path):
        self.pronto=path;self.valor.set(100);self.texto.configure(text='Atualização pronta para instalar');self.detalhe.configure(text='Download concluído e integridade verificada.')
        for b in self.botoes.winfo_children():b.destroy()
        ttk.Button(self.botoes,text='Instalar depois',command=self.ocultar).pack(side='left');ttk.Button(self.botoes,text='Instalar agora',command=lambda:self.instalar(path)).pack(side='right');self.mostrar()
    def fechar(self):self.window.destroy()
