"""Model workers must not load libraries from the host (napari) environment."""

import sys

from napari_multi_segmenter.models import worker_env


def test_host_library_paths_are_left_out(monkeypatch):
    # conda's OpenCV adds its environment's lib folder to LD_LIBRARY_PATH on import;
    # a worker then loaded the host's libtorch_python.so (another Python) and failed.
    host = f"{sys.prefix}/lib/python3.12/site-packages/cv2/../../../../lib"
    monkeypatch.setenv("LD_LIBRARY_PATH", f"{host}:/opt/cuda/lib64")
    assert worker_env()["LD_LIBRARY_PATH"] == "/opt/cuda/lib64"


def test_only_host_paths_unset_the_variable(monkeypatch):
    monkeypatch.setenv("LD_LIBRARY_PATH", f"{sys.prefix}/lib")
    assert worker_env()["LD_LIBRARY_PATH"] is None


def test_no_library_path_changes_nothing(monkeypatch):
    monkeypatch.delenv("LD_LIBRARY_PATH", raising=False)
    assert "LD_LIBRARY_PATH" not in worker_env()


def test_workers_draw_no_plots(monkeypatch):
    # Jupyter sets its inline backend, which the model environments do not have:
    # StarDist failed when Keras imported matplotlib.
    monkeypatch.setenv("MPLBACKEND", "module://matplotlib_inline.backend_inline")
    assert worker_env()["MPLBACKEND"] == "Agg"
