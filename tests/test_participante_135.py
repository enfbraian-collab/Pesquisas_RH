import secrets
from app.services.participante_service import digest

def test_formato_credenciais():
    assert len(secrets.token_urlsafe(32)) == 43
    assert len(secrets.token_urlsafe(24)) == 32
    assert digest('abc') == 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
