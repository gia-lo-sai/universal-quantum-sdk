from quantum_sdk.backends.base import Backend


class BackendManager:
    def __init__(self) -> None:
        self._backends: dict[str, Backend] = {}

    def register(self, backend: Backend) -> None:
        if not isinstance(backend, Backend):
            raise TypeError("backend must implement Backend")

        name = backend.name
        if not isinstance(name, str) or not name.strip():
            raise ValueError("backend name must be a non-empty string")

        if name in self._backends:
            raise ValueError(f"backend already registered: {name}")

        self._backends[name] = backend

    def get(self, name: str) -> Backend:
        try:
            return self._backends[name]
        except KeyError:
            raise KeyError(f"backend not found: {name}") from None

    def unregister(self, name: str) -> Backend:
        try:
            return self._backends.pop(name)
        except KeyError:
            raise KeyError(f"backend not found: {name}") from None

    def list_backends(self) -> tuple[str, ...]:
        return tuple(sorted(self._backends))

    def __len__(self) -> int:
        return len(self._backends)
