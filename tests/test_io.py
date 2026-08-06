from pathlib import Path

from tla_agent_bench.io import directory_digest


def test_directory_digest_ignores_runtime_cache_artifacts(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "hidden-eval-data/manifest.yaml"
    manifest.parent.mkdir()
    manifest.write_text("task_id: fixture\n", encoding="utf-8")
    expected = directory_digest(tmp_path)

    cache = tmp_path / "private" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "generate.cpython-313.pyc").write_bytes(b"runtime cache")
    (tmp_path / ".DS_Store").write_bytes(b"finder metadata")

    assert directory_digest(tmp_path) == expected


def test_directory_digest_still_hashes_authored_binary_files(
    tmp_path: Path,
) -> None:
    source_file = tmp_path / "private" / "source.bin"
    source_file.parent.mkdir()
    source_file.write_bytes(b"first")
    first = directory_digest(tmp_path)

    source_file.write_bytes(b"second")

    assert directory_digest(tmp_path) != first
