# Brief: pesquisa do produto (research.json)

Antes de escolher o produto, leia `analytics/LEARNINGS.md`, `analytics/BASELINE.md` e `analytics/GANCHOS.md`. O CLI cola embaixo o que a retenção já mostrou. Objetivo: confirmar o produto da referência (ou o produto em alta escolhido, inclusive em vídeo original sem referência) com dados REAIS do TikTok Shop BR.
1. Abra `analysis/metadata.json` (âncora do produto), `analysis/analysis.json` (números da referência) e `contracts/reference-blueprint.json` (construção cena a cena). Sem blueprint pronto, rode `factory blueprint <slug>` antes.
2. Ache o nome exato, o id e a URL no TikTok Shop BR. Fontes públicas: TokConnect (best-sellers BR / CSV), FastMoss, Kalodata, página do produto; Shopee/Mercado Livre/Amazon só como apoio.
3. Número de vendas: só com fonte (`soldCount.sourceUrl`). Sem fonte -> `soldCount: null` e explique em `soldCountNote`. **Nunca invente.**
4. Baixe fotos reais do anúncio para `assets/product/raw/` (guarde a URL de cada uma), recorte o produto em PNG transparente para `assets/cutout/` e remova textos/selos de marketplace. **Proibido gerar imagem com IA.**
5. Tendência: quantos criadores postam, crescimento e **curtidas verificadas da referência** (`trend.referenceLikes > 10000`), além do carrinho laranja e do formato 3D/2D. Views são apenas informativas. Vários vídeos do mesmo produto são bem-vindos (`variationOf`).
6. Grave `referenceUrl` com o link real do vídeo de referência no TikTok (o Arthur abre esse vídeo para achar o produto na cesta amarela). Em vídeo original, use um vídeo do TikTok em que o produto exato aparece na cesta. Nunca invente o link e não use YouTube nem página de produto. Se o vídeo for usar um som reutilizado do TikTok, grave também `audioUrl` (e `audioLabel` se souber); senão deixe os dois `null`.
7. Troque `status` para `ready` e rode `factory research <slug>`. Não exija `searchTerm`.
