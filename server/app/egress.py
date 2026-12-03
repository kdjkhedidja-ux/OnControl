"""Egress filter for the browser worker: every connection Chromium makes goes through this local proxy.

Chromium is launched with this proxy, so page loads, sub-resources, redirects, fetch/XHR and WebSockets all
pass here. For each connection the proxy resolves the host itself, refuses it if ANY address is not public
(private, loopback, link-local such as cloud metadata 169.254.169.254, CGNAT, Railway's private network,
IPv4-mapped IPv6...), then connects to the exact address it checked. Connecting to the checked address is
what defeats DNS rebinding: the name cannot resolve to something else between the check and the connect.
"""
import asyncio
import ipaddress
import logging
import socket

log = logging.getLogger("oncontrol.egress")
BLOCKED_SUFFIXES = (".internal", ".local", ".localhost", ".lan", ".home.arpa")
MAX_HEAD = 64 * 1024


def ip_blocked(ip: str) -> bool:
    a = ipaddress.ip_address(ip.split("%")[0])
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return not a.is_global or a.is_multicast


def name_blocked(host: str) -> bool:
    h = host.lower().rstrip(".")
    return not h or h == "localhost" or h.endswith(BLOCKED_SUFFIXES)


async def resolve_public(host: str, port: int) -> tuple[str | None, str]:
    """(address to connect to, reason). Address is None when the destination must be refused."""
    host = host.strip("[]")
    if name_blocked(host):
        return None, "internal host name"
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return None, "DNS lookup failed"
    ips = [i[4][0] for i in infos]
    if not ips:
        return None, "no address"
    if any(ip_blocked(ip) for ip in ips):
        return None, "private address"
    return ips[0], ""


async def _pipe(r: asyncio.StreamReader, w: asyncio.StreamWriter):
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


def _split_hostport(s: str, default: int) -> tuple[str, int]:
    if s.startswith("["):
        host, _, rest = s[1:].partition("]")
        return host, int(rest[1:]) if rest.startswith(":") else default
    host, sep, port = s.rpartition(":")
    return (host, int(port)) if sep and port.isdigit() else (s, default)


class EgressProxy:
    def __init__(self, resolver=resolve_public):
        self.resolver = resolver
        self.server = None
        self.port = 0
        self.blocked = 0

    async def start(self) -> int:
        self.server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]
        return self.port

    async def _refuse(self, w, why: str, target: str):
        self.blocked += 1
        log.warning("egress blocked %s (%s)", target[:120], why)
        w.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
        try:
            await w.drain()
        finally:
            w.close()

    async def _handle(self, r: asyncio.StreamReader, w: asyncio.StreamWriter):
        try:
            head = await r.readuntil(b"\r\n\r\n")
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
            w.close(); return
        if len(head) > MAX_HEAD:
            w.close(); return
        lines = head.decode("latin-1").split("\r\n")
        try:
            method, target, version = lines[0].split(" ", 2)
        except ValueError:
            w.close(); return
        if method.upper() == "CONNECT":
            host, port = _split_hostport(target, 443)
            ip, why = await self.resolver(host, port)
            if not ip:
                return await self._refuse(w, why, target)
            try:
                ur, uw = await asyncio.wait_for(asyncio.open_connection(ip, port), 15)
            except (OSError, asyncio.TimeoutError):
                w.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"); w.close(); return
            w.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await w.drain()
        else:
            if not target.lower().startswith("http://"):
                return await self._refuse(w, "unsupported request", target)
            rest = target[7:]
            hostport, slash, path = rest.partition("/")
            host, port = _split_hostport(hostport, 80)
            ip, why = await self.resolver(host, port)
            if not ip:
                return await self._refuse(w, why, target)
            try:
                ur, uw = await asyncio.wait_for(asyncio.open_connection(ip, port), 15)
            except (OSError, asyncio.TimeoutError):
                w.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"); w.close(); return
            # one request per connection, so a keep-alive can never be reused for another (unchecked) host
            hdrs = [h for h in lines[1:] if h and not h.lower().startswith(("proxy-", "connection:", "keep-alive:"))]
            out = f"{method} /{path if slash else ''} {version}\r\n" + "\r\n".join(hdrs + ["Connection: close"]) + "\r\n\r\n"
            uw.write(out.encode("latin-1"))
            await uw.drain()
        await asyncio.gather(_pipe(r, uw), _pipe(ur, w))


CHROMIUM_ARGS = [
    "--proxy-bypass-list=<-loopback>",          # even localhost must go through the filter
    "--disable-quic",                           # QUIC (UDP) would not go through an HTTP proxy
    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
]


async def launch_filtered(pw, **kw):
    """Start the egress proxy and a Chromium that can only reach the internet through it."""
    proxy = EgressProxy()
    port = await proxy.start()
    args = list(kw.pop("args", [])) + CHROMIUM_ARGS
    browser = await pw.chromium.launch(proxy={"server": f"http://127.0.0.1:{port}"}, args=args, **kw)
    log.info("browser egress filter on 127.0.0.1:%d", port)
    return browser, proxy


# ---------- Server-side HTTP (API/page checks, journey outline, webhooks) ----------
import httpx  # noqa: E402


class PublicOnlyTransport(httpx.AsyncHTTPTransport):
    """httpx transport that only reaches public addresses.

    Every request — including each hop of a redirect, since httpx sends each hop through the transport —
    is resolved here, refused if any address is not public, then sent to the exact address that was checked
    (the Host header and TLS name stay the original host, so certificates are still verified for it).
    """

    def __init__(self, *a, resolver=None, **kw):
        super().__init__(*a, **kw)
        self.resolver = resolver or resolve_public

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.scheme not in ("http", "https"):
            raise httpx.UnsupportedProtocol(f"blocked: scheme {request.url.scheme}", request=request)
        host = request.url.host
        port = request.url.port or (443 if request.url.scheme == "https" else 80)
        ip, why = await self.resolver(host, port)
        if not ip:
            raise httpx.ConnectError(f"Blocked: {why} ({host})", request=request)
        if ip != host:
            request.url = request.url.copy_with(host=ip)
            if request.url.scheme == "https":
                request.extensions = {**request.extensions, "sni_hostname": host}
        return await super().handle_async_request(request)


def public_client(**kw) -> httpx.AsyncClient:
    """An httpx client that can only talk to the public internet."""
    resolver = kw.pop("resolver", None)
    verify = kw.pop("verify", True)
    return httpx.AsyncClient(transport=PublicOnlyTransport(resolver=resolver, verify=verify), **kw)
