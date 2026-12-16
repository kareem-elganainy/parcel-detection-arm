# Parcel detection

A robotic arm that reads a parcel's QR label, works out which governorate the parcel is going to, and sorts it into the matching bin.

## How it works

A USB webcam looks down at the work surface. A YOLOv8n model on a Raspberry Pi finds every parcel in the frame. The QR label on the parcel is read with `cv2.QRCodeDetector` to get its destination governorate. Pixel positions are converted to centimetres with a homography, inverse kinematics gives the arm its joint angles, and an Arduino Uno with a PCA9685 board moves the arm to pick the parcel up and drop it in the right bin.

## Model

| | |
|---|---|
| Class | `parcel` (one class) |
| Dataset | 335 annotated images, 910 boxes |
| Training | YOLOv8n, 100 epochs at 640 px, on Colab |
| Validation | mAP50 0.999 |
| Held-out session | mAP50 1.000 |
| Test | mAP50-95 0.901 |

Every frame is one table in one room, so these numbers do not say how the model behaves on a different desk or under different light.

## Repository layout

```
arduino/     Arduino Uno code for the arm (placeholder)
software/    vision and arm control code (placeholder)
hardware/    wiring and mechanical files (placeholder)
docs/        project presentation (PPTX and PDF)
dataset/     a 15-image sample of the parcel set (full set lives in Roboflow)
```

The three code folders are empty placeholders: the old project's code was removed and the new code will land there. The `dataset/` folder holds a 15-image sample of the parcel set so the folder layout and label format are visible here; the full 335 frames and all annotations live in Roboflow, frozen as version `parcel-v1-335`.

## How to run

The new code is not in this repository yet, so there is nothing here to install or run today. Once it lands in `arduino/`, `software/` and `hardware/`, the flow is:

1. The Raspberry Pi runs the YOLOv8n weights on frames from the USB webcam and returns a box for every parcel in the frame.
2. `cv2.QRCodeDetector` reads the QR label on the parcel to get its destination governorate.
3. The homography turns the box position into centimetres on the work surface, and inverse kinematics turns that into joint angles for the arm.
4. The Arduino Uno drives the arm through the PCA9685 board to pick the parcel up and drop it in the bin for that governorate.

## Collaborators

@medo-ouf-95
@ziadgamerak2-bot
@kareem-elganainy
@ibrahimsalem30
@ahmdryad074-eng
@elgobarymohamed04-jpg
@abdulrahmansabry41-code
@belalashry79-dot
@ahmedhossamelhadad-ship-it
@mohamedabdalmeged
@anstaha063-png
@ahmoda7
@MohamedAbdallah445
@KMHob-allah
@azabbadr432-debug
@M0NZ-ER
@tarqjlal97-ship-it
@AhmedSamir148
@hsswd112-boop
@ali-gaafar-99
@hadyayman1213-boop
@hanyasmaylrjb-arch
@muawiyafathy2137-boop
@mohamedsalah20elmo-arch
@badrmohamed80090-sketch
@tifaanous29-oss
@eo369638-collab
@medomof7521-tech
@maged-abu-amer
@aliarafat034-coder
@Mhmd-walid
