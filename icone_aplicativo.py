"""Identidade visual da aplicação; não altera nenhum controle ou rotina."""
from pathlib import Path
import sys
APP_ID='RoboSisbajud.Integrado'
def preparar_windows():
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
def aplicar(root):
    p=Path(__file__).resolve().parent/'recursos'/'robo_sisbajud_barras_vetorial.ico'
    if sys.platform=='win32':
        root.iconbitmap(str(p));root.iconbitmap(default=str(p))
    else:
        import tkinter as tk
        root._icone_oficial=tk.PhotoImage(file=str(p.with_suffix('.png')));root.iconphoto(True,root._icone_oficial)
