"""migrate_job_names.py — Migração de arquivos com naming antigo para o novo padrão.

Renomeia arquivos que seguem os padrões problemáticos:
    unknown-linkedin-job-*.json / unknown-linkedin-job-*.md
    unknown-*.json / unknown-*.md
    linkedin-job-*.json / linkedin-job-*.md

Novo padrão: slugify_job_name() → empresa-titulo-jobid

Também atualiza referências em DATA/applications.json.

Uso:
    python migrate_job_names.py [--dry-run] [--verbose]

Flags:
    --dry-run   Mostra renomeações sem executar
    --verbose   Log detalhado por arquivo
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Resolve raiz do projeto (dois níveis acima de AUTOMATION/PLAYWRIGHT)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import slugify_job_name, read_json, write_json  # noqa: E402

JOBS_DIR = PROJECT_ROOT / "JOBS"
GENERATED_DIR = PROJECT_ROOT / "GENERATED"
DATA_DIR = PROJECT_ROOT / "DATA"

# Padrões de nome que indicam naming degradado
_BAD_NAME_PATTERNS = [
    re.compile(r"^unknown-linkedin-job-", re.IGNORECASE),
    re.compile(r"^unknown-", re.IGNORECASE),
    re.compile(r"^linkedin-job-", re.IGNORECASE),
    re.compile(r"^company-job-", re.IGNORECASE),
]

# Pastas a varrer para arquivos de vaga
_JOB_FOLDERS = [
    JOBS_DIR / "pending",
    JOBS_DIR / "processed",
    JOBS_DIR / "rejected",
    JOBS_DIR / "saved",
]

# Pastas de materiais gerados que também usam o mesmo sufixo
_MATERIAL_FOLDERS: list[tuple[Path, str]] = [
    (GENERATED_DIR / "resumes", "resume-"),
    (GENERATED_DIR / "cover_letters", "cover-"),
    (GENERATED_DIR / "answers", "answers-"),
    (GENERATED_DIR / "reports", ""),
]


def is_bad_name(filename: str) -> bool:
    return any(pat.match(filename) for pat in _BAD_NAME_PATTERNS)


def load_job_from_json(path: Path) -> dict:
    try:
        return read_json(path, {})
    except Exception:
        return {}


def load_job_from_markdown(path: Path) -> dict:
    """Extrai metadados mínimos de um arquivo .md de vaga (formato save_job_markdown)."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return {}
    job: dict = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Company:"):
            job["company"] = line.removeprefix("Company:").strip()
        elif line.startswith("URL:"):
            job["url"] = line.removeprefix("URL:").strip()
        elif line.startswith("# "):
            job.setdefault("title", line.removeprefix("# ").strip())
    return job


def rename_file(old_path: Path, new_name: str, dry_run: bool, verbose: bool) -> tuple[Path, Path] | None:
    """Renomeia old_path para new_name na mesma pasta. Retorna (old, new) ou None."""
    new_path = old_path.parent / new_name
    if new_path == old_path:
        if verbose:
            print(f"  [SKIP] Já no formato correto: {old_path.name}")
        return None
    if new_path.exists():
        if verbose:
            print(f"  [SKIP] Destino já existe: {new_name} — não sobrescrevendo")
        return None
    if dry_run:
        print(f"  [DRY-RUN] {old_path.name}  →  {new_name}")
        return old_path, new_path
    old_path.rename(new_path)
    if verbose:
        print(f"  [RENAME] {old_path.name}  →  {new_name}")
    return old_path, new_path


def migrate_job_files(dry_run: bool, verbose: bool) -> dict[str, str]:
    """Migra arquivos de vagas em JOBS/. Retorna mapa {old_stem: new_stem}.

    Processa apenas arquivos .json diretamente. Arquivos .md são tratados como
    arquivos secundários emparelhados ao .json correspondente — nunca de forma
    independente, pois seu conteúdo não é suficiente para gerar um slug confiável.
    """
    renames: dict[str, str] = {}
    for folder in _JOB_FOLDERS:
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.json")):
            if not is_bad_name(path.name):
                continue

            job = load_job_from_json(path)
            slug = slugify_job_name(job)
            new_name = f"{slug}.json"
            result = rename_file(path, new_name, dry_run, verbose)
            if result:
                renames[path.stem] = Path(new_name).stem
                # Renomeia o .md emparelhado se existir e tiver nome ruim
                md_path = path.with_suffix(".md")
                if md_path.exists() and is_bad_name(md_path.name):
                    rename_file(md_path, f"{slug}.md", dry_run, verbose)

    return renames


def migrate_material_files(stem_map: dict[str, str], dry_run: bool, verbose: bool) -> dict[str, str]:
    """Migra resumes, cover_letters, answers e reports usando mapa de stems."""
    all_renames: dict[str, str] = {}

    for folder, prefix in _MATERIAL_FOLDERS:
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.md")):
            stem = path.stem  # e.g. "resume-a9ba1aa6c1bb7d7a"
            # Extrai a parte de hash/sufixo (após o prefixo)
            suffix_part = stem.removeprefix(prefix) if prefix else stem

            # Tenta correspondência no mapa de renomeações de vagas
            if suffix_part in stem_map:
                new_suffix = stem_map[suffix_part]
                new_name = f"{prefix}{new_suffix}.md"
                result = rename_file(path, new_name, dry_run, verbose)
                if result:
                    all_renames[stem] = Path(new_name).stem
            # Também migra materiais cujo próprio nome é ruim
            elif is_bad_name(path.name):
                # Tenta ler JSON correspondente para obter metadados
                job_json = None
                for jfolder in _JOB_FOLDERS:
                    candidate = jfolder / f"{suffix_part}.json"
                    if candidate.exists():
                        job_json = load_job_from_json(candidate)
                        break
                if job_json:
                    slug = slugify_job_name(job_json)
                    new_name = f"{prefix}{slug}.md"
                    result = rename_file(path, new_name, dry_run, verbose)
                    if result:
                        all_renames[stem] = Path(new_name).stem

    return all_renames


def update_applications_json(stem_map: dict[str, str], dry_run: bool, verbose: bool) -> int:
    """Atualiza referências de filename em DATA/applications.json. Retorna nº de registros atualizados."""
    path = DATA_DIR / "applications.json"
    if not path.exists():
        return 0
    applications = read_json(path, [])
    if not isinstance(applications, list):
        return 0

    updated = 0
    for record in applications:
        file_path = record.get("file_path", "") or record.get("source_file", "")
        if not file_path:
            continue
        name = Path(file_path).name
        stem = Path(file_path).stem
        if stem in stem_map:
            new_stem = stem_map[stem]
            new_file_path = file_path.replace(name, f"{new_stem}{Path(file_path).suffix}")
            if verbose:
                print(f"  [APPJSON] {name} → {new_stem}{Path(file_path).suffix}")
            if not dry_run:
                if "file_path" in record:
                    record["file_path"] = new_file_path
                if "source_file" in record:
                    record["source_file"] = new_file_path
            updated += 1

    if updated and not dry_run:
        write_json(path, applications)

    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description="Migra naming de arquivos de vagas do JobAgent.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra renomeações sem executar")
    parser.add_argument("--verbose", action="store_true", help="Log detalhado")
    args = parser.parse_args()

    dry_run: bool = args.dry_run
    verbose: bool = args.verbose or dry_run  # dry-run implica verbose

    print("=" * 60)
    print("JobAgent — Migração de Naming de Arquivos")
    print(f"Modo: {'DRY-RUN (sem alterações)' if dry_run else 'EXECUÇÃO REAL'}")
    print("=" * 60)

    print("\n[1/3] Migrando arquivos de vagas (JOBS/)...")
    job_renames = migrate_job_files(dry_run, verbose)
    print(f"      {len(job_renames)} arquivo(s) {'seriam' if dry_run else 'foram'} renomeados.")

    print("\n[2/3] Migrando materiais gerados (GENERATED/)...")
    material_renames = migrate_material_files(job_renames, dry_run, verbose)
    print(f"      {len(material_renames)} material(is) {'seriam' if dry_run else 'foram'} renomeados.")

    print("\n[3/3] Atualizando DATA/applications.json...")
    all_stem_map = {**job_renames, **material_renames}
    updated_records = update_applications_json(all_stem_map, dry_run, verbose)
    print(f"      {updated_records} registro(s) {'seriam' if dry_run else 'foram'} atualizados.")

    print("\n" + "=" * 60)
    total = len(job_renames) + len(material_renames)
    if dry_run:
        print(f"DRY-RUN concluído. {total} renomeações identificadas.")
        print("Execute sem --dry-run para aplicar as mudanças.")
    else:
        print(f"Migração concluída. {total} arquivo(s) renomeados, {updated_records} registro(s) atualizados.")
    print("=" * 60)


if __name__ == "__main__":
    main()
