from pathlib import Path
from decimal import Decimal
from hashlib import sha256
import json,os,threading,time
from openpyxl import Workbook,load_workbook
from planilha_base import HEADERS,normalize,normalize_document,parse_money,validate


def carregar(caminho):
    w=load_workbook(caminho,read_only=True,data_only=False)
    try:
        rows=w.worksheets[0].iter_rows();first=next(rows,())
        aliases={normalize(h):i for i,h in enumerate(HEADERS)}
        aliases.update({'processo':1,'numero processo':1,'documento':4,'cpf/cnpj':4,'valor':5})
        indices={}
        for i,c in enumerate(first):
            h=normalize(c.value)
            if h in aliases:
                k=aliases[h]
                if k in indices:raise ValueError('Coluna repetida: '+HEADERS[k])
                indices[k]=i
        if len(indices)!=6:raise ValueError('Use as seis colunas do modelo: '+', '.join(HEADERS))
        dados=[]
        for linha,cells in enumerate(rows,2):
            if not any(c.value is not None for c in cells):continue
            values=[cells[indices[i]].value if indices[i]<len(cells) else None for i in range(6)]
            values=[v.strip() if isinstance(v,str) else v for v in values]
            try:
                cell=cells[indices[4]]
                values[4]=normalize_document(cell.value,cell.number_format)
            except (ValueError,IndexError):pass
            erros=validate(values)
            if any(c.data_type in ('f','e') for c in cells):erros.append('Fórmula ou erro Excel: utilize valores fixos')
            dados.append(dict(linha=linha,values=values,erro=' | '.join(erros),resultado='Não apto: '+' | '.join(erros) if erros else 'Pronto'))
        return dados
    finally:w.close()


def modelo(caminho):
    caminho=Path(caminho).with_suffix('.xlsx');w=Workbook();s=w.active;s.title='Minutar';s.append(HEADERS)
    for c in 'ABCDEF':s.column_dimensions[c].width=32
    for n in range(2,502):
        s.cell(n,2).number_format='@';s.cell(n,5).number_format='@';s.cell(n,6).number_format='#,##0.00'
    s.freeze_panes='A2';w.save(caminho);w.close()


def chave(reg,config):
    v=list(reg['values']);v[1]=''.join(c for c in str(v[1]) if c.isdigit());v[4]=''.join(c for c in str(v[4]) if c.isdigit());v[5]=format(parse_money(v[5]),'.2f');dados=[str(x).strip().upper() for x in v]+[config['vara'],config['natureza']]
    return sha256(json.dumps(dados,ensure_ascii=False).encode()).hexdigest()


class Diario:
    def __init__(self,pasta):
        self.pasta=Path(pasta);self.pasta.mkdir(parents=True,exist_ok=True)
        self.path=self.pasta/'historico_minutar.jsonl';self.atual={}
        if self.path.exists():
            for numero,linha in enumerate(self.path.read_text(encoding='utf-8').splitlines(),1):
                if not linha.strip():continue
                try:r=json.loads(linha)
                except ValueError:raise ValueError('Histórico incompleto na linha '+str(numero)+'. Preserve o arquivo e confira antes de reiniciar.') from None
                self.atual[r['chave']]=r
    def registrar(self,key,estado,**dados):
        r=dict(self.atual.get(key,{}));r.update(dados,chave=key,estado=estado,data=time.strftime('%Y-%m-%d %H:%M:%S'))
        with self.path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        self.atual[key]=r
        return r
