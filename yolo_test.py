# pip install ultralytics opencv-python


import cv2
from ultralytics import YOLO

# RTSP-URL deiner Kamera (mit Benutzer/Passwort falls nötig)
rtsp_url = "rtsp://admin:123456@192.168.188.54:554/live/ch0"

# YOLOv8 Modell laden (vortrainiert auf COCO, erkennt Personen)
model = YOLO("yolov8n.pt")  # kleinste Version, schnell

# RTSP-Stream öffnen
cap = cv2.VideoCapture(rtsp_url)

if not cap.isOpened():
    print("Fehler: RTSP-Stream konnte nicht geöffnet werden")
    exit()

while True:
    ret, frame = cap.read()
    if not ret:
        print("Kein Frame erhalten")
        break

    # YOLO Inferenz
    results = model(frame, device="cpu")  # oder "cuda" für GPU

    # Ergebnisse auf Frame zeichnen
    annotated_frame = results[0].plot()

    # Nur Personen herausfiltern (class=0 in COCO)
    for box in results[0].boxes:
        cls = int(box.cls[0])
        if cls == 0:  # 0 = person
            print("Person erkannt:", box.xyxy)

    # Frame anzeigen
    cv2.imshow("YOLOv8 RTSP Person Detection", annotated_frame)

    # Mit 'q' beenden
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
