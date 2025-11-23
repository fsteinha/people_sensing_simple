# pip install ultralytics opencv-python


import cv2
from yolov5 import YOLOv5

# RTSP-URL deiner Kamera (mit Benutzer/Passwort falls nötig)
rtsp_url = "rtsp://admin:123456@192.168.188.54:554/live/ch0"

# YOLOv8 Modell laden (vortrainiert auf COCO, erkennt Personen)
model = YOLOv5("yolov5m.pt")  # kleinste Version, schnell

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

     # YOLOv5 Inferenz
    results = model.predict(frame)  # statt model(frame)

    # Nur Personen herausfiltern (class=0 in COCO)
   # Ergebnisse auf Frame zeichnen
    for det in results.pred[0]:  # results.pred[0] enthält die Detections für das aktuelle Bild
        x1, y1, x2, y2, conf, cls = det.tolist()
        if int(cls) == 0:  # 0 = person
            print("Person erkannt:", (x1, y1, x2, y2))
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.putText(frame, "person", (int(x1), int(y1) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)


    # Frame anzeigen
    cv2.imshow("YOLOv5 RTSP Person Detection", frame)

    # Mit 'q' beenden
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
