"""
Encryption utilities for secure storage of supermarket credentials
"""
from cryptography.fernet import Fernet


class CredentialEncryption:
    """Handle encryption and decryption of supermarket credentials"""

    def __init__(self, encryption_key):
        """
        Initialize encryption handler

        Args:
            encryption_key: Base64-encoded Fernet key
        """
        if isinstance(encryption_key, str):
            encryption_key = encryption_key.encode()
        self.cipher = Fernet(encryption_key)

    def encrypt(self, plaintext):
        """
        Encrypt plaintext string

        Args:
            plaintext: String to encrypt

        Returns:
            Encrypted string (base64-encoded)
        """
        if isinstance(plaintext, str):
            plaintext = plaintext.encode()
        encrypted = self.cipher.encrypt(plaintext)
        return encrypted.decode()

    def decrypt(self, encrypted_text):
        """
        Decrypt encrypted string

        Args:
            encrypted_text: Base64-encoded encrypted string

        Returns:
            Decrypted plaintext string
        """
        if isinstance(encrypted_text, str):
            encrypted_text = encrypted_text.encode()
        decrypted = self.cipher.decrypt(encrypted_text)
        return decrypted.decode()

    def encrypt_credentials(self, username, password):
        """
        Encrypt username and password

        Args:
            username: Plaintext username
            password: Plaintext password

        Returns:
            Tuple of (encrypted_username, encrypted_password)
        """
        return self.encrypt(username), self.encrypt(password)

    def decrypt_credentials(self, encrypted_username, encrypted_password):
        """
        Decrypt username and password

        Args:
            encrypted_username: Encrypted username
            encrypted_password: Encrypted password

        Returns:
            Tuple of (username, password)
        """
        return self.decrypt(encrypted_username), self.decrypt(encrypted_password)
