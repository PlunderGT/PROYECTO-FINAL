"""
Cifrado de contraseñas de conexiones BD
Usa Fernet (AES-128) — nunca texto plano
"""
from cryptography.fernet import Fernet
from app.core.config import settings
import base64
import hashlib

def get_fernet() -> Fernet:
    # Deriva una clave de 32 bytes desde ENCRYPTION_KEY
    key = hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))

def encrypt_password(plain_password: str) -> str:
    """Cifra una contraseña — retorna string cifrado"""
    f = get_fernet()
    return f.encrypt(plain_password.encode()).decode()

def decrypt_password(encrypted_password: str) -> str:
    """Descifra una contraseña para usarla en conexiones"""
    f = get_fernet()
    return f.decrypt(encrypted_password.encode()).decode()