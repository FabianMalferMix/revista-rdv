"""Las formas en que sale un registro del log, para las pruebas de lo que no puede llevar."""

import logging

from config.logformat import JsonFormatter, PlainFormatter


def outputs(record):
    """Lo que sale de un registro: su mensaje, la línea JSON del log de producción, la del log de
    desarrollo y la de un formateador que añade la traza, si la lleva."""
    return {
        "el mensaje": record.getMessage(),
        "la línea JSON": JsonFormatter().format(record),
        "la línea de desarrollo": PlainFormatter().format(record),
        "el texto con la traza": logging.Formatter().format(record),
    }
