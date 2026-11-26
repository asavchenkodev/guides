#!/usr/bin/env python3
"""Small servers and clients used by wire.sh (Sections 2, 4, 6, 9).
  wire_helpers.py grpc-server | grpc-client     unary gRPC call with raw-bytes payloads (no .proto needed)
  wire_helpers.py quic-server | quic-client     QUIC (aioquic) echo on one stream; client prints handshake time
  wire_helpers.py dns-server                    tiny authoritative DNS for example.com (dnslib)
"""
import asyncio, sys, time
PKI = '/tmp/pki'

def grpc_server():
    import grpc
    from concurrent import futures
    def get_photo(req, ctx): return b'\x08\x2a\x12\x0bsunset.jpeg'          # protobuf: id=42, name="sunset.jpeg"
    h = grpc.method_handlers_generic_handler('photos.v1.Photos',
        {'GetPhoto': grpc.unary_unary_rpc_method_handler(get_photo, request_deserializer=None, response_serializer=None)})
    s = grpc.server(futures.ThreadPoolExecutor(2)); s.add_generic_rpc_handlers((h,))
    s.add_insecure_port('0.0.0.0:50051'); s.start(); s.wait_for_termination()

def grpc_client():
    import grpc
    ch = grpc.insecure_channel('192.0.2.2:50051')
    call = ch.unary_unary('/photos.v1.Photos/GetPhoto')
    t = time.perf_counter(); r = call(b'\x08\x2a', timeout=2.0)              # protobuf: id=42; deadline 2 s
    print(f'gRPC reply {r!r} in {(time.perf_counter()-t)*1000:.0f} ms (includes TCP + HTTP/2 setup)')

def quic_server():
    from aioquic.asyncio import serve
    from aioquic.quic.configuration import QuicConfiguration
    from aioquic.quic.events import StreamDataReceived
    from aioquic.asyncio.protocol import QuicConnectionProtocol
    class Echo(QuicConnectionProtocol):
        def quic_event_received(self, ev):
            if isinstance(ev, StreamDataReceived):
                self._quic.send_stream_data(ev.stream_id, ev.data.upper(), end_stream=ev.end_stream); self.transmit()
    cfg = QuicConfiguration(is_client=False, alpn_protocols=['echo'])
    cfg.load_cert_chain(f'{PKI}/srv-chain.crt', f'{PKI}/srv.key')
    async def main():
        await serve('0.0.0.0', 4433, configuration=cfg, create_protocol=Echo); await asyncio.Future()
    asyncio.run(main())

def quic_client():
    import os
    from aioquic.asyncio import connect
    from aioquic.quic.configuration import QuicConfiguration
    cfg = QuicConfiguration(is_client=True, alpn_protocols=['echo'], server_name='api.example.com')
    cfg.load_verify_locations(f'{PKI}/root.crt')
    if os.environ.get('SSLKEYLOGFILE'): cfg.secrets_log_file = open(os.environ['SSLKEYLOGFILE'], 'a')
    async def main():                     # like aioquic.asyncio.connect, but IPv4 only (no IPv6 in this kernel)
        import socket
        from aioquic.asyncio.protocol import QuicConnectionProtocol
        from aioquic.quic.connection import QuicConnection
        loop = asyncio.get_running_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('0.0.0.0', 0))
        conn = QuicConnection(configuration=cfg)
        tr, c = await loop.create_datagram_endpoint(lambda: QuicConnectionProtocol(conn), sock=sock)
        t0 = time.perf_counter()
        c.connect(('192.0.2.2', 4433)); await c.wait_connected()
        t1 = time.perf_counter()
        r, w = await c.create_stream(); w.write(b'hello over quic'); w.write_eof()
        data = await r.read(); t2 = time.perf_counter()
        print(f'QUIC handshake {(t1-t0)*1000:.0f} ms, first reply after {(t2-t0)*1000:.0f} ms: {data!r}')
        c.close(); await c.wait_closed(); tr.close()
    asyncio.run(main())

def dns_server():
    from dnslib.server import DNSServer, BaseResolver
    from dnslib import RR, QTYPE, A
    class R(BaseResolver):
        def resolve(self, req, handler):
            rep = req.reply(); q = str(req.q.qname)
            if q == 'api.example.com.' and req.q.qtype in (QTYPE.A, QTYPE.ANY):
                rep.add_answer(RR('api.example.com.', QTYPE.A, rdata=A('192.0.2.2'), ttl=300))
            return rep
    DNSServer(R(), port=53, address='0.0.0.0').start()

{'grpc-server': grpc_server, 'grpc-client': grpc_client, 'quic-server': quic_server,
 'quic-client': quic_client, 'dns-server': dns_server}[sys.argv[1]]()
