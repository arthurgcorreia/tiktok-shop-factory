"""Comandos `factory insights`: auth, import, backfill e o job diário."""
import json
import os
import sys
from datetime import datetime, timezone

from tools.tiktok_insights.client import (
    Client,
    TikTokAuthError,
    TikTokError,
    authorization_url,
    missing_credentials,
)
from tools.tiktok_insights.curve import normalize_points
from tools.tiktok_insights.importer import (
    choose_slot,
    import_path,
    load_saved_views,
    pending_rows,
    write_aggregates,
    write_video,
    _snapshot,
)
from tools.tiktok_insights.match import assign_posts, load_override
from tools.tiktok_insights.paths import analytics_dir, inside_repo, repo_root
from tools.tiktok_insights.reports import parse_dt, write_status
from tools.tiktok_insights.catalog import load_app_rows, local_projects, merge_projects


def _env(name):
    return (os.environ.get(name) or "").strip()


def print_auth_help():
    key = _env("TIKTOK_CLIENT_KEY")
    redirect = _env("TIKTOK_REDIRECT_URI")
    print("Autorização única da conta @farodeprodutos (Accounts API, escopos video.list e video.insights).")
    print("1. Crie o app em https://business-api.tiktok.com/ e preencha o Accounts API Access Application Form (obrigatório desde 20/03/2026).")
    print("2. No app: redirect URL absoluta, https, terminando em /. Ative video.list, video.insights e user.info.basic.")
    print("3. Se o portal mostrar um 'TikTok account holder authorization URL', pode usar esse. Senão, use a URL abaixo.")
    if not key or not redirect:
        missing = [name for name, value in (("TIKTOK_CLIENT_KEY", key), ("TIKTOK_REDIRECT_URI", redirect)) if not value]
        print("Faltam variáveis para montar a URL: " + ", ".join(missing))
        print("Defina no ambiente (não no git) e rode de novo. Nada foi gravado.")
        return 1
    print(authorization_url(key, redirect))
    print("Abra a URL logado na conta que posta os vídeos, autorize, e copie o parâmetro code= da URL de volta.")
    print("Troque o código (vale 10 minutos, uma vez): factory insights auth --code CODIGO")
    print("O comando imprime o refresh token e o open_id. Coloque nos secrets do GitHub. Não commite.")
    return 0


def exchange_auth_code(code, redirect_uri=None, out_path=None):
    redirect_uri = redirect_uri or _env("TIKTOK_REDIRECT_URI")
    missing = [name for name in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET") if not _env(name)]
    if not redirect_uri:
        missing.append("TIKTOK_REDIRECT_URI")
    if missing:
        print("Faltam variáveis: " + ", ".join(missing))
        return 1
    if out_path and inside_repo(out_path):
        print("Recusei --out dentro do repositório. Passe um caminho fora do git.")
        return 1
    client = Client(_env("TIKTOK_CLIENT_KEY"), _env("TIKTOK_CLIENT_SECRET"), "", _env("TIKTOK_BUSINESS_ID"))
    try:
        payload = client.exchange_code(code.strip(), redirect_uri)
    except TikTokError as exc:
        print("A troca do código falhou: %s" % exc)
        return 1
    print("Troca feita. Copie para o ambiente e para os secrets do GitHub. Não cole no git.")
    print("TIKTOK_REFRESH_TOKEN=%s" % payload.get("refresh_token"))
    print("TIKTOK_BUSINESS_ID=%s" % payload.get("open_id"))
    print("escopos: %s" % (payload.get("scope") or ""))
    if out_path:
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump({
                "refresh_token": payload.get("refresh_token"),
                "open_id": payload.get("open_id"),
                "scope": payload.get("scope"),
            }, handle, indent=2)
            handle.write("\n")
        print("Também gravado fora do repo em " + out_path)
    return 0


def _api_post(video):
    create = video.get("create_time")
    published = None
    if create is not None and str(create).isdigit():
        published = datetime.fromtimestamp(int(create), timezone.utc).isoformat()
    return {
        "tiktokPostId": str(video.get("item_id") or ""),
        "shareUrl": video.get("share_url") or "",
        "publishedAt": published,
        "caption": video.get("caption") or "",
        "durationS": video.get("video_duration"),
        "views": video.get("video_views"),
        "avgWatch": video.get("average_time_watched"),
        "fullWatch": video.get("full_video_watched_rate"),
        "retention": normalize_points(video.get("video_view_retention")),
        "slugGuess": "",
        "impressionSources": video.get("impression_sources") or [],
        "engagementLikes": video.get("engagement_likes") or [],
    }


def _existing_snapshot(folder, slot):
    path = os.path.join(folder, "snapshot-%s.json" % slot)
    if not os.path.isfile(path):
        return None
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("available") and data.get("retention"):
        return data
    return None


def run_backfill(client=None, as_of=None, app_json=None, no_app=False, refresh=False, repo=None, analytics=None):
    """Casa todo delivery e, com client, grava o snapshot que a idade permite. Sem client, só relê o que já está em analytics/."""
    repo = repo or repo_root()
    analytics = analytics or analytics_dir()
    as_of = as_of or datetime.now(timezone.utc)
    app_rows, app_error = load_app_rows(app_json=app_json, no_app=no_app)
    projects = merge_projects(local_projects(repo), app_rows)
    for project in projects:
        override = load_override(analytics, repo, project["slug"])
        if override:
            project["_override"] = override
    linked = []
    if client:
        videos = client.list_videos()
        posts = [_api_post(video) for video in videos if str(video.get("media_type") or "VIDEO").upper() != "PHOTO"]
        for post in posts:
            post["_override"] = None
        for project in projects:
            override = project.get("_override")
            if not override:
                continue
            for post in posts:
                if override.get("tiktokPostId") and str(override["tiktokPostId"]) == post["tiktokPostId"]:
                    post["slugGuess"] = project["slug"]
                    post["_override"] = override
                elif override.get("shareUrl") and override["shareUrl"] == post.get("shareUrl"):
                    post["slugGuess"] = project["slug"]
                    post["_override"] = override
        links = assign_posts(projects, posts, blocked_slugs=[])
        for post, link in zip(posts, links):
            if link["status"] != "linked":
                continue
            slug = link["project"]["slug"]
            folder = os.path.join(analytics, slug)
            published = parse_dt(post.get("publishedAt"))
            slot, early = choose_slot(published, as_of, None)
            if not refresh and _existing_snapshot(folder, slot):
                continue
            if not post.get("retention"):
                continue
            snapshot = _snapshot(post, slot, early, as_of, "api")
            write_video(analytics, repo, slug, post, link, snapshot)
            linked.append(slug)
    summaries = load_saved_views(analytics, repo)
    linked_slugs = {s["slug"] for s in summaries}
    pending = pending_rows(projects, linked_slugs, [])
    # Entregas marcadas à mão como não postadas continuam pendentes mesmo que um casamento fraco exista.
    write_aggregates(analytics, repo, summaries, pending, "api" if client else "snapshots locais", as_of)
    return {"linkedNow": linked, "pending": [p["slug"] for p in pending], "videos": len(summaries), "appError": app_error}


def run_daily(as_of=None, app_json=None, no_app=False, refresh=False):
    analytics = analytics_dir()
    missing = missing_credentials()
    if missing:
        write_status(
            analytics,
            "aguardando credenciais/aprovação da API",
            "Faltam as variáveis: %s.\n\n"
            "O baseline já importado (analytics/BASELINE.md e analytics/LEARNINGS.md) continua valendo. "
            "Esta rodada não chama a API e não apaga snapshot. "
            "Quando o app da Accounts API for aprovado e os secrets existirem, o mesmo comando casa os posts que faltam e grava o snapshot de 7 dias."
            % ", ".join(missing),
        )
        print("aguardando credenciais/aprovação da API (" + ", ".join(missing) + ")")
        return 0
    try:
        client = Client.from_env()
        client.refresh()
        if client.rotated_refresh_token:
            print("A API devolveu um refresh token novo. Atualize o secret TIKTOK_REFRESH_TOKEN. O valor não foi gravado no repositório.")
        result = run_backfill(client, as_of=as_of, app_json=app_json, no_app=no_app, refresh=refresh)
    except TikTokAuthError as exc:
        write_status(
            analytics,
            "aguardando credenciais/aprovação da API",
            "A Accounts API recusou o token ou o escopo: %s\n\nAs curvas já salvas foram mantidas." % exc,
        )
        print("aguardando credenciais/aprovação da API")
        return 0
    except TikTokError as exc:
        write_status(analytics, "erro ao falar com a API", str(exc))
        print("erro: %s" % exc)
        return 1
    write_status(
        analytics,
        "ok",
        "Posts atualizados nesta rodada: %d. Vídeos com curva: %d. Pendentes: %d."
        % (len(result["linkedNow"]), result["videos"], len(result["pending"])),
    )
    print("insights ok: %d com curva, %d pendentes" % (result["videos"], len(result["pending"])))
    return 0


def run_cli(args):
    command = args.icmd
    as_of = parse_dt(args.as_of) if getattr(args, "as_of", None) else None
    if command == "auth":
        if getattr(args, "code", None):
            return exchange_auth_code(args.code, redirect_uri=getattr(args, "redirect_uri", None), out_path=getattr(args, "out", None))
        return print_auth_help()
    if command == "import":
        result = import_path(
            args.file,
            as_of=as_of,
            app_json=getattr(args, "app_json", None),
            no_app=getattr(args, "no_app", False),
            forced_slot=getattr(args, "slot", None) or "auto",
            default_slug=getattr(args, "slug", None),
            source=os.path.basename(args.file),
        )
        print("importados: %s" % ", ".join(result["linked"]))
        print("pendentes: %d" % len(result["pending"]))
        return 0
    if command == "backfill":
        if missing_credentials():
            print("backfill sem API: remontando o que já está em analytics/ e a lista de entregas.")
            result = run_backfill(None, as_of=as_of, app_json=getattr(args, "app_json", None), no_app=getattr(args, "no_app", False))
            print("vídeos com curva: %d; pendentes: %d" % (result["videos"], len(result["pending"])))
            return 0
        return run_daily(as_of=as_of, app_json=getattr(args, "app_json", None), no_app=getattr(args, "no_app", False), refresh=getattr(args, "refresh", False))
    if command == "daily":
        return run_daily(as_of=as_of, app_json=getattr(args, "app_json", None), no_app=getattr(args, "no_app", False), refresh=getattr(args, "refresh", False))
    if command == "status":
        path = os.path.join(analytics_dir(), "STATUS.md")
        if os.path.isfile(path):
            print(open(path, encoding="utf-8").read())
        else:
            print("sem analytics/STATUS.md — rode factory insights import ou factory insights daily")
        return 0
    print("comando desconhecido")
    return 2
