"""Ícone da janela e atualização de atalho sem mudar seu destino."""
import sys,tempfile,tkinter as tk
from pathlib import Path
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
from icone_aplicativo import preparar_windows,aplicar
preparar_windows();r=tk.Tk();r.title('Robô Sisbajud — Verificação do ícone oficial')
try:
 aplicar(r);r.update()
 import ctypes
 from ctypes import wintypes
 u=ctypes.windll.user32;u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
 u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];u.SendMessageW.restype=ctypes.c_ssize_t
 hwnd=u.GetAncestor(r.winfo_id(),2)
 assert u.SendMessageW(hwnd,0x007F,0,0) or u.SendMessageW(hwnd,0x007F,1,0)
 import win32com.client
 from instalador_atalhos import atualizar
 with tempfile.TemporaryDirectory() as t:
  p=Path(t);(p/'recursos').mkdir();import shutil;shutil.copy2(b/'recursos/robo_sisbajud.ico',p/'recursos/robo_sisbajud.ico');shutil.copy2(b/'recursos/robo_sisbajud_barras_vetorial.ico',p/'recursos/robo_sisbajud_barras_vetorial.ico')
  w=win32com.client.Dispatch('WScript.Shell');lnk=p/'Robô Sisbajud personalizado.lnk';s=w.CreateShortcut(str(lnk));s.TargetPath=sys.executable;s.Arguments='-I "'+str(b/'iniciar_instalado.py')+'"';s.Save();antes=(s.TargetPath,s.Arguments)
  assert atualizar(p,[p]);s=w.CreateShortcut(str(lnk));assert (s.TargetPath,s.Arguments)==antes;assert 'robo_sisbajud.ico' in s.IconLocation
  taskbar=p/'TaskBar';taskbar.mkdir();atalho=taskbar/lnk.name;shutil.copy2(lnk,atalho);assert atualizar(p,[taskbar]);s=w.CreateShortcut(str(atalho));assert (s.TargetPath,s.Arguments)==antes;assert 'robo_sisbajud_barras_vetorial.ico' in s.IconLocation
 # Evidência visual, sem alterar outros elementos do aplicativo.
 from PIL import ImageGrab
 r.geometry('480x180+40+40');tk.Label(r,text='Ícone oficial aplicado à janela e à barra de tarefas.').pack(pady=30);r.update()
 saida=b/'dist/validacao';saida.mkdir(parents=True,exist_ok=True);ImageGrab.grab().save(saida/'icone_windows.png')
 print('PASSOU: ícone da janela/tarefa e atalho com destino preservado.')
finally:r.destroy()
