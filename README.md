# AI Fake Identity & Document Screening (prototype)

## Run
1. Install Python 3.10+ and Tesseract OCR (Windows: UB Mannheim installer, add it to PATH; Ubuntu: `sudo apt install tesseract-ocr`).
2. `pip install -r requirements.txt`
3. `python make_samples.py`
4. `python app.py`, then open http://127.0.0.1:5000

## Face verification
Create a `models` folder. From the OpenCV Zoo (github.com/opencv/opencv_zoo) download
`face_detection_yunet_2023mar.onnx` -> `models/yunet.onnx` and
`face_recognition_sface_2021dec.onnx` -> `models/sface.onnx`.

## How it works
Image -> OCR + MRZ parsing -> check digits, dates, watchlist -> metadata + ELA -> face match and
repeat-face search -> risk score (0-100, with reasons) -> SQLite audit log.
Pretrained AI: Tesseract (OCR), YuNet and SFace (face). Tampering and scoring are rule-based.

## Demo (2 minutes)
genuine.png, then altered_dob.png, then stolen_expired.png. Then show the audit log.

## Limits (tell the judges)
No trained forgery model and no dedicated stamp-forgery check. ELA can give false alarms.
National ID, licence and permit reading relies on printed "Label: value" text.
No liveness detection, login or encryption. The officer makes the final decision.
