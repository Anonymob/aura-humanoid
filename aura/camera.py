"""Optional local face-presence detector. No identity recognition or actuator control."""
def preview(source=0):
    import cv2
    import os
    root = getattr(getattr(cv2, 'data', None), 'haarcascades', '/usr/share/opencv4/haarcascades/')
    paths = [os.path.join(root, 'haarcascade_frontalface_default.xml'),
             '/usr/share/opencv/haarcascades/haarcascade_frontalface_default.xml']
    cascade_path = next((p for p in paths if os.path.isfile(p)), None)
    if cascade_path is None:
        raise RuntimeError('Install OpenCV Haar cascade data')
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        raise RuntimeError('Cannot load face detector')
    cap = cv2.VideoCapture(source)
    try:
        if not cap.isOpened():
            raise RuntimeError('Cannot open camera')
        while True:
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError('Camera read failed')
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            for x, y, w, h in detector.detectMultiScale(gray, 1.2, 5, minSize=(40,40)):
                cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
            cv2.imshow('AURA local camera | q to quit', frame)
            if cv2.waitKey(1) & 255 == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
