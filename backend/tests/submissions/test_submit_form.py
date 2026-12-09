"""El formulario para enviar una propuesta: el campo del archivo apunta con aria-describedby a
una ayuda que está en ella, y un envío crea la propuesta, salvo el que llena el campo trampa,
que se descarta con el mismo agradecimiento.
"""

import pytest
from django.urls import reverse

from apps.submissions.forms import SubmissionForm
from apps.submissions.models import Submission
from tests.factories import soup

pytestmark = pytest.mark.django_db


def test_submit_file_help_aria_reference_resolves(client):
    """Al llegar al campo del archivo, el lector de pantalla lee su ayuda (los formatos y el
    tamaño máximo): el aria-describedby del campo apunta a un elemento que existe y la lleva."""
    page = soup(client, reverse("submissions:submit"))
    described_by = page.select_one('input[type="file"]').get("aria-describedby")
    assert described_by, "el campo del archivo no remite a su ayuda"
    target = page.find(id=described_by)
    assert target is not None, f"aria-describedby apunta a «{described_by}», que no existe"
    assert target.get_text() == SubmissionForm.base_fields["file"].help_text


def test_submission_post_creates(client):
    resp = client.post(
        reverse("submissions:submit"),
        data={
            "author_name": "Ana",
            "author_email": "ana@example.com",
            "type": "resena",
            "title": "Mi propuesta",
            "body": "cuerpo",
            "apodo": "",
        },
    )
    assert resp.status_code == 302
    assert Submission.objects.filter(title="Mi propuesta").exists()


def test_submission_honeypot_is_dropped(client):
    resp = client.post(
        reverse("submissions:submit"),
        data={
            "author_name": "Bot",
            "author_email": "bot@spam.com",
            "type": "otro",
            "title": "spam",
            "body": "x",
            "apodo": "bot",
        },
    )
    # Control: el bot recibe el mismo agradecimiento que un envío de verdad.
    assert resp.status_code == 302 and resp["Location"] == reverse("submissions:submit_thanks")
    assert not Submission.objects.filter(title="spam").exists()
