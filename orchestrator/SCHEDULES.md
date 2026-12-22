# Agenda

A lista que a máquina confere é [schedules.json](schedules.json). O script `python tools/check-orchestrator.py` exige que cada `cron` desse arquivo exista no workflow citado, e que todo `cron` em `.github/workflows/` esteja nesse JSON.

## insights-daily

| | |
|---|---|
| Dono | GitHub Actions (workflow `.github/workflows/insights-daily.yml`) |
| Gatilho | cron `0 12 * * *` = 09:00 America/Sao_Paulo (12:00 UTC) e `workflow_dispatch` |
| O que faz | `python factory.py insights daily` |
| Onde grava | `analytics/` (`STATUS.md`, `LEARNINGS.md`, `BASELINE.md`, `analytics/<slug>/`) |
| Secrets | `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`, `TIKTOK_BUSINESS_ID` |

Sem esses secrets o job não falha: escreve que está aguardando credenciais/aprovação da API.

### Rodar na mão (Windows)

Não cole o segredo no comando. Não use `echo` nem histórico em texto puro.

```powershell
function Set-TsfSecret([string]$Name) {
  $sec = Read-Host $Name -AsSecureString
  $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { Set-Item -Path "Env:$Name" -Value ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
Set-TsfSecret TIKTOK_CLIENT_KEY
Set-TsfSecret TIKTOK_CLIENT_SECRET
Set-TsfSecret TIKTOK_REFRESH_TOKEN
Set-TsfSecret TIKTOK_BUSINESS_ID
python factory.py insights daily
```

Bash, se o agendador não estiver disponível:

```bash
read -rs TIKTOK_CLIENT_KEY; export TIKTOK_CLIENT_KEY; echo
read -rs TIKTOK_CLIENT_SECRET; export TIKTOK_CLIENT_SECRET; echo
read -rs TIKTOK_REFRESH_TOKEN; export TIKTOK_REFRESH_TOKEN; echo
read -rs TIKTOK_BUSINESS_ID; export TIKTOK_BUSINESS_ID; echo
python factory.py insights daily
```

Disparo manual no GitHub: Actions → "Insights de retenção" → Run workflow. Isso usa os secrets do repositório, não o terminal.

## O que não é job daqui

Não existe radar da fila a cada 15 minutos neste repo. Não documente nem crie esse cron aqui.

- A publicação no app deixou de depender do vigia externo do Grok Bot: agora é orientada a evento via `.github/workflows/publish-app.yml` (push em `deliveries/**` na `main`), que atualiza `deliveries/index.json` e chama `POST https://tiktok-shop-app-eta.vercel.app/api/deliverables/sync` (não é cron de 15 minutos).
- Durante um item, a batida é `python factory.py queue heartbeat <id>`, a cada poucos segundos, até ~30 s. Isso não é agenda.
