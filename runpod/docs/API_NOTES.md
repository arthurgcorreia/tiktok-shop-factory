# Notas da API do Runpod (lidas da documentação oficial em 14/12/2026)

Fonte do contrato: `https://api.runpod.io/v2/openapi.json` (copiado em `openapi-v2.json`). A REST **v1 foi descontinuada**; a atual é a **v2**, base `https://api.runpod.io/v2`, `Authorization: Bearer $RUNPOD_API_KEY`. MCP oficial: `https://mcp.runpod.io/` (não usado aqui).

| Uso | Chamada |
| - | - |
| saldo | `GET /v2/billing/balance` → `balanceAmount`, `billingMode` |
| preços/estoque | `GET /v2/catalog/gpus?include=AVAILABILITY&product=POD&cloud=COMMUNITY` → `price.community`, `availability` |
| criar | `POST /v2/pods` (+ `Idempotency-Key`) → 201 pod; 202 só se o corpo trouxer `queue` (não usamos); 400/403/409 (conflito com o estado da conta: saldo, limites)/422 (corpo inválido)/429 (limite de taxa) tratados em `runpod_api.py` |
| status | `GET /v2/pods/{id}` → `status` PROVISIONING→STARTING→RUNNING (…EXITED/ERROR/TERMINATED), `cost` (US$/h), `ssh.direct{host,port,username}` |
| terminar | `DELETE /v2/pods/{id}` (204; apaga tudo) |
| achar órfãos | `GET /v2/pods` (por `name`) |

Campos do corpo usados: `name, cloud=COMMUNITY, gpu{id,count,minVcpuCountPerGpu,minRamPerGpu}, image, disk, ports=["22/tcp"], startSsh, env{PUBLIC_KEY,SSH_PUBLIC_KEY,...}, entrypoint, cmd, stopAt (RFC3339 com fuso), restarts{policy:NEVER,terminateOnExit:true}`. `max` não é permitido com `NEVER`. O endpoint **não faz fallback de GPU** (uma GPU por chamada) — o fallback é feito pelo orquestrador, na ordem da lista.
Ciclo de vida (doc "Control the Pod lifecycle"): `stopAt` para o pod no horário (limpa o disco do container); `terminateOnExit` apaga o pod quando o container sai. Criar exige saldo para ≥ 1 h; saldo 0 para/apaga os pods sem network volume.
GPU id da 4090: `NVIDIA GeForce RTX 4090` (lista em docs.runpod.io/references/gpu-types). Há também `POST /v2/pods/{id}/exec` (comando com timeout ≤ 25 s, sem SSH) — não usado.
SSH: com `PUBLIC_KEY` no env as imagens oficiais iniciam o sshd; `ssh.direct` precisa de `22/tcp` em `ports` e de IP público no host. Transferência: só `ssh` (upload `cat >`, download `tar` sobre ssh); `rsync`/`scp` não são necessários.
