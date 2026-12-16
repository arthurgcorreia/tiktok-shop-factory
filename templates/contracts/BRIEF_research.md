# Brief: pesquisa do produto (research.json)

Antes de escolher o produto, leia `analytics/LEARNINGS.md` e `analytics/BASELINE.md`. O CLI cola embaixo o que a retenção já mostrou. Objetivo: confirmar o produto da referência (ou o produto em alta escolhido) com dados REAIS do TikTok Shop BR.
1. Abra `analysis/metadata.json` (âncora do produto) e `analysis/analysis.json` (números da referência).
2. Ache o nome exato, o id e a URL no TikTok Shop BR. Fontes públicas: TokConnect (best-sellers BR / CSV), FastMoss, Kalodata, página do produto; Shopee/Mercado Livre/Amazon só como apoio.
3. Número de vendas: só com fonte (`soldCount.sourceUrl`). Sem fonte -> `soldCount: null` e explique em `soldCountNote`. **Nunca invente.**
4. Baixe fotos reais do anúncio para `assets/product/raw/` (guarde a URL de cada uma), recorte o produto em PNG transparente para `assets/cutout/` e remova textos/selos de marketplace. **Proibido gerar imagem com IA.**
5. Preencha `searchTerm` com o termo que o comprador digita (de preferência conferido no Creator Search Insights).
6. Tendência: quantos criadores postam, crescimento, views da referência. Vários vídeos do mesmo produto são bem-vindos (`variationOf`).
7. Troque `status` para `ready` e rode `factory research <slug>`.
