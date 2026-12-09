#!/usr/bin/env python3
"""Gera o conteúdo do Blog do Elói (Hugo) a partir das fontes compiladas.

Fontes (somente leitura, nunca modificadas):
  ~/workspace/blog-do-eloy/content/
    linkedin-posts-completos.md  -> content/textos/post-NNN.md (64 posts)
    instagram-completo.md        -> content/instagram/_index.md
    instagram-fotos/             -> static/img/instagram/feed/
    giro-resumo.md               -> content/giro/_index.md (trechos literais)
    tweets-full/tweets-*.json    -> static/data/tweets-YYYY.json
    tweets-curados.json, _stats.json -> data/
  ~/workspace/blog-do-eloy/work/{ideias,ideias-faltantes,elo,palido}/
    thumbnails dos destaques      -> static/img/instagram/stories/

Nada é inventado: datas, textos e fatos vêm das fontes. Lacunas conhecidas
são mantidas como lacunas (ver README do site).
"""
import json
import re
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

SRC = Path.home() / "workspace/blog-do-eloy/content"
WORK = Path.home() / "workspace/blog-do-eloy/work"
SITE = Path(__file__).resolve().parent.parent
CONTENT = SITE / "content"
STATIC = SITE / "static"
DATA = SITE / "data"

MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5,
    "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
}
TZ = timezone(timedelta(hours=-3))


def slugify(s: str) -> str:
    s = s.lower()
    for a, b in [("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"), ("é", "e"),
                 ("ê", "e"), ("í", "i"), ("ó", "o"), ("ô", "o"), ("õ", "o"),
                 ("ú", "u"), ("ç", "c")]:
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def autolink(text: str) -> str:
    """Envolve URLs soltas em <...> para o Goldmark linkar."""
    return re.sub(r"(?<!\()(?<!\[)(https?://[^\s\)\]]+)", r"<\1>", text)


# ---------------------------------------------------------------- LinkedIn
def parse_linkedin():
    src = (SRC / "linkedin-posts-completos.md").read_text(encoding="utf-8")
    parts = re.split(r"^### (\d+)\. (.+)$", src, flags=re.M)
    # parts: [pre, n1, head1, body1, n2, head2, body2, ...]
    posts = []
    for i in range(1, len(parts), 3):
        n = int(parts[i])
        head = parts[i + 1].strip()
        body = parts[i + 2]
        m_link = re.search(r"^Link: (\S+)\s*$", body, flags=re.M)
        link = m_link.group(1) if m_link else None
        m_txt = re.search(r"^(?:Texto(?: completo)?|Legenda): \"(.*)\"(.*)$",
                          body, flags=re.M)
        if not m_txt:
            print(f"ERRO: post {n} sem texto reconhecível", file=sys.stderr)
            sys.exit(1)
        texto, resto = m_txt.group(1), m_txt.group(2)
        cortado = "cortado pelo feed" in resto or "[cortado pelo feed]" in texto
        texto = texto.replace("**[cortado pelo feed]**", "").strip()
        nota = resto.replace("**[cortado pelo feed]**", "").strip()
        nota = nota.strip("() ") if nota.startswith("(") else nota
        if nota in ("", "o feed repete trechos e corta o final; apresentado sem a repetição",
                    "o feed repete esse trecho várias vezes; apresentado uma vez",
                    "o feed repete o trecho; apresentado uma vez"):
            nota = ""
        editado = "(Editado)" in head
        video = "vídeo" in head
        head_limpo = head.replace(" (Editado)", "").replace(
            " (vídeo, único da aba Vídeos)", "")
        m_data = re.match(
            r"^(\d{1,2}) de (\w+) de (\d{4}), (\d{2}):(\d{2})$", head_limpo)
        data_iso = None
        if m_data:
            d, mes, a, h, mi = m_data.groups()
            dt = datetime(int(a), MESES[mes], int(d), int(h), int(mi), tzinfo=TZ)
            data_iso = dt.isoformat()
        posts.append({
            "n": n, "head": head_limpo, "data_iso": data_iso, "link": link,
            "texto": texto, "cortado": cortado, "editado": editado,
            "video": video, "nota": nota,
        })
    assert len(posts) == 64, f"esperava 64 posts, achei {len(posts)}"
    return posts


def write_linkedin(posts):
    outdir = CONTENT / "textos"
    outdir.mkdir(parents=True, exist_ok=True)
    for p in posts:
        fm = ["---"]
        fm.append(f'title: "Post no LinkedIn · {p["head"]}"')
        if p["data_iso"]:
            fm.append(f"date: {p['data_iso']}")
        fm.append(f"weight: {p['n']}")
        fm.append(f"data_exibida: \"{p['head']}\"")
        if p["link"]:
            fm.append(f"link_original: \"{p['link']}\"")
        if p["cortado"]:
            fm.append("cortado: true")
        if p["editado"]:
            fm.append("editado: true")
        if p["video"]:
            fm.append("video: true")
        fm.append("---\n")
        body = autolink(p["texto"]) + "\n"
        if p["cortado"]:
            body += ("\n> *Texto cortado pelo feed do LinkedIn — "
                     "o trecho final não foi capturado.*\n")
        if p.get("nota"):
            body += f"\n> *Nota da coleta: {p['nota']}*\n"
        if p["link"]:
            body += f"\n[Ver o post original no LinkedIn]({p['link']})\n"
        (outdir / f"post-{p['n']:03d}.md").write_text(
            "\n".join(fm) + body, encoding="utf-8")
    print(f"LinkedIn: {len(posts)} páginas em content/textos/")


# ---------------------------------------------------------------- Instagram
def copy_feed_photos():
    manifest = json.loads((SRC / "instagram-fotos/manifest.json").read_text())
    dest = STATIC / "img/instagram/feed"
    dest.mkdir(parents=True, exist_ok=True)
    mapping = {}
    for item in manifest:
        src_file = SRC / "instagram-fotos" / Path(item["file"]).name
        shutil.copy2(src_file, dest / Path(item["file"]).name)
        mapping[item["n"]] = {
            "file": Path(item["file"]).name,
            "media_type": item["media_type"],
            "created_at": item["created_at"],
        }
    print(f"Instagram feed: {len(mapping)} fotos copiadas")
    return mapping


def copy_story_thumbs():
    """Junta os thumbnails dos 3 destaques, ordenados por data de criação."""
    dest = STATIC / "img/instagram/stories"
    dest.mkdir(parents=True, exist_ok=True)
    groups = {"ideias": ["ideias-faltantes", "ideias"],
              "elo": ["elo"], "palido": ["palido"]}
    result = {}
    for name, folders in groups.items():
        items = []
        for folder in folders:
            m = json.loads((WORK / folder / "manifest.json").read_text())
            for it in m:
                items.append((it["created_at"],
                              WORK / folder / Path(it["file"]).name))
        items.sort(key=lambda x: x[0])
        result[name] = []
        for i, (created_at, path) in enumerate(items, 1):
            fname = f"{name}-{i:02d}.jpg"
            shutil.copy2(path, dest / fname)
            result[name].append({"file": fname, "created_at": created_at})
        print(f"Stories {name}: {len(items)} thumbnails copiados")
    return result


def build_instagram(feed_map, thumbs):
    src = (SRC / "instagram-completo.md").read_text(encoding="utf-8")
    lines = src.split("\n")
    out = ["---",
           'title: "Instagram — @eloiderosso"',
           'description: "Destaques Ideias, Elô e Pálido transcritos, feed com fotos e inventário do arquivo de stories."',
           "weight: 30",
           "---", ""]
    in_feed = False
    for line in lines:
        if line.startswith("# Instagram completo"):
            continue
        if line.startswith("## "):
            in_feed = line.startswith("## Fotos do feed")
            out.append(line)
            if line.startswith("## Ideias —"):
                out.append("")
                out.append(gallery_html("ideias", thumbs["ideias"],
                                        "Stories do destaque Ideias"))
            elif line.startswith("## Elô —"):
                out.append("")
                out.append(gallery_html("elo", thumbs["elo"],
                                        "Stories do destaque Elô"))
            elif line.startswith("## Pálido —"):
                out.append("")
                out.append(gallery_html("palido", thumbs["palido"],
                                        "Stories do destaque Pálido"))
            continue
        m = re.match(r"^### (\d+)\. (\d{4}-\d{2}-\d{2}) · "
                     r"(imagem|vídeo|carrossel)", line)
        if in_feed and m:
            n = int(m.group(1))
            out.append(line)
            info = feed_map.get(n)
            if info:
                out.append("")
                out.append(f"![Foto do post {n} do feed]"
                           f"(/img/instagram/feed/{info['file']})")
                if info["media_type"] == "video":
                    out.append("\n*Vídeo — só a capa foi recuperada; "
                               "o arquivo de vídeo não foi baixado.*")
                elif info["media_type"] == "carousel":
                    out.append("\n*Carrossel — só a capa foi baixada; "
                               "os demais slides não foram recuperados.*")
            continue
        out.append(line)
    (CONTENT / "instagram" / "_index.md").write_text(
        "\n".join(out), encoding="utf-8")
    print("Instagram: content/instagram/_index.md gerado")


def gallery_html(name, items, label):
    figs = []
    for i, it in enumerate(items, 1):
        figs.append(
            f'<figure><img src="/img/instagram/stories/{it["file"]}" '
            f'alt="{label} — {it["created_at"][:10]}" loading="lazy">'
            f'<figcaption>{i} · {it["created_at"][:10]}</figcaption></figure>')
    return ('<div class="thumbs">\n' + "\n".join(figs) + '\n</div>\n\n'
            f'*Thumbnails dos stories do destaque ({len(items)}), '
            f'em ordem cronológica. Só a imagem de capa foi recuperada; '
            f'o conteúdo de vídeo não foi baixado.*')


# ---------------------------------------------------------------- Giro
def build_giro():
    src = (SRC / "giro-resumo.md").read_text(encoding="utf-8")
    # Trechos literais: formato e as duas edições
    m_formato = re.search(r"## Formato\n\n(.*?)\n## O espaço", src, flags=re.S)
    formato = m_formato.group(1).strip() if m_formato else ""
    m_ed7 = re.search(r"### 7/dez/2026 \(segunda-feira\) — completa\n(.*?)\n### 6/dez/2026",
                      src, flags=re.S)
    ed7 = m_ed7.group(1).strip() if m_ed7 else ""
    m_ed6 = re.search(r"### 6/dez/2026 — parcial\n(.*?)\n### Divergência",
                      src, flags=re.S)
    ed6 = m_ed6.group(1).strip() if m_ed6 else ""
    feed_atual = ("https://muse.ai/podcasts/feed/1487515864437092/"
                  "a0aff2aa-7472-41df-86cd-3207bbb14fdb")
    texto = f"""---
title: "Giro do Elói"
description: "Briefing diário às 7h30: as dez notícias do dia, o Internacional, Fora da Bolha e Cultura — e o podcast."
weight: 40
---

Briefing diário às 7h30 (Porto Alegre): as dez notícias do dia, a 11ª obrigatória sobre o Internacional, Fora da Bolha e Cultura. Abaixo, o formato e as duas primeiras edições registradas (6 e 7 de dezembro de 2026).

## Formato

{formato}

## Edição de 7 de dezembro de 2026 (segunda-feira) — completa

{ed7}

## Edição de 6 de dezembro de 2026 — parcial

{ed6}

## Podcast

O Giro virou podcast em 7 de dezembro de 2026: episódio piloto de ~15 a 18 minutos, dois apresentadores em estilo de rádio animado (DJ Cara + Paulo Jalaska), roteiro de ~2.700 palavras com as 10 notícias + Inter e um giro rápido por Fora da Bolha e Cultura no fim. O episódio foi regenerado em 7/12/2026 (18min45s) porque a primeira voz do Paulo soou robótica.

Feed RSS (válido): [{feed_atual}]({feed_atual})

Um feed anterior morreu quando o piloto foi retirado do ar para regenerar com a voz nova — quem assinou o antigo não recebe os novos episódios. A estreia oficial do podcast foi a edição de 8 de dezembro de 2026, 7h30, ainda não registrada aqui: o banco capturado terminava em 7/12.

## O que falta conferir antes de republicar

- **Inter com 41 pontos na edição de 6/12 e 42 pontos na de 7/12.** O campeonato já tinha terminado em 2/12, então não é atualização de tabela — parece erro de uma das edições. Não corrigi nenhum dos dois números: revisão editorial separada antes de republicar esse trecho.
- A edição de 8/12/2026 (estreia oficial do podcast) não foi verificada.
"""
    (CONTENT / "giro" / "_index.md").write_text(texto, encoding="utf-8")
    print("Giro: content/giro/_index.md gerado")


# ---------------------------------------------------------------- Tweets
def copy_tweets_data():
    dest = STATIC / "data"
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted((SRC / "tweets-full").glob("tweets-*.json")):
        shutil.copy2(f, dest / f.name)
        n += 1
    shutil.copy2(SRC / "tweets-curados.json", DATA / "tweets_curados.json")
    shutil.copy2(SRC / "tweets-full" / "_stats.json", DATA / "tweets_stats.json")
    print(f"Tweets: {n} arquivos de arquivo copiados para static/data/")


# ---------------------------------------------------------------- Índices
def write_indexes():
    (CONTENT / "textos" / "_index.md").write_text(
        "---\ntitle: \"Textos\"\n"
        "description: \"Posts publicados no LinkedIn, 2016 a 2026 — texto exato, sem reescrita.\"\n"
        "weight: 10\n---\n\n"
        "Posts publicados no LinkedIn, de 2016 a 2026. "
        "Os 9 mais recentes têm data exata e link direto; os outros 55 trazem "
        "o texto como exibido no feed e a data relativa da coleta "
        "(7 de dezembro de 2026). Nada foi reescrito ou completado: "
        "onde o feed cortava o texto, está marcado como cortado.\n",
        encoding="utf-8")
    (CONTENT / "tweets" / "_index.md").write_text(
        "---\ntitle: \"Tweets\"\n"
        "description: \"Arquivo completo do X/Twitter, 2009 a 2026: 52.733 posts, com busca por ano, tipo e texto.\"\n"
        "weight: 20\n---\n\n"
        "Arquivo completo do X/Twitter (@eloiderosso), de 29 de dezembro de 2009 "
        "a 2 de novembro de 2026: **52.733 posts**. Abaixo, os 150 tweets "
        "próprios curados; mais abaixo, o arquivo completo, navegável por ano, "
        "com busca por texto e filtro por tipo. O arquivo é carregado por ano, "
        "sob demanda — nada aqui é inventado e não há métricas de engajamento, "
        "porque o arquivo original não as tem.\n",
        encoding="utf-8")
    home = """---
title: "Blog do Elói"
weight: 1
trio:
  - img: "/img/instagram/feed/04-17872742291773495.jpg"
    caption: "Elói com a Eloísa nos ombros — 11 de outubro de 2022"
  - img: "/img/instagram/feed/06-17983060462871172.jpg"
    caption: "Aniversário de 30 anos — 20 de janeiro de 2023"
  - img: "/img/instagram/feed/01-17916053962436234.jpg"
    caption: "Primeiro post do feed — 22 de junho de 2020"
---

Elói de Rosso, Porto Alegre. Pai da Eloísa. Risco financeiro.
Filosofia, IA e Inter.

Este é o meu blog pessoal: os textos do LinkedIn, o arquivo completo
do Twitter/X, o Instagram e o Giro do Elói — tudo num lugar que é meu,
sem depender de nenhuma plataforma.
"""
    (CONTENT / "_index.md").write_text(home, encoding="utf-8")
    print("Índices: _index.md da home e das seções escritos")


def main():
    for d in [CONTENT / "textos", CONTENT / "tweets",
              CONTENT / "instagram", CONTENT / "giro"]:
        d.mkdir(parents=True, exist_ok=True)
    posts = parse_linkedin()
    write_linkedin(posts)
    feed_map = copy_feed_photos()
    thumbs = copy_story_thumbs()
    build_instagram(feed_map, thumbs)
    build_giro()
    copy_tweets_data()
    write_indexes()
    print("OK — conteúdo gerado.")


if __name__ == "__main__":
    main()
