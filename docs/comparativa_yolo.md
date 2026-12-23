# Comparativa amb el projecte anterior (YOLO + supervision)

Projecte anterior: [AI_Ultralytics_Supervision](https://github.com/Josafe/AI_Ultralytics_Supervision),
`app.py`, gener de 2025. Segueix objectes en un vídeo i compta els que creuen tres línies.

| Pas | Projecte anterior | Aquest projecte |
|---|---|---|
| Entrada | Vídeo, fotograma a fotograma | Carpeta de fotos o vídeos |
| Detectar | `YOLO("yolov8x.pt")` | `Detector`, amb RF-DETR (`fauna/detector.py`) |
| Quedar-se amb unes classes | `detections[detections.class_id == 0]` | `trobats[trobats.class_id == OCELL]` |
| Saber quin és | La classe que diu YOLO | Segon model, BioCLIP 2 (`fauna/identificador.py`) |
| Seguir en el temps | `sv.ByteTrack` | `ByteTrackTracker` i votació (`fauna/seguiment.py`) |
| Decidir | `LineZone.trigger`: ha creuat la línia? | `resultat()`: és inesperada o vigilada? (`fauna/revisio.py`) |
| Sortida | Finestra amb caixes i comptadors | Taula CSV i retalls (`scripts/revisa.py`) |
| Mesurar l'encert | No | `scripts/mesura_especies.py` |

## Diferències que convé entendre

- **Un model o dos.** YOLO fa dues feines alhora: on és i què és, amb 80 classes. Cap és
  «flamenc», només «ocell». Aquí el detector diu on és i BioCLIP 2 diu quina espècie és.
- **Els números de classe no són universals.** A YOLO, ocell és el 14 i el 16 és gos. A
  RF-DETR, ocell és el 16. Copiar el número d'un projecte a l'altre fallaria sense cap error.
- **`supervision` és la peça comuna.** Tant YOLO com RF-DETR acaben donant un
  `sv.Detections`, i per això les línies, les zones i els dibuixos serveixen amb tots dos.
- **`sv.ByteTrack` ja no existeix** a la versió instal·lada (0.34.2). Ara és
  `ByteTrackTracker`, al paquet `trackers` (Apache 2.0).

## Què s'ha aprofitat a `scripts/revisa_video.py`

1. **El seguiment**, per no comptar el mateix ocell a cada fotograma i per decidir
   l'espècie amb molts fotogrames en lloc d'un.
2. **Les línies**, dibuixades al panell (`scripts/panell.py`), per comptar ocells que entren o surten d'una llacuna.
3. **El polígon**, que a `app.py` es dibuixa però no filtra, per vigilar només una zona.
   Encara no s'ha afegit.
