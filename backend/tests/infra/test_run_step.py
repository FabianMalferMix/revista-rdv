"""tools/ci/run_step.py, que ensaya en local los jobs del CI que solo corren en GitHub: los pasos que
lee del workflow, cuáles corre, el proyecto de Compose en que los corre y lo que borra al desarmar.

Docker y bash van con dobles, salvo en la prueba que le pregunta a Compose de verdad qué proyecto
usarían los pasos: esa corre donde hay Docker (el CI) y se salta en la imagen de desarrollo.
"""

import os
import re
import shutil
import subprocess

import pytest

from tests.repo_root import load, locate, read

yaml = pytest.importorskip("yaml")
WORKFLOW = ".github/workflows/ci.yml"


@pytest.fixture
def run_step(tmp_path, monkeypatch):
    """El guion, con su carpeta del ensayo en `tmp_path`: nunca en la de quien corre la prueba."""
    module = load("tools/ci/run_step.py")
    home = tmp_path / "ensayo"
    places = {
        "HOME": home,
        "COPY": home / "arbol",
        "TEMP": home / "temp",
        "LOGS": home / "registros",
        "GITHUB_ENV": home / "github_env",
    }
    for name, path in places.items():
        monkeypatch.setattr(module, name, path)
    return module


def _as_github_reads(value):
    """Lo que lee GitHub, con los escalares como texto, que es como llegan a bash."""
    if isinstance(value, dict):
        return {key: _as_github_reads(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_as_github_reads(item) for item in value]
    return str(value)


def test_the_steps_are_the_ones_github_reads(run_step):
    """run_step.py lee los pasos por su sangría, sin PyYAML: si leyera un bloque distinto del que
    lee GitHub, ensayaría otra cosa que la que corre el CI."""
    text = read(WORKFLOW)
    jobs = yaml.safe_load(text)["jobs"]
    for job in run_step.JOBS:
        steps = run_step.job_steps(text, job)
        assert [step.fields for step in steps] == _as_github_reads(jobs[job]["steps"]), job
        expected = {key: value for key, value in jobs[job].items() if key != "steps"}
        assert run_step.job_fields(text, job) == _as_github_reads(expected), job
    # Control: lo comparado son los pasos de verdad, con sus bloques.
    steps = {step.name: step for step in run_step.job_steps(text, "prod-runtime")}
    assert (
        "docker compose up -d --build" in steps["Levantar producción con su compose"].fields["run"]
    )


SAMPLE = """jobs:
  uno:
    runs-on: ubuntu-latest
    env:
      # Un comentario dentro del env.
      NOMBRE: valor
      CITADO: "dos # no es un comentario"
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7

      # Un comentario entre pasos, a la sangría de los pasos.
      - name: "Un nombre, entre comillas"
        run: echo hola # el comentario no es de la orden
      - name: Un bloque
        if: failure()
        env:
          PASO: tres
        run: |
          primera

            sangrada
          'última'

      - name: Sin salto final
        run: |-
          uno
          dos
  dos:
    runs-on: ubuntu-latest
    steps:
      - run: echo fin
"""


def test_the_reader_keeps_what_yaml_keeps(run_step):
    """Lo que hay en un workflow y el lector tiene que leer igual que YAML: comentarios entre
    pasos y tras un valor, comillas, bloques con líneas en blanco y más sangría, `|-`, el `env:`
    del job y el de un paso, y un job que termina el archivo."""
    jobs = yaml.safe_load(SAMPLE)["jobs"]
    for job in ("uno", "dos"):
        steps = run_step.job_steps(SAMPLE, job)
        assert [step.fields for step in steps] == _as_github_reads(jobs[job]["steps"]), job
        expected = {key: value for key, value in jobs[job].items() if key != "steps"}
        assert run_step.job_fields(SAMPLE, job) == _as_github_reads(expected), job
    lines = SAMPLE.splitlines()
    first = run_step.job_steps(SAMPLE, "uno")[1]
    assert lines[first.line - 1] == '      - name: "Un nombre, entre comillas"'


def test_the_preparation_is_the_start_of_each_job(run_step):
    """Con un paso nombrado, corren antes los que preparan el job. Tienen que ser los primeros del
    job en el workflow, para que lo que mira el paso ya esté levantado."""
    text = read(WORKFLOW)
    for job, names in run_step.PREPARATION.items():
        steps = [step.name for step in run_step.job_steps(text, job) if "uses" not in step.fields]
        assert steps[: len(names)] == list(names), (
            f"PREPARATION, en tools/ci/run_step.py, nombra los primeros pasos de {job} tal como "
            f"están en {WORKFLOW}, y allí son {steps[: len(names)]}. Si cambió el nombre de un "
            "paso, cámbialo también en PREPARATION."
        )


def test_a_named_step_runs_after_the_ones_that_prepare_it(run_step):
    """Basta un trozo del nombre si está en un solo paso; si está en varios o en ninguno, el
    mensaje dice cuáles y los parecidos."""
    steps = run_step.job_steps(read(WORKFLOW), "prod-runtime")
    chosen = run_step.select("prod-runtime", steps, ["defensivas"])
    assert [step.label for step in chosen] == [
        "actions/checkout@v7",
        *run_step.PREPARATION["prod-runtime"],
        "Cabeceras defensivas de /media/",
        "Registro de producción, si algo falló",
    ]
    assert run_step.select("prod-runtime", steps, []) == steps
    with pytest.raises(run_step.CannotRun, match="está en 2 pasos de prod-runtime"):
        run_step.select("prod-runtime", steps, ["a través de Caddy"])
    with pytest.raises(run_step.CannotRun, match="Los más parecidos: «Cabeceras defensivas"):
        run_step.select("prod-runtime", steps, ["Cabeceras defensivas de /medios/"])


def test_the_steps_get_the_rehearsal_project_and_not_the_terminal(run_step, monkeypatch):
    """Lo que exporta la terminal de quien ensaya no llega a los pasos (le ganaría al .env, como
    una COMPOSE_PROJECT_NAME del sitio de desarrollo), y lo que backup-restore crea fuera de
    Compose lleva delante el nombre del proyecto."""
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "resenas")
    monkeypatch.setenv("POSTGRES_PASSWORD", "de-la-terminal")
    fields = run_step.job_fields(read(WORKFLOW), "backup-restore")
    assert set(fields["env"]) == set(run_step.NAMED), (
        "Las variables del env de backup-restore nombran lo que el job crea fuera de Compose: "
        "NAMED, en tools/ci/run_step.py, las tiene que listar todas, para que en local lleven "
        "delante el nombre del proyecto."
    )
    env = run_step.step_environment("backup-restore", fields["env"], {"DEL_PASO": "sí"})
    assert env["COMPOSE_PROJECT_NAME"] == run_step.PROJECT
    assert "POSTGRES_PASSWORD" not in env
    assert env["BK_DB"] == f"{run_step.PROJECT}-bk-db"
    assert env["PROXY_HTTP_PORT"].startswith("127.0.0.1:")
    assert env["PROXY_HTTPS_PORT"].startswith("127.0.0.1:")
    assert env["RUNNER_TEMP"] == str(run_step.TEMP)
    assert env["GITHUB_JOB"] == "backup-restore"
    # Control: lo que sí pasa de la terminal, y lo que dejó un paso anterior.
    assert env["PATH"] == os.environ["PATH"]
    assert env["DEL_PASO"] == "sí"


def test_compose_takes_the_project_of_the_steps_over_the_one_of_the_ci(run_step):
    """La negativa se apoya en esto: el COMPOSE_PROJECT_NAME del entorno de los pasos le gana al
    de ci/prod.env, que es el del sitio de desarrollo. Se le pregunta a Compose de verdad."""
    if not shutil.which("docker"):
        pytest.skip(
            "docker no está en esta máquina: la imagen de desarrollo no lo trae, y el CI sí"
        )
    if subprocess.run(["docker", "compose", "version"], capture_output=True).returncode != 0:
        pytest.skip("docker compose no está en esta máquina")
    for name in ("docker-compose.yml", "docker-compose.prod.yml", "ci/prod.env"):
        target = run_step.COPY / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(locate(name), target)
    env = run_step.step_environment("prod-runtime", {}, {})
    assert run_step.resulting_project(env) == run_step.PROJECT
    # Control: sin la variable, Compose usaría el proyecto del sitio de desarrollo.
    del env["COMPOSE_PROJECT_NAME"]
    assert run_step.resulting_project(env) == run_step.development_project()


@pytest.fixture
def rehearsal(run_step, monkeypatch):
    """main() sin Docker ni bash: lo que haría con la copia, el proyecto y los puertos, de
    mentira. Devuelve la lista de los pasos que corrió."""
    ran = []

    def run_one(step, index, env, deadline):
        ran.append(step.label)
        return True, run_step.LOGS / f"{index:02d}.txt", False

    monkeypatch.setattr(run_step, "teardown", lambda images: {})
    monkeypatch.setattr(run_step, "copy_tree", lambda: run_step.COPY.mkdir(parents=True))
    monkeypatch.setattr(run_step, "busy_ports", lambda: [])
    monkeypatch.setattr(run_step, "run_one", run_one)
    return ran


@pytest.mark.parametrize(
    "project, message",
    [
        ("resenas", "Los pasos usarían el proyecto «resenas», el del sitio de desarrollo"),
        ("otro", "Los pasos usarían el proyecto «otro», y el del ensayo es «resenas-ensayo»"),
    ],
)
def test_it_runs_nothing_outside_its_own_project(
    run_step, rehearsal, monkeypatch, capsys, project, message
):
    """Un `docker compose down -v` en el proyecto del sitio de desarrollo borraría su base: si
    Compose dice que los pasos usarían otro proyecto que el del ensayo, no corre ninguno."""
    monkeypatch.setattr(run_step, "resulting_project", lambda env: project)
    assert run_step.main(["prod-runtime", "defensivas"]) == 2
    assert message in capsys.readouterr().out
    assert rehearsal == []


def test_in_its_own_project_it_runs_the_step_after_its_preparation(
    run_step, rehearsal, monkeypatch, capsys
):
    """El control de la negativa: en su proyecto corre el paso, con los que lo preparan delante, y
    al final dice cómo desarmarlo."""
    monkeypatch.setattr(run_step, "resulting_project", lambda env: run_step.PROJECT)
    assert run_step.main(["prod-runtime", "defensivas"]) == 0
    assert rehearsal == [*run_step.PREPARATION["prod-runtime"], "Cabeceras defensivas de /media/"]
    assert "python3 tools/ci/run_step.py --desarmar" in capsys.readouterr().out


class FakeDocker:
    """Docker de mentira: lo que lista y lo que borra. Hay cosas del ensayo, por su etiqueta de
    Compose o por su nombre, y cosas de otros proyectos."""

    def __init__(self, copy, project):
        self.project = project
        self.containers = {
            f"{project}-web-1": (project, str(copy)),
            f"{project}-bk-db": (None, ""),
            "resenas-web-1": ("resenas", "/home/alguien/Reseñas"),
            "ambientalia-db-1": ("ambientalia", "/home/alguien/ambientalia"),
        }
        self.volumes = {f"{project}_pgdata": project, "resenas_pgdata": "resenas"}
        self.networks = {
            f"{project}_default": project,
            f"{project}-bknet": None,
            "resenas_default": "resenas",
            "bridge": None,
        }
        self.images = [
            f"resenas-app:{project}",
            f"{project}-prod:latest",
            "resenas-app:dev",
            "resenas-prod:latest",
            "postgres:16",
        ]
        self.removed = []

    def __call__(self, *args, timeout=600):
        label = next((arg.split("=", 2)[2] for arg in args if arg.startswith("label=")), None)
        match args:
            case ("ps", "-a", *_) if "working_dir" in args[-1]:
                return "".join(
                    f"{name}\t{workdir}\n"
                    for name, (owner, workdir) in self.containers.items()
                    if owner == label
                )
            case ("ps", "-a", *_):
                return "".join(
                    f"{name}\n"
                    for name, (owner, _) in self.containers.items()
                    if label is None or owner == label
                )
            case ("volume", "ls", *_):
                return "".join(
                    f"{name}\n" for name, owner in self.volumes.items() if owner == label
                )
            case ("network", "ls", *_):
                return "".join(
                    f"{name}\n"
                    for name, owner in self.networks.items()
                    if label is None or owner == label
                )
            case ("image", "ls", *_):
                return "".join(f"{image}\n" for image in self.images)
            case ("rm", "-f", *names):
                self.removed.append(("rm", sorted(names)))
                for name in names:
                    del self.containers[name]
            case ("volume", "rm", *names):
                self.removed.append(("volume rm", sorted(names)))
                for name in names:
                    del self.volumes[name]
            case ("network", "rm", *names):
                self.removed.append(("network rm", sorted(names)))
                for name in names:
                    del self.networks[name]
            case ("rmi", *names):
                self.removed.append(("rmi", sorted(names)))
                self.images = [image for image in self.images if image not in names]
            case _:
                raise AssertionError(f"docker {' '.join(args)}: la prueba no lo espera")
        return ""


def test_disarming_removes_only_what_is_its_own(run_step, monkeypatch):
    """--desarmar borra lo del ensayo: lo que Compose etiqueta con su proyecto, desde su copia, y
    lo que lleva su nombre delante. Lo de los demás proyectos, y la imagen de desarrollo, quedan."""
    fake = FakeDocker(run_step.COPY, run_step.PROJECT)
    monkeypatch.setattr(run_step, "docker", fake)
    run_step.COPY.mkdir(parents=True)
    (run_step.COPY / "algo.txt").write_text("de la copia")
    project = run_step.PROJECT
    assert run_step.teardown(images=True) == {
        "contenedores": 2,
        "volúmenes": 1,
        "redes": 2,
        "imágenes": 2,
    }
    assert fake.removed == [
        ("rm", sorted([f"{project}-bk-db", f"{project}-web-1"])),
        ("volume rm", [f"{project}_pgdata"]),
        ("network rm", sorted([f"{project}-bknet", f"{project}_default"])),
        ("rmi", sorted([f"resenas-app:{project}", f"{project}-prod:latest"])),
    ]
    assert not run_step.COPY.exists()
    # Control: lo de los otros proyectos sigue ahí.
    assert set(fake.containers) == {"resenas-web-1", "ambientalia-db-1"}
    assert set(fake.volumes) == {"resenas_pgdata"}
    assert set(fake.networks) == {"resenas_default", "bridge"}
    assert fake.images == ["resenas-app:dev", "resenas-prod:latest", "postgres:16"]


def test_disarming_touches_nothing_if_its_project_has_a_foreign_container(run_step, monkeypatch):
    """Un contenedor con la etiqueta del proyecto del ensayo que no salió de su copia es de
    otro: el guion no borra nada, y dice de quién es."""
    fake = FakeDocker(run_step.COPY, run_step.PROJECT)
    fake.containers[f"{run_step.PROJECT}-web-1"] = (run_step.PROJECT, "/home/alguien/otra-copia")
    monkeypatch.setattr(run_step, "docker", fake)
    with pytest.raises(run_step.CannotRun, match="no lo armó este guion: su carpeta es"):
        run_step.teardown(images=True)
    assert fake.removed == []


REPEAT = re.compile(
    r'%0AEn local lo repite python3 tools/ci/run_step\.py ([\w-]+) \\"([^"\\]+)\\"\."$'
)


def test_each_annotation_of_both_jobs_says_how_to_repeat_its_step(run_step):
    """Lo que falla en estos jobs solo se ve en el CI, minutos después del push: cada anotación
    termina con la orden que repite ese paso en local, con su job y su nombre exactos."""
    text = read(WORKFLOW)
    seen = 0
    for job in run_step.JOBS:
        for step in run_step.job_steps(text, job):
            run = step.fields.get("run", "")
            for note in re.findall(r'echo "::error title=(?:[^"\\]|\\.)*"', run):
                seen += 1
                found = REPEAT.search(note)
                assert found and found.groups() == (job, step.name), (
                    f"La anotación «{note[:90]}…», del paso «{step.name}» de {job}, no termina "
                    "con la orden que lo repite en local. Termina así: "
                    f'%0AEn local lo repite python3 tools/ci/run_step.py {job} \\"{step.name}\\".'
                )
            for _, name in re.findall(r'tools/ci/defensive_headers\.sh "([^"]*)" "([^"]*)"', run):
                assert name == step.name, (job, step.name, name)
            assert run.count("defensive_headers.sh") == len(
                re.findall(r'defensive_headers\.sh "[^"]*" "[^"]*"', run)
            ), f"defensive_headers.sh, en «{step.name}», sin el nombre de su paso"
    # Control: hay anotaciones que mirar en los dos jobs.
    assert seen > 40


def test_an_annotation_reads_as_a_line_of_the_terminal(run_step):
    """En local, las anotaciones de los pasos se leen como el resto de su salida: con su título y
    una línea por cada salto."""
    note = "::error title=Cabeceras defensivas::Falta nosniff: 50 %25.%0AEn local lo repite esto."
    assert run_step.readable(note) == (
        "FALLO (Cabeceras defensivas): Falta nosniff: 50 %.\n    En local lo repite esto."
    )
    assert run_step.readable("OK: el sitio responde") == "OK: el sitio responde"


def test_the_headers_check_names_the_order_that_repeats_its_step():
    """El guion de las cabeceras lo llaman tres pasos de prod-runtime: con el nombre del que lo
    llama, su anotación dice cómo repetir ese paso."""
    headers = "HTTP/1.1 200 OK\r\nX-Frame-Options: DENY\r\n"
    env = {key: value for key, value in os.environ.items() if key != "GITHUB_ACTIONS"}
    env |= {"GITHUB_ACTIONS": "true", "GITHUB_JOB": "prod-runtime"}
    result = subprocess.run(
        ["bash", locate("tools/ci/defensive_headers.sh"), "/media/x.html", "Cabeceras defensivas"],
        input=headers,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert result.returncode == 1
    note = next(line for line in result.stdout.splitlines() if line.startswith("::error"))
    assert note.endswith(
        '%0AEn local lo repite python3 tools/ci/run_step.py prod-runtime "Cabeceras defensivas".'
    )
    # Control: sin el nombre del paso, la anotación no inventa una orden.
    alone = subprocess.run(
        ["bash", locate("tools/ci/defensive_headers.sh"), "/media/x.html"],
        input=headers,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert "run_step.py" not in alone.stdout
    assert alone.returncode == 1
