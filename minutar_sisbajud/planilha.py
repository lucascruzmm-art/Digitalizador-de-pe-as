from decimal import Decimal, InvalidOperation
import re
import unicodedata
from openpyxl import load_workbook

HEADERS = ("Magistrado", "Número do processo", "Nome do exequente",
           "Nome do executado", "Documento do executado", "Valor da CDA")

def normalize(value):
    return "".join(c for c in unicodedata.normalize("NFKD", str(value or "").strip().lower())
                   if not unicodedata.combining(c))

def digits(value):
    return re.sub(r"\D", "", str(value))

def valid_document(s):
    if len(s) not in (11, 14) or len(set(s)) == 1:
        return False
    nums = list(map(int, s))
    if len(s) == 11:
        for n in (9, 10):
            d = (sum(nums[i] * (n + 1 - i) for i in range(n)) * 10) % 11
            if nums[n] != (0 if d == 10 else d):
                return False
    else:
        for n, weights in ((12, [5,4,3,2,9,8,7,6,5,4,3,2]),
                           (13, [6,5,4,3,2,9,8,7,6,5,4,3,2])):
            r = sum(a*b for a,b in zip(nums, weights)) % 11
            if nums[n] != (0 if r < 2 else 11-r):
                return False
    return True

def normalize_document(value, number_format=""):
    """Restaura até dois zeros iniciais, aceitando somente CPF/CNPJ com DV válido."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError("Documento não informado")
    if isinstance(value, bool):
        raise ValueError("Documento com formato inválido")
    if isinstance(value, (int, float, Decimal)):
        d = Decimal(str(value))
        if not d.is_finite() or d < 0 or d != d.to_integral_value() or d >= 10**14:
            raise ValueError("Documento numérico inválido: informe um inteiro de até 14 dígitos")
        s = str(int(d))
        # A máscara explícita continua prevalecendo quando disponível.
        mask = str(number_format).strip()
        if mask in ("00000000000", r"000\.000\.000\-00", "000.000.000-00", '000"."000"."000"-"00'):
            width = 11
        elif mask in ("00000000000000", r"00\.000\.000\/0000\-00", "00.000.000/0000-00", '00"."000"."000"/"0000"-"00'):
            width = 14
        else:
            width = None
        if width:
            if len(s) > width:
                raise ValueError("Documento incompatível com a máscara do Excel")
            s = s.zfill(width)
    elif isinstance(value, str):
        if value.strip().startswith(("-","+")):raise ValueError("Documento com sinal inválido")
        s = re.sub(r"\s+", "", value)
        if not re.fullmatch(r"[0-9./-]+", s):
            raise ValueError("Documento com caracteres inválidos ou formato não suportado")
        s = re.sub(r"[./-]", "", s)
    else:
        raise ValueError("Documento com formato inválido")
    if len(s) in (9,10,12,13):
        candidato=s.zfill(11 if len(s)<11 else 14)
        if valid_document(candidato):s=candidato
    if len(s) not in (11, 14):
        raise ValueError(f"Documento com {len(s)} dígitos; confira possíveis zeros à esquerda")
    if not valid_document(s):
        raise ValueError(("CPF" if len(s) == 11 else "CNPJ") + " inválido: dígitos verificadores")
    return s

def parse_money(value):
    if isinstance(value, bool) or value is None:
        raise ValueError()
    if isinstance(value, str):
        s = value.replace("R$", "").replace(" ", "").strip()
        if "," in s:
            if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+),\d{1,2}", s):
                raise ValueError()
            s = s.replace(".", "").replace(",", ".")
        elif not re.fullmatch(r"\d+(?:\.\d{1,2})?", s):
            raise ValueError()
    else:
        s = str(value)
    d = Decimal(s)
    if not d.is_finite() or d <= 0 or d != d.quantize(Decimal("0.01")):
        raise ValueError()
    return d

def validate(values):
    errors = []
    for i in (0, 2, 3):
        if not isinstance(values[i], str) or not values[i].strip():
            errors.append(HEADERS[i] + " ausente ou inválido")
    p = values[1]
    if not isinstance(p, str) or not re.fullmatch(r"(?:\d{20}|\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4})", p.strip()):
        errors.append("Processo: informe 20 dígitos como texto")
    try:
        normalize_document(values[4])
    except ValueError as exc:
        errors.append(str(exc))
    try:
        parse_money(values[5])
    except (ValueError, InvalidOperation):
        errors.append("Valor da CDA inválido")
    return errors

def read_sheet(path):
    wb = load_workbook(path, read_only=True, data_only=False)
    try:
        ws = wb.worksheets[0]
        rows = ws.iter_rows(values_only=False)
        first = next(rows, ())
        headers = [normalize(c.value) for c in first]
        aliases=(('magistrado','juiz'),('numero do processo','processo','nº do processo','numero processo','num_proc'),('nome do exequente','exequente'),('nome do executado','executado','nome'),('documento do executado','documento','cpf/cnpj','cpf','cnpj','doc_exec'),('valor da cda','valor','valor do bloqueio'))
        indices=[]
        for titulo,opcoes in zip(HEADERS,aliases):
            candidatos=[i for i,h in enumerate(headers) if h in {normalize(x) for x in opcoes}]
            if len(candidatos)!=1:raise ValueError('Informe uma única coluna '+titulo+'. A ordem das colunas é livre.')
            indices.append(candidatos[0])
        result = []
        for n, row in enumerate(rows, 2):
            if all(c.value is None for c in row):
                continue
            cells = [row[i] if i<len(row) else None for i in indices]
            values = tuple(c.value if c is not None else None for c in cells)
            values += (None,) * (6-len(values))
            try:
                doc = normalize_document(values[4], getattr(cells[4], 'number_format', '') if len(cells)>4 else '')
                values = values[:4] + (doc,) + values[5:]
                document_error = None
            except ValueError as exc:
                document_error = str(exc)
            errors = validate(values)
            if document_error:
                try:
                    normalize_document(values[4])
                except ValueError as exc:
                    errors.remove(str(exc))
                errors.append(document_error)
            if any(c is not None and c.data_type in ("f", "e") for c in cells):
                errors.append("Fórmula ou erro Excel: use valores fixos")
            result.append((n, values, errors))
        return result
    finally:
        wb.close()



def documento_minutar(value):
    d=digits(value)
    return d[:8] if len(d)==14 else d
