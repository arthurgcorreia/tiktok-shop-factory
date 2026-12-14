"""Camada de transporte para falar com o pod: SSH direto (real), local (testes) e simulado (dry-run).
Interface:  run(cmd, timeout, stdin_bytes) -> (rc, stdout, stderr)   put(local, remote)   pull(remote_dir, rel_names, local_dir)
Sem rsync/sshd locais: usamos so o binario ssh (upload = "cat > arquivo" por stdin; download = "tar sobre ssh"); no pod so precisa de sh, cat e tar."""
import os, shlex, shutil, subprocess, tempfile

SSH_OPTS = ['-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=/dev/null', '-o', 'LogLevel=ERROR', '-o', 'BatchMode=yes',
            '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=4']


class TransportError(Exception):
    pass


class SshTransport:
    def __init__(self, host, port, key_path, user='root'):
        self.host, self.port, self.key, self.user = host, int(port), key_path, user

    def _base(self, tool):
        flag = '-p' if tool == 'ssh' else '-P'
        return [tool] + SSH_OPTS + ['-i', self.key, flag, str(self.port)]

    def ssh_cmd(self, remote_cmd):
        return self._base('ssh') + ['%s@%s' % (self.user, self.host), remote_cmd]

    def run(self, cmd, timeout=60, stdin_bytes=None):
        try:
            r = subprocess.run(self.ssh_cmd(cmd), input=stdin_bytes, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return 255, '', 'timeout'
        return r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')

    def put(self, local, remote, timeout=1800):
        """Envia um arquivo por stdin do ssh (cat > remoto): nao depende de scp/sftp no pod."""
        rdir = os.path.dirname(remote) or '.'
        with open(local, 'rb') as f:
            r = subprocess.run(self.ssh_cmd('mkdir -p %s && cat > %s' % (shlex.quote(rdir), shlex.quote(remote))), stdin=f, capture_output=True, timeout=timeout)
        if r.returncode != 0: raise TransportError('envio falhou: ' + r.stderr.decode('utf-8', 'replace')[-300:])

    def pull(self, remote_dir, rel_names, local_dir, timeout=900):
        """Baixa so os arquivos listados (tar sobre ssh); extrai em local_dir mantendo a estrutura."""
        os.makedirs(local_dir, exist_ok=True)
        remote = 'tar -C %s -cf - -T -' % shlex.quote(remote_dir)
        p1 = subprocess.Popen(self.ssh_cmd(remote), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p2 = subprocess.Popen(['tar', '-C', local_dir, '-xf', '-'], stdin=p1.stdout, stderr=subprocess.PIPE)
        p1.stdout.close()
        try:
            _, e1 = p1.communicate(('\n'.join(rel_names) + '\n').encode(), timeout=timeout)
            e2 = p2.communicate(timeout=60)[1]
        except subprocess.TimeoutExpired:
            p1.kill(); p2.kill(); raise TransportError('timeout baixando frames')
        if p1.returncode != 0 or p2.returncode != 0:
            raise TransportError('download falhou: %s %s' % (e1.decode('utf-8', 'replace')[-200:], e2.decode('utf-8', 'replace')[-200:]))

    def describe(self):
        return 'ssh %s@%s -p %d' % (self.user, self.host, self.port)


class LocalTransport:
    """'Pod' simulado numa pasta local (testes): executa os comandos aqui mesmo."""
    def __init__(self, env=None):
        self.env = dict(os.environ); self.env.update(env or {})

    def run(self, cmd, timeout=60, stdin_bytes=None):
        try:
            r = subprocess.run(['bash', '-c', cmd], input=stdin_bytes, capture_output=True, timeout=timeout, env=self.env)
        except subprocess.TimeoutExpired:
            return 255, '', 'timeout'
        return r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')

    def put(self, local, remote, timeout=600):
        os.makedirs(os.path.dirname(remote), exist_ok=True); shutil.copyfile(local, remote)

    def pull(self, remote_dir, rel_names, local_dir, timeout=600):
        for n in rel_names:
            dst = os.path.join(local_dir, n); os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(remote_dir, n), dst)

    def describe(self):
        return 'local'
