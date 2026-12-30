"""Senhas e códigos de acesso, só com a biblioteca padrão do Python."""

import hashlib
import hmac
import secrets

# Parâmetros sugeridos pela OWASP para scrypt.
CUSTO = {"n": 2**15, "r": 8, "p": 3, "maxmem": 64 * 1024 * 1024}


def proteger_senha(senha: str) -> str:
    sal = secrets.token_bytes(16)
    return f"{sal.hex()}${hashlib.scrypt(senha.encode(), salt=sal, **CUSTO).hex()}"


def conferir_senha(senha: str, protegida: str) -> bool:
    sal, resumo = protegida.split("$")
    calculado = hashlib.scrypt(senha.encode(), salt=bytes.fromhex(sal), **CUSTO)
    return hmac.compare_digest(calculado, bytes.fromhex(resumo))


# Conferida quando o e-mail não existe, para a resposta levar o mesmo tempo nos dois casos.
SENHA_FALSA = proteger_senha(secrets.token_urlsafe())


def criar_codigo() -> str:
    return secrets.token_urlsafe(32)


def resumir(codigo: str) -> str:
    return hashlib.sha256(codigo.encode()).hexdigest()
