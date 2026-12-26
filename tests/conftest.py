"""Shared pytest setup."""

import shutil
from pathlib import Path

import chromadb
import pytest


@pytest.fixture(scope="session", autouse=True)
def chroma_opens_copies(tmp_path_factory):
    """Open Chroma databases from a copy: Chroma writes to its files even when it only reads."""
    real_client = chromadb.PersistentClient

    def client_on_copy(path, *args, **kwargs):
        copy = tmp_path_factory.mktemp("chroma") / Path(path).name
        shutil.copytree(path, copy)
        return real_client(str(copy), *args, **kwargs)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(chromadb, "PersistentClient", client_on_copy)
        yield
