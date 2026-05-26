import re


def validar_cpf(cpf: str) -> bool:
    cpf = re.sub(r'[^0-9]', '', cpf)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    d1 = 0 if resto in (10, 11) else resto
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    d2 = 0 if resto in (10, 11) else resto
    return int(cpf[9]) == d1 and int(cpf[10]) == d2


def validar_telefone(telefone: str) -> bool:
    t = re.sub(r'[^0-9]', '', telefone)
    return len(t) in (10, 11)


def validar_cep(cep: str) -> bool:
    return bool(re.match(r'^\d{5}-?\d{3}$', cep.strip()))


def sanitizar_string(texto: str, max_len: int = 300) -> str:
    import html
    return html.escape(texto.strip())[:max_len]
