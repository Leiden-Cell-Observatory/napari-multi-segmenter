# napari-multi-segmenter

A napari plugin, **Segment with model**, that runs Cellpose 4, Cellpose 3 or StarDist
on any image layer. There are two ways to use it:

1. **On its own**: the model's result is a labels layer in napari.
2. **With micro-SAM**: the model's result is a proposal in micro-SAM's annotator,
   which you review, commit and correct there.

[omero-annotate-ai](https://github.com/Leiden-Cell-Observatory/omero_annotate_ai)
uses the second way inside its annotation loop, see
[With omero-annotate-ai](#with-omero-annotate-ai).

Each model runs in its own [pixi](https://pixi.sh) environment, see
[How it works](#how-it-works).

This is an experiment (November 2026), not a product: few tests, one channel per image
layer.

## Install and start

Needs [pixi](https://pixi.sh), Linux and a display.

```bash
git clone https://github.com/maartenpaul/napari-multi-segmenter
cd napari-multi-segmenter
./setup.sh                # once; downloads roughly 25 GB
./napari.sh [image.tif]   # napari with the Segment with model dock
```

`./setup.sh` as written is for an NVIDIA GPU; for an AMD laptop GPU see
[Other GPUs and install options](#other-gpus-and-install-options).

The napari that opens also holds micro-SAM and napari-omero, so an image can come from
a file or from OMERO (Plugins → OMERO).

The dock has a **Model** list, a **Run model** button and a folded **Settings** part.
Only models whose environment is installed are listed.

## Route 1: on its own

1. Open an image.
2. Choose a **Model** and, if needed, change its [settings](#settings).
3. Press **Run model**.

The result is a new labels layer, `<image> pre-segmentation`. A second run on the same
image writes into the same layer. The first run of a model in a session takes longer, because the
model has to be loaded; later runs are fast.

## Route 2: with micro-SAM

1. Open an image.
2. Open micro-SAM's annotator on it (Plugins → Segment Anything → Segmentation
   Annotator in micro-SAM 2).
3. In the **Segment with model** dock, choose a **Model** and press **Run model**.
4. The result is now in micro-SAM's `auto_segmentation` layer. Look at it there and
   press micro-SAM's **Commit** with the layer `auto_segmentation`.
5. Correct the objects in `committed_objects` with micro-SAM's prompts.

Commit merges the proposal with what is already committed (new IDs, preserve mode), so
you can run a second model on the part the first one missed.

The dock recognises the annotator only by its `auto_segmentation` layer, which must
have the shape of the image. Without it, the result goes to a labels layer as in
route 1.

## With omero-annotate-ai

[omero-annotate-ai](https://github.com/Leiden-Cell-Observatory/omero_annotate_ai)
makes training sets from images in OMERO or OME-Zarr, annotated with micro-SAM. With
this plugin installed in the same environment, it opens the **Segment with model** dock
by itself (left, below the layer list) in `ts.annotate()`, `ts.review()` and its napari
plugin. Nothing has to be switched on.

```bash
# in the environment that has omero-annotate-ai
pip install git+https://github.com/maartenpaul/napari-multi-segmenter.git

# the model environments, once
git clone https://github.com/maartenpaul/napari-multi-segmenter
cd napari-multi-segmenter && ./setup.sh
export SEGMENTER_ENVS=$PWD/envs
```

`SEGMENTER_ENVS` is needed because the installed plugin cannot find the model
environments next to its own code. Set it before starting the notebook or napari.

Per image the steps are those of route 2: choose a model, **Run model**, commit the
proposal in micro-SAM, correct it, then go to the next image (Accept in the napari
plugin). The proposal is cleared when the next image opens.

omero-annotate-ai records which model proposed each saved mask in the column
`segmented_with` of the tracking table, for example
`stardist:2D_versatile_fluo prob_thresh=0.5 nms_thresh=0 pmin=1 pmax=99.8`. An own
model is recorded by name and a short checksum of its content, so a set says which
version of the model was used.

This also works as a loop: annotate a first batch, train a model on it, then let that
model propose the objects of the next batch (**own model** under Settings) and correct
them.

## Settings

| Setting | What |
|---|---|
| **Image** | The image layer to segment, with any number of axes. |
| **variant** | The built-in model. Cellpose 4: `cpsam_v2` (its default), `cpsam`, `cpdino`, `cpdino-vitb`. Cellpose 3: `cyto3`, `nuclei`. StarDist: `2D_versatile_fluo`, `2D_paper_dsb2018`. |
| **own model** | A Cellpose model file or a StarDist model folder that you trained yourself. It replaces the built-in model. |
| Cellpose | `diameter` (0 = let the model decide), `flow_threshold`, `cellprob_threshold`, `stitch_threshold` |
| StarDist | `prob_thresh`, `nms_thresh`, `pmin`, `pmax` (percentiles for normalisation) |
| **Planes** | The plane on screen; all planes one by one (each plane its own objects); or a 3D volume (Cellpose only: planes are stitched into 3D objects by overlap, `stitch_threshold`). |

## How it works

The models cannot share one Python environment: Cellpose 3 and 4 are the same package,
and StarDist needs TensorFlow where the others need PyTorch. So each model has its own
pixi environment and runs there as a separate process, called through
[Appose](https://github.com/apposed/appose).

```
envs/napari      napari, micro-SAM, this plugin    the window you work in
envs/cellpose4   Cellpose 4                        worker process
envs/cellpose3   Cellpose 3                        worker process
envs/stardist    StarDist                          worker process
```

- The first run of a model starts its worker and loads the model. The worker then
  stays running until napari closes, so later runs only pay for the inference.
- The image and the labels travel over shared memory, not through files.
- The napari environment never imports Cellpose or StarDist. To the plugin a model is
  "pixels in, labels out".
- `./setup.sh` installs the environments with your own pixi. Appose only starts the
  Python of an environment that is already there.

Each warm worker keeps its model in memory, so on a machine with little memory use one
or two models per session.

## Other GPUs and install options

- **AMD Radeon 780M/760M (gfx1103)**: `SEGMENTER_AMD=1 ./setup.sh`. Cellpose and
  micro-SAM run on the GPU through AMD's TheRock ROCm wheels (pinned nightly), StarDist
  on the CPU. micro-SAM is 1.9 there, 2 on NVIDIA. `./napari.sh` and the dock use
  whichever variant is installed.
- **Only some models**: `./setup.sh cellpose4 napari` installs the environments named.
- **Small root disk**: `SEGMENTER_SCRATCH=/some/big/disk ./setup.sh` keeps pixi's cache
  and temporary files there.

## Use from other code

`PresegmentWidget.on_proposal(callback)` calls `callback(Proposal)` after every
successful run, on the GUI thread: `Proposal(model, params, source, objects)`, where
`source` is the `id()` of the image data the run started on.

`describe(model, params)` turns a run into one line for provenance, for example
`stardist:2D_versatile_fluo prob_thresh=0.5 nms_thresh=0 pmin=1 pmax=99.8`. An own
model appears as `<name>#<first 12 hex of a SHA-256 of its content>`.
omero-annotate-ai uses both for its `segmented_with` column.

Installed as a package (`pip install git+…`), the plugin cannot find the model
environments next to its own code: set `SEGMENTER_ENVS` to the `envs` folder of a
checkout where `./setup.sh` has run.

## Checks

| What | Command |
|---|---|
| Press the button for every model, in both routes | `SELFTEST=1 ./napari.sh [model=path ...]` (without a screen: `SELFTEST=1 xvfb-run -a ./napari.sh`) |
| Cold and warm timings per model (NVIDIA install) | `pixi run --manifest-path envs/host/pixi.toml python napari_multi_segmenter/models.py` |
| Unit tests, no napari needed | `PYTHONPATH=. pixi exec -s python=3.12 -s pytest -s numpy -s scikit-image -s "appose>=0.12,<0.13" python -m pytest tests` |

## Files

| File | What |
|---|---|
| `envs/<name>/pixi.toml` | one environment per model, plus `napari` (napari and micro-SAM) and `host` (timings) |
| `napari_multi_segmenter/models.py` | model scripts (`LOAD`, `RUN`), parameters (`PARAMS`), timing run |
| `napari_multi_segmenter/_widget.py` | `Presegmenter` (one warm worker per model) and the dock |
| `setup.sh`, `napari.sh` | install the environments; start napari with the dock |
| `selftest.py` | presses the button for every model |

## Findings

- Warm calls are fast enough for a per-image annotation loop; the cold start (worker
  plus model load) is paid once per model per session.
- `appose.wrap()` runs Appose's own pixi (0.58), which cannot read the
  `platforms = [{ platform = …, cuda = … }]` syntax. Installing with the normal pixi and
  pointing Appose at the environment prefix (`appose.custom().base(prefix)`) works.
- StarDist runs on current TensorFlow with numpy 2; the old TensorFlow 2.10 / Python
  3.10 pins are not needed. CPU is fast enough in 2D.
- `auto_segmentation` is the right target: micro-SAM's Commit then merges the proposal
  with what is already committed (new IDs, preserve mode).
- Only the layer name ties the dock to micro-SAM; the worker side is plain
  "pixels in, labels out". The name survived micro-SAM 2.
- conda's micro-SAM 2 resolves to the CPU build of PyTorch unless `pytorch-gpu` is
  asked for on the CUDA platform.

## Not tested

- Windows, macOS, other AMD GPUs.
- micro-SAM 2 on the AMD variant (still 1.9 there).
- Images opened through napari-omero (installed, not tried against a server).
- Real own-trained models (only pretrained model files passed as a path).
- True 3D models (Cellpose `do_3D`, StarDist 3D).
- All workers and SAM together under memory pressure.

## Acknowledgements

Running each model in its own Python environment, as a separate process, is the idea
behind [Appose](https://github.com/apposed/appose), which this plugin uses for the
workers and shared memory. [scikit-ops](https://github.com/apposed/scikit-ops) and
[napari-ai-lab](https://github.com/True-North-Intelligent-Algorithms/napari-ai-lab)
apply the same idea (ops or models in named environments through Appose) and were the
inspiration for this plugin.

Built on [micro-SAM](https://github.com/computational-cell-analytics/micro-sam),
[Cellpose](https://github.com/MouseLand/cellpose),
[StarDist](https://github.com/stardist/stardist), [napari](https://napari.org) and
[pixi](https://pixi.sh). Please cite the tools you use.

## License

BSD-3-Clause, see `LICENSE`.
