"""Servidor SSH falso (asyncssh) para testar o transporte SSH REAL (binarios ssh/scp locais): exec de comandos via bash, SFTP/SCP no
disco local, aceita qualquer chave publica. Precisa de asyncssh (pip install asyncssh num venv); sem ele os testes de SSH sao pulados."""
import asyncio, subprocess, threading
import asyncssh


class Srv(asyncssh.SSHServer):
    def begin_auth(self, username): return True
    def public_key_auth_supported(self): return True
    def validate_public_key(self, username, key): return True


async def handle(process):
    cmd = process.command or 'true'
    data = await process.stdin.read()
    loop = asyncio.get_running_loop()
    inp = data.encode() if isinstance(data, str) else data
    r = await loop.run_in_executor(None, lambda: subprocess.run(['bash', '-c', cmd], input=inp, capture_output=True))
    process.stdout.write(r.stdout); process.stderr.write(r.stderr)
    process.exit(r.returncode)


def start(host_key_path):
    ready = threading.Event(); box = {}
    def run():
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        async def main():
            key = asyncssh.generate_private_key('ssh-ed25519'); key.write_private_key(host_key_path)
            srv = await asyncssh.create_server(Srv, '127.0.0.1', 0, server_host_keys=[host_key_path], process_factory=handle,
                                               sftp_factory=True, allow_scp=True, encoding=None)
            box['port'] = srv.sockets[0].getsockname()[1]; box['srv'] = srv; box['loop'] = loop
            ready.set(); await srv.wait_closed()
        try: loop.run_until_complete(main())
        except Exception: pass
    t = threading.Thread(target=run, daemon=True); t.start(); ready.wait(10)
    return box


def stop(box):
    box['loop'].call_soon_threadsafe(box['srv'].close)
