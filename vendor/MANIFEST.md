# Vendors (baixados por script, fora do git)

| Nome | Origem | Commit fixado | Licença | Uso |
|---|---|---|---|---|
| earshot | https://github.com/Leonxlnx/earshot | `7a7f7c5` (release 1.0.0) | MIT | crítica de áudio opcional (`qa-tests/papa-bolinhas-v1/earshot`); `earshot forge` como último recurso de SFX |
| clipwing real-sfx | https://github.com/Clipwing/skills | `edbefcb` | ver LICENSE do repositório | skill de busca de SFX reais (referência) |

Baixar: `python scripts/fetch_vendor.py` (clona nas versões fixadas em `vendor/earshot` e `vendor/clipwing-skills`; `--install` instala o earshot no `.venv`).
Nenhum dos dois é necessário para o fluxo principal (`factory run`).
