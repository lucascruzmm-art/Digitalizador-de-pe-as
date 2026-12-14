"""Ensaio Tk dos cinco avisos: dimensões e comandos, sem consultar sistemas."""
import sys,os
if os.name != "nt" and not os.environ.get("DISPLAY"):
 print("Ensaio visual requer display; teste de controle disponível separadamente.");raise SystemExit(0)
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace as NS
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import controle_execucao as c
r=tk.Tk();r.withdraw();C=c.criar_aplicativo(object,{'tk':tk,'principal':NS(ttk=ttk)});x=object.__new__(C);x.root=r;x._controle_dialogo=None
for titulo,texto,botoes in [('Lote concluído','O robô terminou a lista desta execução.\n\nConfira os resultados e as ocorrências registradas na interface.',['OK']),('SAJ indisponível','Não foi possível confirmar a tela do SAJ.\n\nOs processos restantes e as ações confirmadas foram preservados.\n\nRestabeleça o SAJ e use Continuar.',['Continuar...','Fechar']),('Parada de emergência','Execução interrompida pelo canto superior esquerdo do mouse.\n\nÚltimo processo: 1500001-00.2026.8.26.0090\n\nEscolha iniciar a lista do começo ou continuar.',['Iniciar lote do começo','Continuar...','Fechar']),('Continuar execução','Último processo: 1500001-00.2026.8.26.0090\n\nComo deseja continuar?',['Repetir último processo','Seguir para o próximo','Cancelar']),('Lista encerrada','Não há próximo processo neste lote. Confira os resultados e eventuais pendências.',['OK'])]:
 chamados=[];x.mostrar_aviso(titulo,texto,[(b,lambda b=b:chamados.append(b)) for b in botoes]);r.update();j=x._controle_dialogo
 assert j.winfo_width()<640,(titulo,j.winfo_width())
 barra=j.winfo_children()[-1]
 for botao in barra.winfo_children():botao.invoke()
 assert chamados==botoes
 print(titulo,j.winfo_width(),j.winfo_height())
 if titulo=='Lote concluído' and '--capturar' in sys.argv:
  from PIL import ImageGrab
  ImageGrab.grab(bbox=(j.winfo_rootx(),j.winfo_rooty(),j.winfo_rootx()+j.winfo_width(),j.winfo_rooty()+j.winfo_height()),xdisplay=':98').save('/workspace/output/aviso_saj_1_3_76.png')
 x.fechar_aviso_controle();r.update();assert x._controle_dialogo is None
r.destroy()
