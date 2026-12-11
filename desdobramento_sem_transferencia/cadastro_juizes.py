"""Cadastro local editável, independente do pacote e persistido atomicamente."""
import json,os
from pathlib import Path
from .ocr_juiz import chave_nome,validar_nome

INICIAIS=(
 'FERNANDA CHUEIRI WEINGRILL','LUCAS GIACOMINI PRIULE','MARIANA FALAVIGNA BRANDAO',
 'MARCO ANTONIO CHAZAINE PEREIRA','ISABELLA DE SOUZA CIASCA NORCIA','TAIANA JOSVIAK D AVILA',
)

def caminho_padrao():
 return Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.config')))/'RoboSisbajudDesdobramentoSemTransferencia'/'juizes.json'

def validar(nomes):
 if not isinstance(nomes,(list,tuple)):raise ValueError('Lista de juízes inválida.')
 saida=[];vistos=set()
 for nome in nomes:
  try:nome=validar_nome(nome).upper()
  except RuntimeError as exc:raise ValueError(str(exc)) from exc
  chave=chave_nome(nome)
  if chave in vistos:raise ValueError('Juiz repetido: '+nome)
  vistos.add(chave);saida.append(nome)
 return saida

def salvar(nomes,caminho=None):
 nomes=validar(nomes);p=Path(caminho or caminho_padrao());p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp.json')
 try:
  with tmp.open('w',encoding='utf-8') as f:json.dump(nomes,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
  os.replace(tmp,p)
 finally:tmp.unlink(missing_ok=True)
 return nomes

def carregar(caminho=None):
 p=Path(caminho or caminho_padrao())
 try:return validar(json.loads(p.read_text(encoding='utf-8')))
 except FileNotFoundError:return salvar(list(INICIAIS),p)
 except (ValueError,TypeError) as exc:raise ValueError('Cadastro de juízes inválido; revise em Configurações. O arquivo foi preservado.') from exc
