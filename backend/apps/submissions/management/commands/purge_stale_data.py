"""Retención de datos personales: purga lo que ya no hace falta conservar.

Minimización de datos (Ley 21.719). Cubre cuatro grupos:

  · suscriptores que nunca confirmaron (PENDING);
  · suscriptores DADOS DE BAJA — pedir la baja es pedir que dejemos de tratar los
    datos, así que conservarlos indefinidamente contradice lo que promete la política;
  · envíos ya resueltos (rechazados/retirados), con su adjunto privado;
  · registros de intentos de acceso de django-axes, que guardan direcciones IP y el
    usuario tecleado (ambos son datos personales): axes no borra por antigüedad sus
    registros de accesos ni de fallos.

Antes, vuelve a intentar borrar los archivos que no se pudieron borrar y quedaron anotados
(config/undeleted_files.py), sean de la purga anterior, del panel o de un guardado que se deshizo.

Correr periódicamente (cron/beat) o a mano. `--days` fija la antigüedad mínima.

Cada grupo se purga por separado: si uno falla, los demás se purgan igual, y el comando sale
con error al final. Los adjuntos los borra la señal de apps.media.filecleanup al confirmar;
uno que siga en el disco cuenta como fallo, y queda anotado para la purga siguiente.
"""

import logging
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import OperationalError, transaction
from django.utils import timezone

from apps.community.models import NewsletterSubscriber
from apps.submissions.models import Submission
from config import undeleted_files

logger = logging.getLogger(__name__)

# Los intentos de acceso se conservan bastante menos: su única utilidad es investigar
# un incidente reciente, y son PII (IP + usuario tecleado).
AXES_RETENTION_DAYS = 90


def _count(number, singular, plural):
    """El número con la palabra que concuerda con él: «1 envío», «2 envíos», «0 envíos»."""
    return f"{number} {singular if number == 1 else plural}"


class Command(BaseCommand):
    help = "Purga PII caducada: suscriptores, envíos resueltos e intentos de acceso."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=180, help="Antigüedad mínima (días).")
        parser.add_argument("--dry-run", action="store_true", help="Solo informa, no borra.")

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=options["days"])
        axes_cutoff = timezone.now() - timedelta(days=AXES_RETENTION_DAYS)

        # Cada uno, desde su último cambio de estado: quien vuelve a suscribirse empieza de
        # nuevo, y un envío rechazado hoy no se borra por haber llegado hace meses.
        pending = NewsletterSubscriber.objects.filter(
            status=NewsletterSubscriber.Status.PENDING, status_changed_at__lt=cutoff
        )
        unsubscribed = NewsletterSubscriber.objects.filter(
            status=NewsletterSubscriber.Status.UNSUBSCRIBED, status_changed_at__lt=cutoff
        )
        resolved = Submission.objects.filter(status__in=Submission.RESOLVED, resolved_at__lt=cutoff)
        n_pending, n_unsub, n_subm = pending.count(), unsubscribed.count(), resolved.count()
        n_axes = self._axes_queryset(axes_cutoff)
        counted = {
            "pending": _count(n_pending, "suscriptor pendiente", "suscriptores pendientes"),
            "unsubscribed": _count(n_unsub, "dado de baja", "dados de baja"),
            "resolved": _count(n_subm, "envío", "envíos"),
            "axes": _count(n_axes["count"], "intento de acceso", "intentos de acceso"),
        }

        if options["dry_run"]:
            retry = _count(undeleted_files.pending(), "archivo anotado", "archivos anotados")
            self.stdout.write(
                f"[dry-run] se borrarían {counted['pending']}, {counted['unsubscribed']}, "
                f"{counted['resolved']} y {counted['axes']}, y se volvería a intentar borrar "
                f"{retry}."
            )
            return

        errors = []
        retried = 0
        try:
            retried, still_undeleted = undeleted_files.retry()
        except Exception as exc:
            logger.exception(
                "La purga de %s falló",
                "archivos sin borrar",
                extra={"event": "submissions.purge_failed"},
            )
            errors.append(("archivos sin borrar", exc))
        else:
            if still_undeleted:
                # El ERROR de config/undeleted_files.py dice de qué campos son y por qué siguen.
                errors.append(
                    (_count(still_undeleted, "archivo sin borrar", "archivos sin borrar"), None)
                )

        attachments = [(sub.pk, sub.file.storage, sub.file.name) for sub in resolved if sub.file]
        left = []

        def check_attachments():
            # Después de que la señal intente borrarlos: los que siguen no se pudieron borrar, y
            # el ERROR de filecleanup dice por qué.
            left.extend(pk for pk, storage, name in attachments if storage.exists(name))

        groups = [
            ("envíos resueltos", resolved),
            ("suscriptores pendientes", pending),
            ("suscriptores dados de baja", unsubscribed),
            *(
                (f"registros de axes ({queryset.model.__name__})", queryset)
                for queryset in n_axes["querysets"]
            ),
        ]
        for label, queryset in groups:
            try:
                queryset.delete()
            except Exception as exc:
                logger.exception(
                    "La purga de %s falló", label, extra={"event": "submissions.purge_failed"}
                )
                errors.append((label, exc))
            else:
                if queryset is resolved:
                    transaction.on_commit(check_attachments)
        if left:
            rows = ("envío " if len(left) == 1 else "envíos ") + ", ".join(map(str, left))
            errors.append((f"{_count(len(left), 'adjunto', 'adjuntos')} ({rows})", None))

        if errors:
            # Una base que no responde se reintenta (la purga es idempotente); el resto se arregla
            # a mano.
            transient = next((e for _, e in errors if isinstance(e, OperationalError)), None)
            if transient is not None:
                raise transient
            raise CommandError(
                "La purga no terminó: " + "; ".join(label for label, _ in errors) + ". "
                "El log dice por qué."
            )
        retried_files = _count(
            retried,
            "archivo que no se había podido borrar",
            "archivos que no se habían podido borrar",
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Purgados: {counted['pending']}, {counted['unsubscribed']}, "
                f"{counted['resolved']} ({_count(len(attachments), 'adjunto', 'adjuntos')}), "
                f"{counted['axes']} y {retried_files}."
            )
        )

    def _axes_queryset(self, cutoff):
        """Intentos de acceso de django-axes anteriores al corte.

        Se resuelve de forma perezosa: si axes no estuviera instalado, la purga del
        resto no debe romperse.
        """
        total, querysets = 0, []
        try:
            from axes.models import AccessAttempt, AccessFailureLog, AccessLog
        except ImportError:  # pragma: no cover
            return {"count": 0, "querysets": []}
        for modelo, campo in (
            (AccessAttempt, "attempt_time"),
            (AccessLog, "attempt_time"),
            (AccessFailureLog, "attempt_time"),
        ):
            qs = modelo.objects.filter(**{f"{campo}__lt": cutoff})
            total += qs.count()
            querysets.append(qs)
        return {"count": total, "querysets": querysets}
