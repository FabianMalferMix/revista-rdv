"""Las páginas públicas de los textos: la ficha de uno publicado, una sección, que los cuenta y los
pagina, y las colecciones, en su índice y en su ficha."""

import pytest
from django.urls import reverse

from apps.content.models import Collection, CollectionArticle, PublishStatus, Section
from tests.factories import make_article, make_published_article, soup
from tests.factories import publish as _publish

pytestmark = pytest.mark.django_db


def test_article_detail_ok_for_published(client):
    article = _publish(make_article(slug="visible", title="Reseña Visible"))
    resp = client.get(reverse("content:article_detail", args=[article.slug]))
    assert resp.status_code == 200
    assert b"Rese\xc3\xb1a Visible" in resp.content


def test_section_pagination(client):
    """La sección cuenta sus textos, y solo los suyos, y enseña doce por página; la segunda, el
    resto."""
    section = Section.objects.create(slug="sec", name="Sec")
    for i in range(15):
        _publish(make_article(slug=f"art{i}", section=section))
    make_published_article(slug="sin-seccion")  # no es de la sección: no se cuenta
    url = reverse("content:section_detail", args=["sec"])
    first = soup(client, url)
    assert len(first.select("li.article-card")) == 12
    count = first.select_one("nav.pagination .pagination-count").get_text()
    assert " ".join(count.split()) == "1–12 de 15 textos"
    assert len(soup(client, url, data={"page": "2"}).select("li.article-card")) == 3


def test_collection_index_and_detail(client):
    article = _publish(make_article(slug="en-coleccion", title="Pieza en Colección"))
    collection = Collection.objects.create(
        slug="antologia", title="Antología Demo", status=PublishStatus.PUBLISHED
    )
    CollectionArticle.objects.create(collection=collection, article=article, position=0)

    index = client.get(reverse("content:collection_index"))
    assert index.status_code == 200
    assert b"Antolog\xc3\xada Demo" in index.content

    detail = client.get(reverse("content:collection_detail", args=[collection.slug]))
    assert detail.status_code == 200
    assert b"Pieza en Colecci\xc3\xb3n" in detail.content
