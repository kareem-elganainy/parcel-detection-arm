# Dataset: parcels (YOLO format)

Object-detection dataset for the parcel pick-and-place arm. The camera looks
down at the work surface and the model finds every parcel on it, one class:
**parcel**. The QR label on each parcel is read separately with OpenCV, so the
detector only has to answer "where is a parcel".

## Source

- Roboflow workspace: `kareems-workspace-ej2fc`
- Project: `parcel-detector` (slug `parcel-detector-nbydv`)
- Dataset version: **`parcel-v1-335`** (version 2 in the project)
- Full set: **335 images, 910 boxes**, all in one class
- Export format: YOLOv8 (Ultralytics)

The full dataset, every annotation and every future version live in Roboflow.
Nothing in this folder is the source of truth: it is a copy of 15 frames.

## What is in this folder

| path | contents |
|------|----------|
| `data.yaml` | training config (paths, class count, class name) |
| `train/images`, `train/labels` | 10 sample images + labels |
| `valid/images`, `valid/labels` | 3 sample images + labels |
| `test/images`, `test/labels` | 2 sample images + labels |

**These 15 images are a small sample of the 335.** They are here so the repo is
self-explanatory: you can see the layout, the label format and what a frame from
the capture session looks like without opening Roboflow. They are not a usable
training set. For the real thing, open the project above in Roboflow, pick
version `parcel-v1-335`, and generate a YOLOv8 download.

The 15 frames are spread across the whole capture session (2026-12-14,
21:40 to 21:55) rather than taken as a burst of near-identical neighbours, and
they include frames with one, two and three parcels.

## Classes

| id | name |
|----|------|
| 0  | parcel |

This order is fixed. A model trained with this `data.yaml` has exactly one
class, `parcel`.

## Layout and label format

```
dataset/
├── data.yaml
├── train/images/*.jpg   train/labels/*.txt
├── valid/images/*.jpg   valid/labels/*.txt
└── test/images/*.jpg    test/labels/*.txt
```

One `.txt` per image, same base name. Each line is one object:
`class_id center_x center_y width height`, all coordinates normalized to 0-1.
Every image here has at least one box. The file names are the ones Roboflow
gives an export: the original photo name plus an `.rf.` hash suffix, so the
capture time stays readable in the name.

The images are the YOLOv8 export as Roboflow produced it, at the project's
640x640 fit preprocessing (the photo is scaled to fit and the rest is filled
with black). No augmentation was applied, and the boxes are not drawn into the
pixels: the labels are separate `.txt` files.

## Training

```bash
pip install ultralytics
yolo detect train data=dataset/data.yaml model=yolov8n.pt epochs=100 imgsz=640
```

Paths in `data.yaml` are relative to the folder that contains it, so the command
above works from the repo root. If Ultralytics cannot find the images, add an
absolute `path:` line at the top of `data.yaml`, for example
`path: /home/you/autoeco-waste-sorting-arm/dataset`.

## Licence

The photos were taken by the team for this project and the Roboflow project is
private, so treat them as the team's own material. Ask before publishing them
outside the project.
