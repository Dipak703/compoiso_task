import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")
ALLOWED_PORTS = {80, 443}

# Ranges Python reports as global that can still reach private IPv4 space
BLOCKED_NETWORKS = [
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
    ipaddress.ip_network("::/96"),
    ipaddress.ip_network("::ffff:0:0/96"),
    ipaddress.ip_network("::ffff:0:0:0/96"),
    ipaddress.ip_network("fec0::/10"),
    ipaddress.ip_network("2002::/16"),
]


class UnsafeUrlError(ValueError):
    pass


def is_public_address(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if not ip.is_global:
        return False

    return not any(ip in network for network in BLOCKED_NETWORKS if network.version == ip.version)


def _resolve_all(host: str, port: int) -> list[str]:
    infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)

    return [info[4][0] for info in infos]


async def resolve_public_url(url: str) -> str:
    """Validate a URL and return the one public IP address the caller must connect to.

    The agent chooses which URLs to fetch, steered by user input and page content, so every
    request must pass this check (SSRF guard). Callers connect to the returned IP instead of
    resolving the name again, which closes the DNS-rebinding gap between check and connect.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeUrlError("Only http and https URLs are allowed")

    host = (parsed.hostname or "").lower()
    if not host:
        raise UnsafeUrlError("URL has no host")

    if host == "localhost" or host.endswith(BLOCKED_HOST_SUFFIXES):
        raise UnsafeUrlError("Local hosts are not allowed")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeUrlError("Invalid port") from exc

    if port not in ALLOWED_PORTS:
        raise UnsafeUrlError("Only ports 80 and 443 are allowed")

    try:
        addresses = await asyncio.to_thread(_resolve_all, host, port)
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"Could not resolve {host}") from exc

    if not addresses:
        raise UnsafeUrlError(f"Could not resolve {host}")

    for address in addresses:
        if not is_public_address(address):
            raise UnsafeUrlError("URL resolves to a private or reserved address")

    return addresses[0].split("%")[0]


async def ensure_public_url(url: str) -> str:
    await resolve_public_url(url)

    return url
