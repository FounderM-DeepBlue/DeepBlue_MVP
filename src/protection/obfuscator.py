"""
Code obfuscation utilities for protecting sensitive algorithms.
"""
import base64
import hashlib
import secrets
import zlib
from typing import Any, Dict, Optional


class CodeObfuscator:
    """Obfuscates sensitive code sections."""

    def __init__(self, key: Optional[str] = None):
        self.key = key or secrets.token_hex(32)

    def obfuscate_string(self, text: str) -> str:
        """Obfuscate a string using base64 and compression."""
        compressed = zlib.compress(text.encode("utf-8"))
        encoded = base64.b64encode(compressed).decode("utf-8")
        return encoded

    def deobfuscate_string(self, obfuscated: str) -> str:
        """Deobfuscate a string."""
        try:
            decoded = base64.b64decode(obfuscated.encode("utf-8"))
            decompressed = zlib.decompress(decoded)
            return decompressed.decode("utf-8")
        except Exception:
            return ""

    def obfuscate_algorithm(self, algorithm_code: str) -> Dict[str, Any]:
        """Obfuscate sensitive algorithms."""
        # Split into chunks
        chunks = [
            algorithm_code[i : i + 100] for i in range(0, len(algorithm_code), 100)
        ]

        # Obfuscate each chunk
        obfuscated_chunks = []
        for i, chunk in enumerate(chunks):
            obfuscated = self.obfuscate_string(chunk)
            obfuscated_chunks.append(
                {
                    "index": i,
                    "data": obfuscated,
                    "hash": hashlib.sha256(chunk.encode()).hexdigest()[:8],
                }
            )

        return {
            "chunks": obfuscated_chunks,
            "total_chunks": len(chunks),
            "key_hash": hashlib.sha256(self.key.encode()).hexdigest()[:16],
        }
