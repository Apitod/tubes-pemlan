"""Custom domain exceptions — Materi 5."""
class DomainError(Exception):
    pass

class ValidationError(DomainError):
    pass

class NotFoundError(DomainError):
    pass

class OverCapacityError(DomainError):
    """Analog InvalidStockError: peserta melebihi kapasitas paket."""
    pass

class ExternalAIError(Exception):
    """Kegagalan layanan AI eksternal untuk skenario retry/fallback."""
    pass
