# Blog do Elói — Hugo + GitHub Pages

Blog pessoal do Elói, gerado com [Hugo](https://gohugo.io/) (v0.172.0,
extended) e pronto para publicar no GitHub Pages — sem custo e com o
conteúdo em arquivos próprios, sem depender de nenhuma plataforma.

## O que tem aqui

| Seção | Conteúdo |
|---|---|
| Início (`/`) | Trio de fotos do feed do Instagram + apresentação |
| Textos (`/textos/`) | 64 posts do LinkedIn (2016–2026), cada um numa página |
| Tweets (`/tweets/`) | 150 tweets próprios curados + arquivo completo de 52.733 posts (2009–2026), com busca por ano, tipo e texto |
| Instagram (`/instagram/`) | Destaques Ideias (35), Elô (28) e Pálido (5) transcritos, com thumbnails; 12 posts do feed com fotos |
| Giro do Elói (`/giro/`) | Formato, edições de 6 e 7/dez/2026 e o podcast (feed RSS) |

O conteúdo foi gerado a partir de `~/workspace/blog-do-eloy/content/`
pelo script `tools/generate_content.py`. Nada foi inventado: datas, textos
e fatos vêm das fontes. Lacunas conhecidas (texto cortado pelo feed,
slides de carrossel não baixados, vídeos só com a capa, arquivo de stories
não transcrito) estão marcadas nas páginas.

Detalhe de arquitetura: o arquivo de 52.733 tweets **não** vira 52.733
páginas Hugo. Ele fica como dados JSON em `static/data/` e é carregado
ano a ano, sob demanda, por JavaScript, com busca e lazy loading.

## Publicar (o único passo que falta)

Pré-requisito: uma conta no GitHub. O nome de usuário ainda não é
conhecido — os passos abaixo usam `<usuario>` como placeholder.

1. Criar um repositório com o nome exato **`<usuario>.github.io`**
   (o nome tem que ser igual ao nome de usuário do GitHub — é isso que faz
   o site responder em `https://<usuario>.github.io/`).
2. No repositório, ir em **Settings → Pages → Build and deployment →
   Source** e escolher **GitHub Actions**.
3. Neste diretório, subir o conteúdo:
   ```bash
   git init
   git add .
   git commit -m "Blog do Elói — primeira versão"
   git branch -M main
   git remote add origin https://github.com/<usuario>/<usuario>.github.io.git
   git push -u origin main
   ```
4. O workflow `.github/workflows/hugo.yaml` roda sozinho a cada push na
   `main` e publica o site. Acompanhe em **Actions**; quando terminar, o
   site está em `https://<usuario>.github.io/`.

O `baseURL` é resolvido automaticamente no workflow a partir do dono do
repositório — não precisa editar `hugo.toml` para publicar.

## Rodar localmente

```bash
hugo server        # prévia em http://localhost:1313
hugo --minify      # build de produção em ./public
```

Precisa do Hugo extended instalado (v0.172.0). Nesta VM ele está em
`~/.local/bin/hugo`.

## Atualizar o conteúdo

1. Atualizar as fontes em `~/workspace/blog-do-eloy/content/`.
2. Rodar `python3 tools/generate_content.py` (regera textos, Instagram,
   Giro, dados e fotos — sem tocar nas fontes).
3. `hugo --minify` para conferir o build e `git push` para publicar.
